"""One-time: connect this project to its private GitHub repository and upload it, with a browser sign-in (owner,
28 Nov 2026: no token to make by hand).

1. Git Credential Manager (inside the portable git in .tools) opens the browser: sign in to GitHub, click Authorize.
   The sign-in is kept encrypted in .tools\\gcm-store (inside the project, never uploaded), NOT in the Windows
   password vault: the store is set for this project only (checked: nothing in the Windows vault or the user folder).
2. The private repository is made on GitHub when it is not there yet.
3. The project is uploaded. From then on release.bat uploads every new version.
Nothing secret is printed. To take the access back: GitHub → Settings → Applications → Authorized OAuth Apps →
Git Credential Manager → Revoke."""
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GIT = os.path.join(ROOT, ".tools", "git", "cmd", "git.exe")
STORE = os.path.join(ROOT, ".tools", "gcm-store")
ENV = {**os.environ, "GIT_CONFIG_GLOBAL": os.path.join(ROOT, ".tools", "gitconfig")}
REPO = "capy-course-manager"
API = "https://api.github.com"


def git(*args, **kw) -> subprocess.CompletedProcess:
    return subprocess.run([GIT, *args], cwd=ROOT, env=ENV, **kw)


def keep_sign_in_in_the_project():
    """Git Credential Manager, its store in .tools\\gcm-store (encrypted for this Windows user), for this repo only."""
    git("config", "--local", "--replace-all", "credential.helper", "")
    git("config", "--local", "--add", "credential.helper", "manager")
    git("config", "--local", "credential.credentialStore", "dpapi")
    git("config", "--local", "credential.dpapiStorePath", STORE.replace(os.sep, "/"))
    git("config", "--local", "credential.https://github.com.provider", "github")


def api(token: str, method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                                          "User-Agent": "capy-course-manager-setup"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, {}


def main() -> int:
    print("Connect Capy Course Manager to GitHub\n")
    try:
        answer = input(f"The repository name (just press Enter for {REPO}): ")
    except EOFError:
        answer = ""
    repo = answer.replace("﻿", "").strip() or REPO          # a piped answer can start with an invisible BOM
    keep_sign_in_in_the_project()
    print("\n1. Your browser opens: sign in to GitHub and click Authorize (Git Credential Manager).")
    # bytes, not text: on Windows text mode turns \n into \r\n and git refuses the request (found 28 Nov 2026)
    fill = git("credential", "fill", input=b"protocol=https\nhost=github.com\n\n", capture_output=True)
    out = fill.stdout.decode("utf-8", "replace")
    cred = dict(line.split("=", 1) for line in out.splitlines() if "=" in line)
    token = cred.get("password")
    if fill.returncode != 0 or not token:
        why = fill.stderr.decode("utf-8", "replace").strip()
        print("The sign-in did not finish. Nothing was uploaded. Double-click github_signin.bat to try again."
              + (f"\n   (git said: {why})" if why else ""))
        return 1
    git("credential", "approve", input=fill.stdout, capture_output=True)                 # kept in .tools\gcm-store
    status, me = api(token, "GET", "/user")
    if status != 200 or not me.get("login"):
        print("GitHub did not accept the sign-in. Nothing was uploaded. Try again.")
        return 1
    user = me["login"]
    print(f"   Signed in as {user}.")
    status, found = api(token, "GET", f"/repos/{user}/{repo}")
    if status == 404:
        print(f"2. Making the private repository {repo} ...")
        status, _ = api(token, "POST", "/user/repos", {"name": repo, "private": True,
                                                        "description": "Capy Course Manager"})
        if status != 201:
            print("   GitHub did not make the repository. Nothing was uploaded.")
            return 1
    elif status == 200:
        if not found.get("private"):
            print(f"   The repository {repo} exists and is PUBLIC. Nothing was uploaded: make it private on GitHub "
                  "(Settings → Danger Zone → Change visibility) or choose another name, then try again.")
            return 1
        print(f"2. The private repository {repo} is already there.")
    else:
        print("   Could not check the repository. Nothing was uploaded. Try again later.")
        return 1
    url = f"https://github.com/{user}/{repo}.git"
    has_origin = git("remote", capture_output=True, text=True).stdout.strip()
    git("remote", "set-url" if has_origin else "add", "origin", url)
    print("3. Uploading ...")
    if git("push", "-u", "origin", "main", "--tags").returncode == 0:
        print(f"\nDone: the project is on GitHub (private): https://github.com/{user}/{repo}")
        print("From now on release.bat uploads every new version.")
        return 0
    print("\nThe upload did not work. Check the internet connection and try again.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
