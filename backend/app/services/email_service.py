import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.core.config import settings

logger = logging.getLogger(__name__)


def send_verification_email(to_email: str, token: str, full_name: str):
    try:
        verify_url = f"{settings.FRONTEND_ORIGIN}/verify-email?token={token}"
        _send_email(
            to=to_email,
            subject="Verify your MisInfo Analyzer account",
            body=f"Hello {full_name},\n\nPlease verify your email:\n{verify_url}\n\nThis link expires in 24 hours.",
        )
    except Exception as e:
        logger.error(f"Failed to send verification email: {e}")


def send_password_reset_email(to_email: str, token: str):
    try:
        reset_url = f"{settings.FRONTEND_ORIGIN}/reset-password?token={token}"
        _send_email(
            to=to_email,
            subject="Reset your MisInfo Analyzer password",
            body=f"Reset your password:\n{reset_url}\n\nThis link expires in 1 hour and can only be used once.",
        )
    except Exception as e:
        logger.error(f"Failed to send reset email: {e}")


def _send_email(to: str, subject: str, body: str):
    if not settings.SMTP_USERNAME:
        logger.info(f"[DEV MODE] Email to {to}: {subject}\n{body}")
        return
    msg = MIMEMultipart()
    msg["From"] = settings.EMAILS_FROM_EMAIL
    msg["To"] = to
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))
    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
        server.starttls()
        server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
        server.send_message(msg)
