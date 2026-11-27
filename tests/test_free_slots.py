"""Milestone 8 (version 0.10), part 2: teaching hours, free slots and each tutor's weekly load, the notes on a
weekly time, and the hours in the one updated Excel copy (Setup BB:BF, AC26). MADE-UP data only."""
from datetime import date, timedelta
from io import BytesIO

from openpyxl import load_workbook

from capy import schedule
from capy.db import get_db
from conftest import keep_csrf, post
from test_app import add, add_student, add_tutor, last_id, sign_in_with_code


def next_monday() -> date:
    return schedule.week_start(schedule.today_in("+7")) + timedelta(days=7)


def hours(admin, tid, weekday, start, end, tz="+7"):
    return add(admin, "teaching_hours", {"tutor_id": str(tid), "weekday": str(weekday), "start_time": start,
                                         "end_time": end, "tz": tz})


def lesson(admin, cid, day: date, at: str, minutes=60, tutor_id="", status="scheduled") -> int:
    r = add(admin, "lesson", {"student_id": str(cid), "tutor_id": str(tutor_id), "day": day.isoformat(),
                              "start_time": at, "minutes": str(minutes), "tz": "+7", "status": status, "price": "",
                              "note": ""})
    return last_id(r)


def test_free_times_are_the_teaching_hours_minus_the_weeks_lessons(admin):
    tid = add_tutor(admin)
    pid, cid = add_student(admin, tutor_id=tid)
    monday = next_monday()
    hours(admin, tid, 0, "14:00", "20:00")                      # Monday 14-20
    hours(admin, tid, 4, "22:00", "01:00")                      # Friday, past midnight
    hours(admin, tid, 2, "15:00", "17:00", tz="+8")             # Wednesday in Taiwan time = 14-16 in Indonesia
    lesson(admin, cid, monday, "16:00")                         # 16-17 taken
    lesson(admin, cid, monday, "18:00", status="cancelled")     # cancelled: still free, not counted
    other = add_tutor(admin, name="Tutor Two", email="two@example.com")
    _, other_cid = add_student(admin, name="Student B", tutor_id=other)
    lesson(admin, other_cid, monday + timedelta(days=2), "14:00", minutes=30, tutor_id=tid)    # a substitute lesson
    page = admin.get(f"/schedule/free?week={monday.isoformat()}").data.decode()
    assert "14:00–16:00" in page and "17:00–20:00" in page and "22:00–01:00" in page
    assert "14:30–16:00" in page                                 # Wednesday after the 30-minute substitute lesson
    assert "1.5 of 30 hours" in page                              # 60 + 30 minutes; the cancelled one not counted
    assert admin.get(f"/tutors/{tid}").data.decode().count("Teaching hours") >= 1


def test_the_load_turns_over_and_a_weekly_time_gets_notes(admin, app):
    tid = add_tutor(admin)
    pid, cid = add_student(admin, tutor_id=tid)
    hours(admin, tid, 0, "14:00", "20:00")
    with app.app_context():
        db = get_db()
        db.set_setting("healthy_hours", 1)
        db.commit()
    slot = {"student_id": str(cid), "weekday": "2", "start_time": "10:00", "minutes": "90", "tz": "+7",
            "valid_from": "", "valid_until": "", "active": "1"}
    page = post(admin, "/edit/slot/new", {**slot, "step": "preview"}).data.decode()
    assert "outside Tutor One&#39;s teaching hours" in page or "outside Tutor One's teaching hours" in page
    assert "teaches 1.5 hours a week, more than the healthy 1" in page
    assert "before_fp" in page                                   # only notes: it can still be saved
    monday = next_monday()
    lesson(admin, cid, monday, "14:00", minutes=90)
    page = admin.get(f"/schedule/free?week={monday.isoformat()}").data.decode()
    assert "badge-load-over" in page and "over the healthy hours" in page


def test_a_tutor_sets_their_own_hours_and_sees_only_their_own_card(admin, client, app):
    tid = add_tutor(admin)
    other = add_tutor(admin, name="Tutor Two", email="two@example.com")
    hours(admin, other, 1, "09:00", "12:00")
    with app.app_context():
        other_hours = get_db().value("SELECT id FROM teaching_hours WHERE tutor_id = ?", other)
    sign_in_with_code(admin, client, f"/tutors/{tid}", "tutorpass1")
    assert b"Teaching hours" in client.get("/profile").data
    r = hours(client, tid, 3, "08:00", "12:00")
    assert r.headers["Location"].endswith("/profile#hours")
    page = post(client, "/edit/teaching_hours/new", {"tutor_id": str(other), "weekday": "1", "start_time": "08:00",
                                                     "end_time": "09:00", "tz": "+7", "step": "preview"})
    assert b"before_fp" not in page.data                          # another tutor's hours: refused
    assert client.get(f"/edit/teaching_hours/{other_hours}").status_code == 403
    free = client.get("/schedule/free").data.decode()
    assert "Tutor One" in free and "Tutor Two" not in free
    assert "0 of 30 hours" in client.get("/").data.decode()       # the tutor's Home: this week's load
    assert client.get("/schedule/free?subject=English").status_code == 200


def test_the_same_start_and_end_and_a_wrong_healthy_number_are_refused(admin):
    tid = add_tutor(admin)
    page = post(admin, "/edit/teaching_hours/new", {"tutor_id": str(tid), "weekday": "0", "start_time": "10:00",
                                                    "end_time": "10:00", "tz": "+7", "step": "preview"})
    assert b"The start and the end are the same time." in page.data
    page = post(admin, "/edit/settings/1", {"admin_fee_default": "5000", "start_date": "", "slip_footer": "",
                                            "slip_footer_en": "", "signed_by": "", "healthy_hours": "200",
                                            "step": "preview"})
    assert b"from 1 to 80" in page.data


def test_teaching_hours_reach_the_excel_copy_and_come_back(admin, app):
    from test_excel_export import workbook
    from test_tutor_pay import import_bytes
    import_bytes(admin, workbook())
    with app.app_context():
        tina = get_db().value("SELECT t.id FROM tutors t JOIN users u ON u.id = t.user_id WHERE u.name = 'Tina'")
    hours(admin, tina, 0, "14:00", "20:00")
    wb = load_workbook(BytesIO(post(admin, "/data/excel").data))
    setup = wb["CAPYCOURSE SETUP"]
    assert [setup.cell(5, c).value for c in range(54, 59)] == ["Teacher (teaching hours)", "Day", "From", "Until",
                                                               "Time zone"]
    assert [setup.cell(6, c).value for c in range(54, 59)] == ["Tina", "Monday", "14:00", "20:00", "GMT+7"]
    setup["BB7"], setup["BC7"], setup["BD7"], setup["BE7"], setup["BF7"] = "Tina", "Tuesday", "09:00", "12:00", "GMT+8"
    setup["AC26"] = 25
    out = BytesIO()
    wb.save(out)                                                    # a made-up test copy only
    import_bytes(admin, out.getvalue())
    keep_csrf(admin)
    with app.app_context():
        db = get_db()
        rows = db.all("SELECT weekday, start_time, end_time, tz FROM teaching_hours WHERE tutor_id = ? "
                      "AND COALESCE(removed, 0) = 0 ORDER BY weekday", tina)
        assert [(r["weekday"], r["start_time"], r["end_time"], r["tz"]) for r in rows] == \
            [(0, "14:00", "20:00", "+7"), (1, "09:00", "12:00", "+8")]
        assert db.setting("healthy_hours") in (25, "25")
