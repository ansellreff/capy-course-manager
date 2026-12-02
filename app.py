"""Entry point. Vercel's Flask preset finds `app` here; start.bat runs it locally on 127.0.0.1 only."""
import os

from capy import create_app

app = create_app()

if __name__ == "__main__":
    # 0.17: the OneDrive Excel file is kept up to date by a timer while the app runs on this PC. With the reloader
    # (debug) the app runs in a second process: the timer starts there only, so it never runs twice.
    if os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        from capy.onedrive_sync import start_timer
        start_timer(app)
    app.run(host="127.0.0.1", port=5055, debug=True)
