r"""Study helper: drives the separate Edge study window one step at a time.

Edge is started by start_study_browser.ps1 with its own profile inside .tools\ and a
debugging port on 127.0.0.1 only. Each run of this script connects, does ONE action,
waits like a person would, saves a screenshot + the page text into materials\reference\,
and disconnects (the window stays open).

Usage (from the project folder):
  .venv\Scripts\python.exe scripts\study\browse.py open  <url>         <name>
  .venv\Scripts\python.exe scripts\study\browse.py click <visible text> <name>
  .venv\Scripts\python.exe scripts\study\browse.py fill  <css selector> <value>
  .venv\Scripts\python.exe scripts\study\browse.py shot  <name>
"""
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "materials" / "reference"
CDP = "http://127.0.0.1:9222"
PAUSE = 4  # seconds after every action: a person's pace, never fast clicking


def capture(page, name):
    OUT.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(OUT / f"{name}.png"), full_page=True)
    text = page.inner_text("body")
    # Links and buttons, so the next step clicks something a person would see.
    items = page.eval_on_selector_all(
        "a[href], button, [role=button], input[type=submit]",
        "els => els.map(e => (e.innerText || e.value || e.getAttribute('aria-label') || '').trim()"
        " + ' -> ' + (e.getAttribute('href') || e.tagName.toLowerCase()))",
    )
    report = f"TITLE: {page.title()}\nURL: {page.url}\n\n--- TEXT ---\n{text}\n\n--- LINKS / BUTTONS ---\n"
    report += "\n".join(i for i in items if i.strip(" ->"))
    (OUT / f"{name}.txt").write_text(report, encoding="utf-8")
    # The full text is in the file; the printout skips lines repeated on every page.
    seen = set()
    short = []
    for line in report.splitlines():
        if line.strip() in BOILERPLATE or (line in seen and "->" in line):
            continue
        seen.add(line)
        short.append(line)
    print("\n".join(short)[:4500])


BOILERPLATE = {
    "Pilih Bahasa", "Pilih bahasa yang Anda gunakan", "🇮🇩", "🇲🇾", "🇬🇧", "Indonesia", "Bahasa Melayu",
    "English", "Bahasa dapat diubah kapan saja di menu Profil.", "Gunakan bahasa ini",
    "Anda sedang menggunakan akun Demo. Data yang Anda tambahkan tidak akan tersimpan permanen. "
    "Masuk dengan akun Google untuk menyimpan data Anda.", "Masuk dengan Google", "Beranda", "Jadwal", "Siswa",
    "Tim Tutor", "Alat", "Install Damping", "Akses lebih cepat dari home screen.", "Install", "Versi baru tersedia",
    "Muat ulang untuk mendapatkan fitur & perbaikan terbaru.", "Perbarui Sekarang", "Indonesia -> button",
    "Bahasa Melayu -> button", "English -> button", "Gunakan bahasa ini -> button", "Masuk dengan Google -> button",
    "Beranda -> /guru", "Jadwal -> /guru/jadwal", "Siswa -> /guru/siswa", "Tim Tutor -> /guru/tim",
    "Alat -> /guru/tools", "Install -> button", "Tutup -> button", "Notifikasi -> button", "Close toast -> button",
    "Perbarui Sekarang -> button",
}


def main():
    action, args = sys.argv[1], sys.argv[2:]
    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp(CDP)
        context = browser.contexts[0]
        page = context.pages[-1] if context.pages else context.new_page()
        page.bring_to_front()
        if action == "open":
            page.goto(args[0], wait_until="domcontentloaded")
            time.sleep(PAUSE)
            capture(page, args[1])
        elif action == "click":
            button = page.get_by_role("button", name=args[0], exact=True)
            if button.count():
                button.first.click()
            else:
                page.get_by_text(args[0], exact=False).first.click()
            time.sleep(PAUSE)
            # A click may open a new tab: follow the newest one.
            page = context.pages[-1]
            capture(page, args[1])
        elif action == "fill":
            page.fill(args[0], args[1])
            time.sleep(1)
            print("filled", args[0])
        elif action == "shot":
            capture(page, args[0])
        else:
            sys.exit(f"unknown action: {action}")
        # Disconnect only; the study window stays open.


if __name__ == "__main__":
    main()
