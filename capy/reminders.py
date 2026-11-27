"""Payment reminders and the payment rule (milestone 7, N2). Free: ready WhatsApp messages (wa.me links) the admin
tutor sends by hand; nothing is sent by itself, a reminder counts as sent only when the admin tutor marks it.

Stages (each lesson gets each stage once):
  before  1-3 days before a coming lesson still not paid
  day     the lesson's day, before it starts, still not paid
  late3   3-6 days after a lesson that took place and is still owed
  late7   7-13 days after
  late14  14 days or more after
The payment rule (Settings → Payment settings): when a student has lessons still owed for more than N days:
keep teaching (only the reminders) / warn (notices) / pause (their coming lessons show "Paused · payment overdue",
nothing is changed; they come back when paid)."""
from datetime import date, timedelta

from . import schedule
from .db import now_utc

STAGES = ("before", "day", "late3", "late7", "late14")
LATE = {"late3": (3, 6), "late7": (7, 13), "late14": (14, 10 ** 6)}
ORDER = {s: i for i, s in enumerate(STAGES)} | {"manual": -1}
RULES = ("keep", "warn", "pause")


def settings(db) -> dict:
    from .edit import PaySettings
    s = PaySettings().load(db)
    return {"rule": s.get("payment_rule") or "warn", "days": int(s.get("rule_days") or 7),
            "on": {st: bool(int(s.get(f"remind_{st}") if s.get(f"remind_{st}") is not None else 1)) for st in STAGES}}


def sent_keys(db) -> set:
    """(lesson key, stage) already reminded."""
    out = set()
    for r in db.all("SELECT lesson_keys FROM reminders_sent"):
        for pair in (r["lesson_keys"] or "").split(","):
            if ":" in pair:
                key, stage = pair.rsplit(":", 1)
                out.add((key, stage))
    return out


def owed_rows(db, rules) -> list[dict]:
    """Lessons that took place (from the start date) and are still owed, with a person (the money overview's rule)."""
    from .money_overview import all_rows, start_day, unpaid
    first = start_day(db)
    return [r for r in all_rows(db, rules, True) if unpaid(r) and r["billed"] > 0 and r["person_id"]
            and (r["day"] or "") >= first]


def coming_unpaid(db, today: date) -> list[dict]:
    """App lessons in the next 3 days (today included, not started yet) that are not paid and have no proof waiting."""
    return schedule.lessons(db, "l.status = 'scheduled' AND l.attendance IS NULL AND l.pay_status IS NULL "
                                "AND l.day >= ? AND l.day <= ? AND l.start_utc > ? AND COALESCE(u.is_practice, 0) = 0",
                            today.isoformat(), (today + timedelta(days=3)).isoformat(), schedule.utc_now())


def due(db, rules, today: date, rate: float) -> tuple[list[dict], list[dict]]:
    """(cards due today, students who owe but have nothing due today). A card: one person, their due lessons."""
    from .payments import amounts
    conf = settings(db)
    done = sent_keys(db)
    cards: dict[int, dict] = {}

    def card(pid, name):
        return cards.setdefault(pid, {"person_id": pid, "name": name, "items": []})
    for les in amounts(db, coming_unpaid(db, today), rate):
        stage = "day" if les["day"] == today.isoformat() else "before"
        key = f"lesson:{les['id']}"
        if conf["on"][stage] and (key, stage) not in done:
            card(les["student_user"], les["student_name"])["items"].append(
                {"key": key, "stage": stage, "day": les["day"], "subject": les["subject"], "tutor": les["tutor_name"],
                 "amount": les["amount"], "currency": les["currency"], "late": False})
    names = {t["id"]: t["name"] for t in db.all("SELECT t.id, u.name FROM tutors t JOIN users u ON u.id = t.user_id")}
    owing: dict[int, dict] = {}
    for r in owed_rows(db, rules):
        days = (today - date.fromisoformat(r["day"])).days
        key = f"{r['source']}:{r['id']}"
        item = {"key": key, "day": r["day"], "subject": r["subject"], "tutor": names.get(r["tutor_id"], ""),
                "amount": r["billed"], "currency": "IDR", "late": True, "days": days}
        o = owing.setdefault(r["person_id"], {"person_id": r["person_id"], "name": r["student"], "items": []})
        o["items"].append({**item, "stage": "manual"})
        stage = next((s for s, (lo, hi) in LATE.items() if lo <= days <= hi), None)
        if stage and conf["on"][stage] and (key, stage) not in done:
            card(r["person_id"], r["student"])["items"].append({**item, "stage": stage})
    for c in cards.values():
        c["stage"] = max((i["stage"] for i in c["items"]), key=ORDER.get)
        c["items"].sort(key=lambda i: i["day"])
    not_due = [o for pid, o in owing.items() if pid not in cards]
    for o in not_due:
        o["stage"] = "manual"
        o["items"].sort(key=lambda i: i["day"])
    order = lambda c: (-ORDER[c["stage"]], c["items"][0]["day"])
    return sorted(cards.values(), key=order), sorted(not_due, key=lambda c: c["items"][0]["day"])


def message(card: dict, lang: str, school: str, app_url: str | None) -> str:
    """The reminder in the student's language: the coming lessons to pay before they start, the lessons still owed,
    how to pay."""
    from .i18n import t_in
    from .money import fmt, nice_date
    line = lambda i: (f"- {nice_date(i['day'])} · {i['subject'] or ''}{(' · ' + i['tutor']) if i['tutor'] else ''}: "
                      f"{fmt(i['amount'], i['currency'], lang) if i['amount'] is not None else '—'}")
    coming = [i for i in card["items"] if not i["late"]]
    late = [i for i in card["items"] if i["late"]]
    parts = [t_in(lang, "reminders.msg_hello", name=card["name"], school=school)]
    if coming:
        parts.append(t_in(lang, "reminders.msg_coming") + "\n" + "\n".join(line(i) for i in coming))
    if late:
        parts.append(t_in(lang, "reminders.msg_late") + "\n" + "\n".join(line(i) for i in late))
    parts.append(t_in(lang, "reminders.msg_pay_url", url=app_url + "/pay") if app_url else
                 t_in(lang, "reminders.msg_pay"))
    parts.append(t_in(lang, "reminders.msg_thanks"))
    return "\n\n".join(parts)


def mark_sent(db, user: dict, person_id: int, pairs: list[str], amount) -> int:
    """Record a reminder as sent (key:stage pairs). Returns the change log id (Undo)."""
    stage = max((p.rsplit(":", 1)[1] for p in pairs), key=lambda s: ORDER.get(s, -1))
    rid = db.insert("reminders_sent", {"person_id": person_id, "stage": stage, "lesson_keys": ",".join(pairs),
                                       "amount": amount, "sent_at": now_utc(), "sent_by": user["name"]})
    log = db.insert("change_log", {"at": now_utc(), "user_id": user["id"], "who": user["name"], "entity": "reminder",
                                   "row_id": rid, "action": "reminder_sent"})
    db.commit()
    return log


def history(db, limit=30) -> list[dict]:
    return db.all("SELECT r.*, u.name FROM reminders_sent r JOIN users u ON u.id = r.person_id "
                  "ORDER BY r.id DESC LIMIT ?", limit)


def overdue(db, rules, today: date) -> dict[int, int]:
    """{person id: days the oldest owed lesson is late} for students over the rule's limit (empty when the rule is
    'keep teaching')."""
    conf = settings(db)
    if conf["rule"] == "keep":
        return {}
    out: dict[int, int] = {}
    for r in owed_rows(db, rules):
        days = (today - date.fromisoformat(r["day"])).days
        if days > conf["days"]:
            out[r["person_id"]] = max(out.get(r["person_id"], 0), days)
    return out
