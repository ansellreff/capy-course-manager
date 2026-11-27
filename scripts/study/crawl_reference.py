r"""Second, thorough study of the reference site (owner's OK, 26 Nov 2026): a fixed list of steps through the DEMO
account, at a person's pace (5 s between steps), in the separate Edge study window (start_study_browser.ps1).
Nothing is typed into the site's forms, nothing is saved, sent or deleted: only pages are opened, tabs and "add"
buttons clicked to SEE their forms, and dialogs closed again.

For every step: a screenshot and a text file in materials\reference\crawl_2\ (private, never uploaded) with the page
text, every link / button, and every form field with its label, type and choices (for studying the forms).
Usage: .venv\Scripts\python.exe scripts\study\crawl_reference.py"""
import json
import os
import sys
import time

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "materials", "reference", "crawl_2")
CDP = "http://127.0.0.1:9222"
BASE = "https://damping.asia"
PAUSE = 5
PC, PHONE = {"width": 1280, "height": 860}, {"width": 390, "height": 844}
S1 = "/guru/siswa/35a00861-e9b2-4b79-842a-67bce50ef24b"        # demo students (from the first study)
S2 = "/guru/siswa/d6c54d5a-fa5d-4321-847b-8a270b183797"

# (name, action, argument, viewport) ; actions: open, click (button / tab text), close (Escape)
STEPS = [
    ("t01_login", "open", "/login", PC),
    ("t02_demo", "click", "Coba Demo Sekarang|Try Demo Now|Try demo", PC),
    ("t03_home_pc", "open", "/guru", PC),
    ("t04_home_phone", "open", "/guru", PHONE),
    ("t05_schedule_phone", "open", "/guru/jadwal", PHONE),
    ("t06_schedule_pc", "open", "/guru/jadwal", PC),
    ("t07_students_phone", "open", "/guru/siswa", PHONE),
    ("t08_add_student_phone", "click", "Add student|Tambah siswa", PHONE),
    ("t09_close", "close", "", PHONE),
    ("t10_student_summary_phone", "open", S1, PHONE),
    ("t11_student_sessions", "click", "Sessions|Sesi", PHONE),
    ("t12_add_session_form", "click", "Add|Tambah", PHONE),
    ("t13_close", "close", "", PHONE),
    ("t14_session_notes", "click", "Session Notes|Catatan Sesi", PHONE),
    ("t15_syllabus", "click", "Syllabus|Silabus", PHONE),
    ("t16_attendance", "click", "Attendance|Kehadiran", PHONE),
    ("t17_fill_month", "click", "Fill a month of attendance|Isi absensi sebulan", PHONE),
    ("t18_close", "close", "", PHONE),
    ("t19_exercises", "click", "Exercises|Latihan", PHONE),
    ("t20_messages", "click", "Messages|Pesan", PHONE),
    ("t21_programs_add", "open", S1, PHONE),
    ("t22_add_program", "click", "Add Program|Tambah Program", PHONE),
    ("t23_close", "close", "", PHONE),
    ("t24_edit_student", "click", "Edit student|Ubah siswa", PHONE),
    ("t25_close", "close", "", PHONE),
    ("t26_student2_pc", "open", S2, PC),
    ("t27_finance_phone", "open", "/guru/keuangan", PHONE),
    ("t28_finance_pc", "open", "/guru/keuangan", PC),
    ("t29_invoice_history", "click", "History|Riwayat", PC),
    ("t30_close", "close", "", PC),
    ("t31_outstanding", "click", "Tap for a breakdown by student/subject/month|Ketuk untuk rincian", PC),
    ("t32_close", "close", "", PC),
    ("t33_expenses", "open", "/guru/pengeluaran", PHONE),
    ("t34_add_expense", "click", "Add Expense|Tambah Pengeluaran", PHONE),
    ("t35_close", "close", "", PHONE),
    ("t36_reminder_settings", "open", "/guru/reminder-settings", PHONE),
    ("t37_profile_phone", "open", "/guru/profil", PHONE),
    ("t38_profile_pc", "open", "/guru/profil", PC),
    ("t39_my_payments", "open", "/guru/pembayaran-saya", PHONE),
    ("t40_team_pc", "open", "/guru/tim", PC),
    ("t41_team_student", "click", "Student|Siswa", PC),
    ("t42_team_relationships", "click", "Relationships|Hubungan", PC),
    ("t43_team_docs", "click", "Team Documentation|Dokumentasi Tim", PC),
    ("t44_team_finance", "click", "Finance|Keuangan", PC),
    ("t45_team_payroll", "click", "Payroll|Penggajian", PC),
    ("t46_team_settings", "click", "Settings|Pengaturan", PC),
    ("t47_invite_tutor", "click", "Invite Tutor|Undang Tutor", PC),
    ("t48_close", "close", "", PC),
    ("t49_team_phone", "open", "/guru/tim", PHONE),
    ("t50_recap", "open", "/guru/rekap", PHONE),
    ("t51_tools", "open", "/guru/tools", PHONE),
    ("t52_training", "open", "/guru/pelatihan", PHONE),
    ("t53_card", "open", "/guru/kartu", PHONE),
    ("t54_brand", "open", "/guru/brand", PHONE),
    ("t55_portfolio", "open", "/guru/portofolio", PHONE),
    ("t56_sharing", "open", "/guru/berbagi", PHONE),
    ("t57_requests", "open", "/guru/permintaan", PHONE),
    ("t58_prospects", "open", "/guru/calon-siswa", PHONE),
    ("t59_testimonials", "open", "/guru/testimoni", PHONE),
    ("t60_notifications", "click", "Notifications|Notifikasi", PHONE),
    ("t61_close", "close", "", PHONE),
    # parent portal (the demo's own access code)
    ("p01_login", "open", "/ortu/login", PHONE),
    ("p02_code_tab", "click", "Code from teacher|Kode dari guru", PHONE),
    ("p03_fill", "fill", "DEMO01", PHONE),
    ("p04_enter", "click", "Enter Portal|Masuk Portal", PHONE),
    ("p05_sessions", "click", "Sessions|Sesi", PHONE),
    ("p06_tasks", "click", "Tasks|Tugas", PHONE),
    ("p07_pay_tab", "click", "Pay|Bayar", PHONE),
    ("p08_payments", "open", "/ortu/bayar", PHONE),
    ("p09_how_to_pay", "click", "How to Pay|Cara Bayar", PHONE),
    ("p10_close", "close", "", PHONE),
    ("p11_outside", "click", "PAY OUTSIDE RECORDED INVOICES|BAYAR DI LUAR TAGIHAN", PHONE),
    ("p12_close", "close", "", PHONE),
    ("p13_messages", "open", "/ortu/pesan", PHONE),
    ("p14_profile", "open", "/ortu/profil", PHONE),
    ("p15_materials", "open", "/ortu/materi", PHONE),
    ("p16_portfolio", "open", "/ortu/portofolio", PHONE),
    ("p17_payments_pc", "open", "/ortu/bayar", PC),
    # student portal
    ("s01_login", "open", "/siswa/login", PHONE),
    ("s02_fill", "fill", "DEMO01", PHONE),
    ("s03_enter", "click", "Sign in|Masuk", PHONE),
    ("s04_materials", "open", "/siswa/materi", PHONE),
    ("s05_grades", "open", "/siswa/nilai", PHONE),
    ("s06_certificates", "open", "/siswa/sertifikat", PHONE),
    ("s07_questions", "open", "/siswa/soal", PHONE),
]

FIELDS_JS = """() => [...document.querySelectorAll('input, select, textarea, [role=switch], [role=checkbox]')]
  .filter(e => e.offsetParent !== null || e.type === 'file')
  .map(e => {
    const id = e.id && document.querySelector(`label[for="${e.id}"]`);
    const wrap = e.closest('label') || e.closest('div');
    return {tag: e.tagName.toLowerCase(), type: e.type || e.getAttribute('role') || '',
            label: ((id && id.innerText) || e.getAttribute('aria-label') || e.placeholder ||
                    (wrap && wrap.innerText) || '').trim().slice(0, 80),
            options: e.tagName === 'SELECT' ? [...e.options].map(o => o.text.trim()).slice(0, 20) : undefined,
            required: e.required || undefined};
  })"""


def capture(page, name):
    os.makedirs(OUT, exist_ok=True)
    page.screenshot(path=os.path.join(OUT, f"{name}.png"), full_page=True)
    text = page.inner_text("body")
    items = page.eval_on_selector_all(
        "a[href], button, [role=button], [role=tab]",
        "els => els.map(e => (e.innerText || e.getAttribute('aria-label') || '').trim().replace(/\\s+/g, ' ')"
        " + ' -> ' + (e.getAttribute('href') || e.getAttribute('role') || e.tagName.toLowerCase()))")
    fields = page.evaluate(FIELDS_JS)
    with open(os.path.join(OUT, f"{name}.txt"), "w", encoding="utf-8") as f:
        f.write(f"URL: {page.url}\n\n--- TEXT ---\n{text}\n\n--- LINKS / BUTTONS ---\n")
        f.write("\n".join(dict.fromkeys(i for i in items if i.strip(" ->"))))
        f.write("\n\n--- FORM FIELDS ---\n" + json.dumps(fields, ensure_ascii=False, indent=1))


def click(page, names):
    """Click the VISIBLE button / tab with that text (a phone layout keeps hidden copies of some buttons)."""
    for name in names.split("|"):
        for loc in (page.get_by_role("button", name=name, exact=True), page.get_by_role("tab", name=name, exact=True),
                    page.get_by_text(name, exact=True)):
            loc = loc.filter(visible=True)
            if loc.count():
                loc.first.click(timeout=15000)
                return True
    return False


# The retry (27 Nov 2026): only the steps that were missed, each with the page it needs opened first.
RETRY = [
    ("t10_student_summary", "open", S1, PHONE), ("t11_student_sessions", "click", "Sessions|Sesi", PHONE),
    ("t12_add_session_form", "click", "Add|Tambah", PHONE), ("t13_close", "close", "", PHONE),
    ("t14_session_notes", "click", "Session Notes|Catatan Sesi", PHONE), ("t15_syllabus", "click", "Syllabus|Silabus", PHONE),
    ("t16_attendance", "click", "Attendance|Kehadiran", PHONE),
    ("t17_fill_month", "click", "Fill a month of attendance|Isi absensi sebulan", PHONE), ("t18_close", "close", "", PHONE),
    ("t19_exercises", "click", "Exercises|Latihan", PHONE), ("t20_messages", "click", "Messages|Pesan", PHONE),
    ("t21_programs_add", "open", S1, PHONE), ("t22_add_program", "click", "Add Program|Tambah Program", PHONE),
    ("t23_close", "close", "", PHONE), ("t24_edit_student", "click", "Edit student|Ubah siswa", PHONE),
    ("t25_close", "close", "", PHONE),
    ("t07_students", "open", "/guru/siswa", PHONE), ("t08_add_student", "click", "Add student|Tambah siswa", PHONE),
    ("t09_close", "close", "", PHONE),
    ("t28_finance", "open", "/guru/keuangan", PHONE),
    ("t31_outstanding", "click", "Tap for a breakdown by student/subject/month|Ketuk untuk rincian", PHONE),
    ("t32_close", "close", "", PHONE),
    ("t54_brand", "open", "/guru/brand", PHONE), ("t55_portfolio", "open", "/guru/portofolio", PHONE),
    ("t56_sharing", "open", "/guru/berbagi", PHONE), ("t57_requests", "open", "/guru/permintaan", PHONE),
    ("t59_testimonials", "open", "/guru/testimoni", PHONE),
    ("t60_notifications", "click", "Notifications|Notifikasi", PHONE), ("t61_close", "close", "", PHONE),
    ("p01_login", "open", "/ortu/login", PHONE), ("p02_code_tab", "click", "Code from teacher|Kode dari guru", PHONE),
    ("p03_fill", "fill", "DEMO01", PHONE), ("p04_enter", "click", "Enter Portal|Masuk Portal", PHONE),
    ("p05_sessions", "click", "Sessions|Sesi", PHONE), ("p06_tasks", "click", "Tasks|Tugas", PHONE),
    ("p07_pay_tab", "click", "Pay|Bayar", PHONE), ("p08_payments", "open", "/ortu/bayar", PHONE),
    ("p11_outside", "click", "PAY OUTSIDE RECORDED INVOICES|BAYAR DI LUAR TAGIHAN", PHONE), ("p12_close", "close", "", PHONE),
    ("p13_messages", "open", "/ortu/pesan", PHONE), ("p14_profile", "open", "/ortu/profil", PHONE),
    ("p15_materials", "open", "/ortu/materi", PHONE), ("p16_portfolio", "open", "/ortu/portofolio", PHONE),
    ("s01_login", "open", "/siswa/login", PHONE), ("s02_fill", "fill", "DEMO01", PHONE),
    ("s03_enter", "click", "Sign in|Masuk", PHONE), ("s04_materials", "open", "/siswa/materi", PHONE),
    ("s05_grades", "open", "/siswa/nilai", PHONE),
    # then the PC pages, once (the window changes size only here)
    ("p17_payments", "open", "/ortu/bayar", PC),
    ("t06_schedule", "open", "/guru/jadwal", PC), ("t26_student2", "open", S2, PC),
    ("t28_finance", "open", "/guru/keuangan", PC), ("t29_invoice_history", "click", "History|Riwayat", PC),
    ("t30_close", "close", "", PC),
    ("t31_outstanding", "click", "Tap for a breakdown by student/subject/month|Ketuk untuk rincian", PC),
    ("t32_close", "close", "", PC), ("t38_profile", "open", "/guru/profil", PC),
    ("t40_team", "open", "/guru/tim", PC), ("t41_team_student", "click", "Student|Siswa", PC),
    ("t42_team_relationships", "click", "Relationships|Hubungan", PC),
    ("t43_team_docs", "click", "Team Documentation|Dokumentasi Tim", PC), ("t44_team_finance", "click", "Finance|Keuangan", PC),
    ("t45_team_payroll", "click", "Payroll|Penggajian", PC), ("t46_team_settings", "click", "Settings|Pengaturan", PC),
    ("t47_invite_tutor", "click", "Invite Tutor|Undang Tutor", PC), ("t48_close", "close", "", PC),
]


def passes():
    """Pass 1: every step in phone size. Pass 2: the steps marked PC (plus the demo sign-in) in PC size.
    The window changes size only once, between the passes (owner, 27 Nov 2026)."""
    phone = [(f"{n}_phone", a, arg, PHONE) for n, a, arg, _ in STEPS]
    pc = [(f"{n}_pc", a, arg, PC) for n, a, arg, v in STEPS if v is PC or n in ("t01_login", "t02_demo")]
    return phone + pc


def main():
    global PAUSE
    done, missed = 0, []
    retry = "--retry" in sys.argv
    steps = [(f"{n}_{'pc' if v is PC else 'phone'}", a, arg, v) for n, a, arg, v in RETRY] if retry else passes()
    if retry:
        PAUSE = 8                                     # gentler the second time
    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp(CDP)
        context = browser.contexts[0]
        page = context.pages[-1] if context.pages else context.new_page()
        page.set_default_navigation_timeout(60000)
        size = None
        for name, action, arg, viewport in steps:
            try:
                if viewport is not size:
                    page.set_viewport_size(viewport)
                    size = viewport
                if action == "open":
                    page.goto(BASE + arg, wait_until="commit", timeout=60000)
                    page.wait_for_load_state("domcontentloaded", timeout=60000)
                elif action == "click":
                    if not click(page, arg):
                        missed.append(name)
                        continue
                elif action == "fill":
                    page.locator("input:visible").first.fill(arg)
                elif action == "close":
                    page.keyboard.press("Escape")
                time.sleep(PAUSE)
                if action != "close":
                    capture(page, name)
                done += 1
                print("ok  ", name, flush=True)
            except Exception as exc:                       # one step failing must not stop the study
                missed.append(name)
                print("miss", name, type(exc).__name__, flush=True)
                time.sleep(PAUSE)
    print(f"done {done}, missed {len(missed)}: {', '.join(missed)}")


if __name__ == "__main__":
    sys.exit(main())
