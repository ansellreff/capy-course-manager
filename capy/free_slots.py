"""Free slots and each tutor's weekly load (milestone 8, N5).

Teaching hours: the times a tutor can teach (day, from, to, time zone; 'to' at or before 'from' = past midnight).
Free times of a week = the teaching hours minus that week's lessons of the tutor (substitutes count for the tutor
who teaches; cancelled lessons don't), pieces of at least 30 minutes. Load = the week's lesson hours against the
healthy hours per week (Settings, one number for everyone, starting at 30). All worked out, nothing stored."""
from datetime import date, datetime, time, timedelta, timezone

from . import schedule

MIN_FREE = 30                    # minutes: a shorter gap is not a free slot
DEFAULT_HEALTHY = 30
NEAR = 0.85                      # orange from 85 % of the healthy hours


def healthy_hours(db) -> int:
    v = db.setting("healthy_hours")
    try:
        return int(v) if v not in (None, "") else DEFAULT_HEALTHY
    except ValueError:
        return DEFAULT_HEALTHY


def hours_of(db, tutor_id: int) -> list[dict]:
    return db.all("SELECT * FROM teaching_hours WHERE tutor_id = ? AND COALESCE(removed, 0) = 0 "
                  "ORDER BY weekday, start_time", tutor_id)


def _at(day: date, hhmm: str, tz: str) -> datetime:
    h, m = (int(x) for x in hhmm.split(":"))
    return datetime.combine(day, time(h, m), tzinfo=schedule.zone(tz))


def window(day: date, h: dict) -> tuple[datetime, datetime]:
    """One teaching hour on one day, as two moments (the end past midnight when 'to' <= 'from')."""
    start = _at(day, h["start_time"], h["tz"])
    end = _at(day, h["end_time"], h["tz"])
    if end <= start:
        end += timedelta(days=1)
    return start, end


def windows(hours: list[dict], monday: date) -> list[tuple[datetime, datetime]]:
    out = []
    for i in range(7):
        day = monday + timedelta(days=i)
        out += [window(day, h) for h in hours if h["weekday"] == day.weekday()]
    return merge(out)


def merge(spans):
    out = []
    for s, e in sorted(spans):
        if out and s <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], e))
        else:
            out.append((s, e))
    return out


def minus(free, busy):
    """The parts of `free` not covered by `busy` (both lists of (start, end))."""
    out = []
    for s, e in free:
        pieces = [(s, e)]
        for bs, be in busy:
            nxt = []
            for ps, pe in pieces:
                if be <= ps or bs >= pe:
                    nxt.append((ps, pe))
                    continue
                if bs > ps:
                    nxt.append((ps, bs))
                if be < pe:
                    nxt.append((be, pe))
            pieces = nxt
        out += pieces
    return out


def week_lessons(db, tutor_id: int, monday: date, tz: str) -> list[dict]:
    first = schedule.to_utc(monday.isoformat(), "00:00", tz)
    last = schedule.to_utc((monday + timedelta(days=7)).isoformat(), "00:00", tz)
    return db.all("SELECT start_utc, minutes FROM lessons WHERE tutor_id = ? AND status != 'cancelled' "
                  "AND start_utc >= ? AND start_utc < ? ORDER BY start_utc", tutor_id, first, last)


def busy(lessons: list[dict]):
    out = []
    for les in lessons:
        s = datetime.fromisoformat(les["start_utc"]).replace(tzinfo=timezone.utc)
        out.append((s, s + timedelta(minutes=les["minutes"])))
    return out


def level(hours: float, healthy: int) -> str:
    if healthy and hours > healthy:
        return "over"
    if healthy and hours >= healthy * NEAR:
        return "near"
    return "ok"


def tutor_week(db, tutor_id: int, monday: date, tz: str, healthy: int | None = None,
               now: datetime | None = None) -> dict:
    """One tutor's week: load (hours, of healthy, level, percent for the bar) and the free times still ahead, in the
    viewer's zone (a time already past is no use for placing a student)."""
    healthy = healthy_hours(db) if healthy is None else healthy
    hours = hours_of(db, tutor_id)
    lessons = week_lessons(db, tutor_id, monday, tz)
    booked = sum(les["minutes"] for les in lessons) / 60
    now = datetime.now(timezone.utc) if now is None else now
    soon = now.replace(second=0, microsecond=0) + timedelta(minutes=(-now.minute) % 30)    # the next :00 or :30
    free = [(max(s, soon), e) for s, e in minus(windows(hours, monday), busy(lessons)) if e > soon]
    free = [(s, e) for s, e in free if (e - s) >= timedelta(minutes=MIN_FREE)]       # only what is still ahead
    zone = schedule.zone(tz)
    days: dict[date, list] = {}
    for s, e in free:
        ls, le = s.astimezone(zone), e.astimezone(zone)
        days.setdefault(ls.date(), []).append({"from": ls.strftime("%H:%M"), "to": le.strftime("%H:%M"),
                                               "minutes": int((e - s).total_seconds() // 60)})
    return {"hours": hours, "booked": round(booked, 2), "healthy": healthy, "level": level(booked, healthy),
            "percent": min(100, round(booked * 100 / healthy)) if healthy else 0,
            "free": sorted(days.items()), "free_hours": round(sum((e - s).total_seconds() for s, e in free) / 3600, 2),
            "n_lessons": len(lessons)}


def slot_notes(db, tutor_id: int | None, weekday: int, start: str, minutes: int, tz: str,
               slot_id: int | None = None) -> list[tuple[str, dict]]:
    """Notes for a weekly time in its preview (never a stop): outside the tutor's teaching hours, or more weekly
    hours than healthy. -> [(text key, values)]."""
    if not tutor_id:
        return []
    out = []
    hours = hours_of(db, tutor_id)
    name = db.value("SELECT u.name FROM tutors t JOIN users u ON u.id = t.user_id WHERE t.id = ?", tutor_id) or ""
    monday = schedule.week_start(schedule.today_in(tz))
    day = monday + timedelta(days=weekday)
    s = _at(day, start, tz)
    e = s + timedelta(minutes=minutes)
    if hours:
        spans = []                                   # teaching hours around that day (time zones may shift a day)
        for k in (-1, 0, 1):
            d = day + timedelta(days=k)
            spans += [window(d, h) for h in hours if h["weekday"] == d.weekday()]
        if not any(ws <= s and e <= we for ws, we in merge(spans)):
            out.append(("slot.outside_hours", {"name": name}))
    weekly = db.value("SELECT COALESCE(SUM(sl.minutes), 0) FROM slots sl JOIN students st ON st.id = sl.student_id "
                      "WHERE st.tutor_id = ? AND sl.active = 1 AND st.status = 'active' AND sl.id != ?",
                      tutor_id, slot_id or 0) or 0
    total = (weekly + minutes) / 60
    healthy = healthy_hours(db)
    if healthy and total > healthy:
        out.append(("slot.over_healthy", {"name": name, "hours": f"{total:g}", "healthy": healthy}))
    return out
