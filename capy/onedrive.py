"""Talking to the owner's OneDrive through Microsoft Graph (0.17 restart, owner 2 Dec 2026: "I give you a shareable
and editable folder of my OneDrive … then I'll give you an authorization to my OneDrive account").

- Sign-in: Microsoft's code sign-in for personal accounts, with the same public app and permission as the owner's
  Financial Plan Automation project (bot/graph_auth.py, bot/ms_signin.py, read only): the user opens
  microsoft.com/link, types the short code and approves. The app then holds a refresh token and renews the short
  access token by itself.
- The permission ("read and write your OneDrive files") covers the whole OneDrive; the app limits itself: it only
  opens the folder of the link the owner gives and only writes the one file chosen there (onedrive_sync).
- Everything is kept in private settings (on this PC only: never in backups, logs, GitHub or the Excel).
- Plain Python (urllib): no new library. Free: Microsoft Graph has no charge for a personal account.
Errors carry a text key (capy/i18n) for the page; nothing personal goes into a log."""
import base64
import json
import time
import urllib.error
import urllib.parse
import urllib.request

CLIENT_ID = "14d82eec-204b-4c2f-b7e8-296a70dab67e"     # the same public client as Financial Plan Automation
AUTH_URL = "https://login.microsoftonline.com/consumers/oauth2/v2.0"
SCOPE = "Files.ReadWrite offline_access"
GRAPH = "https://graph.microsoft.com/v1.0"
DEVICE_GRANT = "urn:ietf:params:oauth:grant-type:device_code"
TOKEN_KEY, FLOW_KEY = "onedrive_token", "onedrive_flow"
SAFETY_SECONDS = 300
ITEM_FIELDS = "id,name,size,eTag,cTag,file,folder,lastModifiedDateTime,lastModifiedBy,parentReference,webUrl"


class OneDriveError(Exception):
    """str(e) is a text key (capy/i18n); .status the HTTP status if any."""

    def __init__(self, key: str, status: int | None = None):
        super().__init__(key)
        self.status = status


class Changed(OneDriveError):
    """The file was saved by someone else since the version the app knows (HTTP 412)."""


class Busy(OneDriveError):
    """Not now: no internet, Microsoft busy, or the file is open and locked (HTTP 423 / 429 / 5xx). Try later."""


# ---------------------------------------------------------------- the one place that goes on the internet

class _Stay(urllib.request.HTTPRedirectHandler):
    """Do not follow a redirect: the caller decides (a download link is fetched without the sign-in key)."""

    def redirect_request(self, *args, **kwargs):
        return None


_NO_REDIRECT = urllib.request.build_opener(_Stay)


def http(method: str, url: str, headers: dict | None = None, body: bytes | None = None,
         timeout: int = 60, redirect: bool = True) -> tuple[int, dict, bytes]:
    """(status, headers, body). Tests replace this function (a fake OneDrive, no internet). redirect=False: a 3xx
    answer is returned as it is (its Location header), not followed."""
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    try:
        with (urllib.request.urlopen(req, timeout=timeout) if redirect
              else _NO_REDIRECT.open(req, timeout=timeout)) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers or {}), e.read() or b""
    except (urllib.error.URLError, TimeoutError, OSError):
        raise Busy("onedrive.e_offline")


def _json(body: bytes) -> dict:
    try:
        return json.loads(body.decode("utf-8")) if body else {}
    except ValueError:
        return {}


def _form(url: str, data: dict) -> tuple[int, dict]:
    status, _h, body = http("POST", url, {"Content-Type": "application/x-www-form-urlencoded"},
                            urllib.parse.urlencode(data).encode("utf-8"), timeout=30)
    return status, _json(body)


# ---------------------------------------------------------------- sign-in

def start_signin(db) -> dict:
    """Microsoft gives a short code; the user types it at microsoft.com/link and approves."""
    status, flow = _form(f"{AUTH_URL}/devicecode", {"client_id": CLIENT_ID, "scope": SCOPE})
    if status != 200 or not flow.get("device_code"):
        raise OneDriveError("onedrive.e_signin_start", status)
    db.set_setting(FLOW_KEY, json.dumps({"device_code": flow["device_code"], "code": flow["user_code"],
                                         "link": flow.get("verification_uri", "https://www.microsoft.com/link"),
                                         "expires_at": time.time() + int(flow.get("expires_in", 900)),
                                         "interval": int(flow.get("interval", 5))}))
    db.commit()
    return waiting(db)


def waiting(db) -> dict | None:
    """The sign-in waiting for approval: {"code", "link", "minutes"}, or None."""
    text = db.setting(FLOW_KEY)
    if not text:
        return None
    flow = json.loads(text)
    return {"code": flow["code"], "link": flow["link"], "minutes": max(0, int((flow["expires_at"] - time.time()) // 60))}


def poll_signin(db) -> str:
    """Asked by the waiting page every few seconds: "waiting" | "done" | "expired" | "declined" | "failed" | "none"."""
    text = db.setting(FLOW_KEY)
    if not text:
        return "none"
    flow = json.loads(text)
    if time.time() > flow["expires_at"]:
        db.set_setting(FLOW_KEY, "")
        db.commit()
        return "expired"
    status, body = _form(f"{AUTH_URL}/token", {"grant_type": DEVICE_GRANT, "client_id": CLIENT_ID,
                                                "device_code": flow["device_code"]})
    if status == 200 and body.get("access_token"):
        _keep(db, body, None)
        db.set_setting(FLOW_KEY, "")
        db.commit()
        return "done"
    error = body.get("error", "")
    if error in ("authorization_pending", "slow_down"):
        return "waiting"
    db.set_setting(FLOW_KEY, "")
    db.commit()
    return {"authorization_declined": "declined", "expired_token": "expired"}.get(error, "failed")


def _keep(db, fresh: dict, old_refresh: str | None) -> str:
    data = {"access_token": fresh["access_token"], "refresh_token": fresh.get("refresh_token", old_refresh),
            "expires_at": time.time() + int(fresh.get("expires_in", 3600))}
    db.set_setting(TOKEN_KEY, json.dumps(data))
    db.commit()
    return data["access_token"]


def signed_in(db) -> bool:
    try:
        return bool(json.loads(db.setting(TOKEN_KEY) or "{}").get("refresh_token"))
    except ValueError:
        return False


def sign_out(db):
    """Forget the sign-in on this PC (the owner can also remove the app at account.microsoft.com → Privacy)."""
    db.set_setting(TOKEN_KEY, "")
    db.set_setting(FLOW_KEY, "")
    db.commit()


def token(db, force: bool = False) -> str:
    """A fresh access token, renewed with the refresh token when it is about to run out (Microsoft may hand back a
    new refresh token: it is kept every time)."""
    try:
        data = json.loads(db.setting(TOKEN_KEY) or "{}")
    except ValueError:
        data = {}
    if not data.get("refresh_token"):
        raise OneDriveError("onedrive.e_signin_needed")
    if not force and data.get("access_token") and data.get("expires_at", 0) - SAFETY_SECONDS > time.time():
        return data["access_token"]
    status, body = _form(f"{AUTH_URL}/token", {"client_id": CLIENT_ID, "grant_type": "refresh_token",
                                                "refresh_token": data["refresh_token"], "scope": SCOPE})
    if status in (400, 401) or (status == 200 and not body.get("access_token")):
        raise OneDriveError("onedrive.e_signin_needed", status)
    if status != 200:
        raise Busy("onedrive.e_busy", status)
    return _keep(db, body, data["refresh_token"])


# ---------------------------------------------------------------- Graph calls (always with a fresh token)

def call(db, method: str, path: str, body: bytes | None = None, headers: dict | None = None,
         timeout: int = 60, redirect: bool = True) -> tuple[int, dict, bytes]:
    """A Graph call; a refused token is renewed once. Busy for 423 / 429 / 5xx, Changed for 412."""
    url = path if path.startswith("http") else GRAPH + path
    for attempt in (0, 1):
        h = {"Authorization": f"Bearer {token(db, force=attempt == 1)}", **(headers or {})}
        status, rh, data = http(method, url, h, body, timeout, redirect)
        if status == 401 and attempt == 0:
            continue
        break
    if status == 401:
        raise OneDriveError("onedrive.e_signin_needed", status)
    if status == 412:
        raise Changed("onedrive.e_changed", status)
    if status in (423, 429) or status >= 500:
        raise Busy("onedrive.e_locked" if status == 423 else "onedrive.e_busy", status)
    if status == 404:
        raise OneDriveError("onedrive.e_not_found", status)
    if status == 403:
        raise OneDriveError("onedrive.e_forbidden", status)
    if status >= 400:
        raise OneDriveError("onedrive.e_failed", status)
    return status, rh, data


def share_id(link: str) -> str:
    """A sharing link as Graph wants it ("u!" + base64url, no padding)."""
    return "u!" + base64.urlsafe_b64encode(link.strip().encode("utf-8")).decode("ascii").rstrip("=")


def check_link(link: str) -> str:
    link = (link or "").strip()
    if not (link.startswith("https://1drv.ms/") or link.startswith("https://onedrive.live.com/")
            or ".sharepoint.com/" in link):
        raise OneDriveError("onedrive.e_link")
    return link


def folder_of_link(db, link: str) -> dict:
    """The folder a sharing link points at: {"drive", "id", "name"}."""
    _s, _h, data = call(db, "GET", f"/shares/{share_id(check_link(link))}/driveItem?$select={ITEM_FIELDS}")
    item = _json(data)
    if "folder" not in item:
        raise OneDriveError("onedrive.e_not_folder")
    return {"drive": item["parentReference"]["driveId"], "id": item["id"], "name": item.get("name", "")}


def children(db, drive: str, folder: str) -> list[dict]:
    """The folder's subfolders and Excel files, folders first, then by name."""
    out, url = [], f"/drives/{drive}/items/{folder}/children?$select={ITEM_FIELDS}&$top=200"
    while url:
        _s, _h, data = call(db, "GET", url)
        page = _json(data)
        for it in page.get("value", []):
            if "folder" in it or it.get("name", "").lower().endswith((".xlsx", ".xlsm")):
                out.append(brief(it))
        url = page.get("@odata.nextLink")
    return sorted(out, key=lambda i: (not i["is_folder"], i["name"].casefold()))


def item(db, drive: str, item_id: str) -> dict:
    _s, _h, data = call(db, "GET", f"/drives/{drive}/items/{item_id}?$select={ITEM_FIELDS}")
    return brief(_json(data))


def brief(it: dict) -> dict:
    by = ((it.get("lastModifiedBy") or {}).get("user") or {}).get("displayName")
    return {"id": it.get("id"), "name": it.get("name", ""), "size": it.get("size"), "etag": it.get("eTag"),
            "ctag": it.get("cTag"), "modified_at": it.get("lastModifiedDateTime"), "modified_by": by,
            "is_folder": "folder" in it, "drive": (it.get("parentReference") or {}).get("driveId"),
            "parent": (it.get("parentReference") or {}).get("id")}


def download(db, drive: str, item_id: str, path: str) -> int:
    """The file's contents into `path` (bytes written). Graph gives a short-lived download link that carries its own
    permission; it is fetched WITHOUT the sign-in key (the download server refuses a request that carries one: found
    on the owner's first import, 2 Dec 2026, shown as "sign-in ended")."""
    status, rh, body = call(db, "GET", f"/drives/{drive}/items/{item_id}/content", timeout=180, redirect=False)
    if 300 <= status < 400:                               # the usual answer: "fetch it at this address"
        link = next((v for k, v in rh.items() if k.lower() == "location"), None)
        if not link:
            raise OneDriveError("onedrive.e_failed", status)
        status, _h, body = http("GET", link, {}, None, timeout=180)
    if status in (423, 429) or status >= 500:
        raise Busy("onedrive.e_busy", status)
    if status != 200:
        raise OneDriveError("onedrive.e_failed", status)
    with open(path, "wb") as f:
        f.write(body)
    return len(body)


def upload(db, drive: str, item_id: str, path: str, etag: str | None) -> dict:
    """Write `path` over the file, only if it is still the version `etag` (else Changed). Same file, same link;
    OneDrive keeps the older version in its history. -> the new details (etag, ctag)."""
    with open(path, "rb") as f:
        body = f.read()
    headers = {"Content-Type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}
    if etag:
        headers["If-Match"] = etag
    _s, _h, data = call(db, "PUT", f"/drives/{drive}/items/{item_id}/content", body, headers, timeout=180)
    return brief(_json(data))
