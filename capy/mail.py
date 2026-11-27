"""E-mail to the admin tutor when a payment proof arrives. Free: through the owner's own Gmail with a Gmail "app
password" (about 500 e-mails a day). The settings live only in .env on this PC (or the host's secret settings
online), never in git:  MAIL_USER (the Gmail address), MAIL_APP_PASSWORD.  The e-mail goes to Settings → "E-mail for
payment proofs", else to the admin tutor's own e-mail.
Without these settings nothing is sent and the app still works (proofs show on the admin tutor's Home)."""
import os
import smtplib
from email.message import EmailMessage

from flask import current_app

SMTP_HOST, SMTP_PORT = "smtp.gmail.com", 465


def configured() -> bool:
    return bool(os.environ.get("MAIL_USER") and os.environ.get("MAIL_APP_PASSWORD"))


def send(to: str, subject: str, body: str) -> bool:
    """True when sent. Never raises: a failed e-mail must not stop the student's upload."""
    if current_app.config.get("MAIL_SENDER"):                  # tests: a fake sender
        return current_app.config["MAIL_SENDER"](to, subject, body)
    if not configured() or not to:
        return False
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = os.environ["MAIL_USER"], to, subject
    msg.set_content(body)
    password = "".join(os.environ["MAIL_APP_PASSWORD"].split())     # Google shows it as 4 groups with spaces
    try:
        with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=10) as s:
            s.login(os.environ["MAIL_USER"].strip(), password)
            s.send_message(msg)
        return True
    except Exception as exc:                                    # logged without any personal data
        current_app.logger.warning("payment e-mail not sent: %s", type(exc).__name__)
        return False
