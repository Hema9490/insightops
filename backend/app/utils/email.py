import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.config import Config


def send_email(subject, body, recipients):
    """Sends a plain-text email via SMTP. Silently logs if SMTP creds aren't set,
    so local dev / CI doesn't crash when MAIL_USERNAME is empty."""
    if not recipients:
        print(f"[email] No recipients configured, skipping send: {subject}")
        return False

    if not Config.MAIL_USERNAME or not Config.MAIL_PASSWORD:
        print(f"[email] SMTP not configured. Would have sent:\nSubject: {subject}\n{body}")
        return False

    msg = MIMEMultipart()
    msg["From"] = Config.MAIL_FROM
    msg["To"] = ", ".join(recipients)
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))

    try:
        with smtplib.SMTP(Config.MAIL_SERVER, Config.MAIL_PORT) as server:
            server.starttls()
            server.login(Config.MAIL_USERNAME, Config.MAIL_PASSWORD)
            server.sendmail(Config.MAIL_FROM, recipients, msg.as_string())
        return True
    except Exception as exc:
        print(f"[email] Failed to send: {exc}")
        return False
