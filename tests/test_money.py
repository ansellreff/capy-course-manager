"""The CapyCourse money rules (docs/studies/CAPYCOURSE_EXCEL_STUDY.md), the same as the Excel formulas."""
from capy.money import convert, fmt, nice_date, parse_amount, parse_day, terms

RATES = {("English", "Private"): (45000, 5000), ("Mandarin", "Group"): (100000, 10000), ("Japanese", "Private"): (None, None)}


def t(student, tutor=None, courses=("English",), rate=500.0, typed=None):
    return terms(student, tutor, list(courses), RATES, 5000, rate, typed)


def test_course_rate_is_used_when_the_student_has_no_price():
    r = t({"subject": "English", "class_type": "Private"})
    assert (r["price"], r["admin_fee"], r["tutor_fee"]) == (45000, 5000, 40000)


def test_students_own_price_wins_over_the_course_rate():
    assert t({"subject": "English", "class_type": "Private", "price": 60000})["tutor_fee"] == 55000


def test_typed_lesson_price_wins_over_everything():
    assert t({"subject": "English", "class_type": "Private", "price": 60000}, typed=70000)["price"] == 70000


def test_students_own_admin_fee_wins_even_zero():
    r = t({"subject": "Mandarin", "class_type": "Group", "admin_fee": 0}, courses=("Mandarin",))
    assert (r["admin_fee"], r["tutor_fee"]) == (0, 100000)


def test_admin_fee_free_tutor_keeps_everything():
    r = t({"subject": "English", "class_type": "Private"}, tutor={"admin_fee_free": 1})
    assert r["admin_fee"] == 0 and r["tutor_fee"] == 45000


def test_course_rate_admin_fee_then_default():
    assert t({"subject": "Mandarin", "class_type": "Group"}, courses=("Mandarin",))["admin_fee"] == 10000
    assert t({"subject": "Japanese", "class_type": "Private"})["admin_fee"] == 5000      # rate has none: default


def test_empty_subject_takes_the_tutors_only_course():
    assert t({"class_type": "Private"}, courses=("English",))["subject"] == "English"
    assert t({"class_type": "Private"}, courses=("English", "Mandarin"))["subject"] == ""


def test_ntd_student_price_and_admin_fee_count_in_rupiah_at_the_rate():
    r = t({"subject": "English", "class_type": "Private", "price": 400, "admin_fee": 30, "price_currency": "NTD"},
          rate=500.0)
    assert (r["price"], r["admin_fee"], r["tutor_fee"]) == (200000, 15000, 185000)


def test_amounts_are_shown_and_read_exactly():
    assert fmt(45000, "IDR", "en") == "Rp 45,000"
    assert fmt(45000, "IDR", "id") == "Rp 45.000"
    assert fmt(400, "NTD") == "NT$ 400"
    assert parse_amount("Rp 45.000") == 45000 and parse_amount("45,000") == 45000 and parse_amount("") is None
    assert convert(400, "NTD", "IDR", 500.0) == 200000


def test_dates_are_never_ambiguous():
    assert nice_date("2026-11-05") == "5 Nov 2026"
    for typed in ("5 Nov 2026", "5 november 2026", "05/11/2026", "2026-11-05", "5 Nov. 2026"):
        assert parse_day(typed) == "2026-11-05", typed
    assert parse_day("17 Agustus 2026") == "2026-08-17" and parse_day("1 Mei 2026") == "2026-05-01"
    for bad in ("31/02/2026", "11/2026", "tomorrow"):
        try:
            parse_day(bad)
            assert False, bad
        except ValueError:
            pass
