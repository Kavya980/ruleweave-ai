from email.message import EmailMessage
import logging
import smtplib
from typing import Tuple

from app.core.config import get_settings

logger = logging.getLogger(__name__)


def send_email_notification(to_email: str, subject: str, body: str) -> Tuple[str, str]:
    """Sends an SMTP email if configured. Never fabricates delivery when unconfigured."""
    settings = get_settings()
    if not settings.email_configured:
        return "skipped", "SMTP email provider is not configured in environment variables."

    msg = EmailMessage()
    msg["From"] = settings.EMAIL_FROM
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)

    try:
        with smtplib.SMTP(settings.EMAIL_HOST, settings.EMAIL_PORT, timeout=15) as server:
            server.starttls()
            server.login(settings.EMAIL_USERNAME, settings.EMAIL_PASSWORD)
            server.send_message(msg)
        return "sent", ""
    except Exception as exc:
        logger.error("SMTP delivery failed for %s: %s", to_email, exc)
        return "failed", str(exc)
