"""Weekly times -> lessons, time zones, moving, reporting, students' answers, switching tutor, substitutes
(made-up data only)."""
from datetime import date, timedelta

from capy import schedule
from capy.db import get_db
from conftest import post
from test_app import add, add_student, add_tutor, sign_in_with_code


def test_times_are_stored_once_and_shown_in_each_zone():
    assert schedule.to_utc("2026-12-07", "16:00", "+7") == "2026-12-07T09:00"
    assert schedule.local("2026-12-07T09:00", "+8").strftime("%H:%M") == "17:00"
    assert schedule.parse_time("9.30") == "09:30" and schedule.parse_time("16:00") == "16:00"


def test_only_present_lessons_count():
    base = {"status": "scheduled", "sessions": None}
    assert schedule.counts({**base, "attendance": "present"}) == 1
    assert schedule.counts({**base, "attendance": "present", "sessions": 2}) == 2
    assert schedule.counts({**base, "attendance": "absent"}) == 0
    assert schedule.counts({**base, "attendance": "present", "status": "cancelled"}) == 0


def setup_people(admin):
    """-> (tutor id, person id, course id)"""
    tid = add_tutor(admin)
    pid, cid = add_student(admin, tutor_id=tid)
    return tid, pid, cid


def weekly_time(admin, cid, weekday=None):
    weekday = (date.today().weekday() + 1) % 7 if weekday is None else weekday       # tomorrow's weekday
    r = add(admin, "slot", {"student_id": str(cid), "weekday": str(weekday), "start_time": "16:00", "minutes": "60",
                            "tz": "+7", "active": "1"})
    assert r.status_code == 302, r.data[:300]
    return weekday


def first_lesson(app, cid, future=False):
    with app.app_context():
        q = "SELECT * FROM lessons WHERE student_id = ?" + (" AND start_utc > ?" if future else "")
        args = (cid, schedule.utc_now()) if future else (cid,)
        return get_db().one(q + " ORDER BY start_utc LIMIT 1", *args)


def course_values(tid, status="active"):
    return {"tutor_id": str(tid), "class_type": "Private", "price_currency": "IDR", "status": status}


def test_weekly_time_makes_four_weeks_of_lessons(admin, app):
    _, pid, cid = setup_people(admin)
    weekly_time(admin, cid)
    admin.get("/")                       # the home page makes lessons too: still none before the weekly time existed
    with app.app_context():
        rows = get_db().all("SELECT * FROM lessons WHERE student_id = ?", cid)
    assert 4 <= len(rows) <= 5 and all(r["start_time"] == "16:00" for r in rows)
    assert all(r["day"] >= date.today().isoformat() for r in rows)
    assert b"Student A" in admin.get("/schedule").data or b"Student A" in admin.get(
        f"/schedule?week={(date.today() + timedelta(days=7)).isoformat()}").data


def test_moved_lesson_is_not_made_again(admin, app):
    _, pid, cid = setup_people(admin)
    weekly_time(admin, cid)
    first = first_lesson(app, cid)
    moved = (date.fromisoformat(first["day"]) + timedelta(days=1)).isoformat()
    r = add(admin, "lesson", {"student_id": str(cid), "day": moved, "start_time": "18:00", "minutes": "60", "tz": "+7",
                              "status": "scheduled"}, row_id=first["id"])
    assert r.status_code == 302
    with app.app_context():
        db = get_db()
        schedule.make_lessons(db, date.today(), date.today() + timedelta(days=28))
        db.commit()
        same = db.all("SELECT * FROM lessons WHERE slot_id = ? AND slot_day = ?", first["slot_id"], first["slot_day"])
    assert len(same) == 1 and same[0]["day"] == moved
    assert b"moved from" in admin.get(f"/lessons/{first['id']}").data


def test_tutor_reports_own_lesson_only(admin, client, app):
    tid, pid, cid = setup_people(admin)
    weekly_time(admin, cid)
    lid = first_lesson(app, cid)["id"]
    other = add_tutor(admin, name="Tutor Two", email="two@example.com")
    sign_in_with_code(admin, client, f"/tutors/{other}", "tutorpass2")
    assert client.get(f"/edit/report/{lid}").status_code == 403
    assert client.get(f"/lessons/{lid}").status_code == 403


def test_lessons_own_tutor_reports_and_sees_the_pay(admin, client, app):
    tid, pid, cid = setup_people(admin)
    weekly_time(admin, cid)
    lid = first_lesson(app, cid)["id"]
    sign_in_with_code(admin, client, f"/tutors/{tid}", "tutorpass1")
    r = add(client, "report", {"attendance": "present", "sessions": "2", "topic": "Past tense", "homework": "Page 4"},
            row_id=lid)
    assert r.status_code == 302
    page = client.get(f"/lessons/{lid}").data
    assert b"Past tense" in page and b"Rp 80,000" in page          # 2 sessions x (45,000 - 5,000)


def test_switching_the_tutor_moves_the_coming_lessons(admin, app):
    tid, pid, cid = setup_people(admin)
    weekly_time(admin, cid)
    t2 = add_tutor(admin, name="Tutor Two", email="two@example.com")
    add(admin, "course", {"user_id": str(pid), **course_values(t2)}, row_id=cid)
    with app.app_context():
        tutors = {r["tutor_id"] for r in get_db().all("SELECT tutor_id FROM lessons WHERE student_id = ? AND "
                                                       "start_utc > ?", cid, schedule.utc_now())}
    assert tutors == {t2}


def test_substitute_teaches_one_lesson_and_keeps_it(admin, client, app):
    tid, pid, cid = setup_people(admin)
    weekly_time(admin, cid)
    les = first_lesson(app, cid, future=True)
    sub = add_tutor(admin, name="Tutor Sub", email="sub@example.com", admin_fee_free="1")
    r = add(admin, "lesson", {"student_id": str(cid), "tutor_id": str(sub), "day": les["day"], "start_time": "16:00",
                              "minutes": "60", "tz": "+7", "status": "scheduled"}, row_id=les["id"])
    assert r.status_code == 302
    page = admin.get(f"/lessons/{les['id']}").data
    assert b"substitute for Tutor One" in page and b"Rp 45,000" in page      # admin-fee-free substitute: whole price
    # changing the course again does not take the lesson back from the substitute
    add(admin, "course", {"user_id": str(pid), **course_values(tid)}, row_id=cid)
    assert first_lesson(app, cid, future=True)["tutor_id"] == sub
    # the substitute sees and may report it; the course's own tutor may not
    sign_in_with_code(admin, client, f"/tutors/{sub}", "subpass12")
    assert client.get(f"/edit/report/{les['id']}").status_code == 200


def test_student_answers_own_coming_lesson(admin, client, app):
    _, pid, cid = setup_people(admin)
    weekly_time(admin, cid)
    lid = first_lesson(app, cid, future=True)["id"]
    sign_in_with_code(admin, client, f"/students/{pid}", "studpass1")
    assert b"I can&#39;t come" in client.get("/").data          # the apostrophe is escaped in the page
    post(client, f"/lessons/{lid}/reply", {"answer": "declined"})
    with app.app_context():
        assert get_db().value("SELECT reply FROM lessons WHERE id = ?", lid) == "declined"
    assert client.get("/schedule").status_code == 403
    assert client.get(f"/edit/report/{lid}").status_code == 403


def test_on_break_removes_coming_untouched_lessons(admin, app):
    tid, pid, cid = setup_people(admin)
    weekly_time(admin, cid)
    add(admin, "course", {"user_id": str(pid), **course_values(tid, "break")}, row_id=cid)
    with app.app_context():
        assert get_db().value("SELECT COUNT(*) FROM lessons WHERE student_id = ?", cid) == 0
    add(admin, "course", {"user_id": str(pid), **course_values(tid, "active")}, row_id=cid)
    with app.app_context():
        assert get_db().value("SELECT COUNT(*) FROM lessons WHERE student_id = ?", cid) >= 4


def test_schedule_pages_show_in_both_languages(admin):
    _, pid, cid = setup_people(admin)
    weekly_time(admin, cid)
    for lang in ("en", "id"):
        admin.get(f"/lang/{lang}")
        for url in ("/", "/schedule", "/to-report", f"/students/{pid}", "/edit/slot/new", "/edit/lesson/new"):
            assert admin.get(url).status_code == 200, (lang, url)
