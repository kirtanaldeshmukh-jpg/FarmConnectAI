"""
Configurable SMTP email notification helper.
Never sends emails unless SMTP_ENABLED=true and SMTP_HOST is configured.
Errors are logged safely so SMTP failures never break marketplace or sync APIs.
"""
from email.message import EmailMessage
import logging
import smtplib
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.models.user import User

logger = logging.getLogger(__name__)
settings = get_settings()


def send_email_notification(to_email: str, subject: str, body: str) -> bool:
    if not settings.SMTP_ENABLED or not settings.SMTP_HOST.strip() or not to_email:
        return False

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = settings.SMTP_FROM_EMAIL
    msg["To"] = to_email
    msg.set_content(body)

    try:
        if settings.SMTP_PORT == 465:
            with smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as smtp:
                if settings.SMTP_USER and settings.SMTP_PASSWORD:
                    smtp.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                smtp.send_message(msg)
        else:
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as smtp:
                smtp.ehlo()
                try:
                    smtp.starttls()
                except smtplib.SMTPException:
                    pass
                if settings.SMTP_USER and settings.SMTP_PASSWORD:
                    smtp.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                smtp.send_message(msg)
        return True
    except Exception as exc:
        logger.warning("SMTP email delivery failed for %s: %s", to_email, exc)
        return False


def email_user_by_id(db: Session, user_id: int, subject: str, body: str) -> bool:
    if not settings.SMTP_ENABLED or not settings.SMTP_HOST.strip():
        return False
    email = db.query(User.email).filter(User.id == user_id).scalar()
    if not email:
        return False
    return send_email_notification(email, subject, body)
