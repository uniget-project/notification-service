import asyncio
import smtplib
import ssl
from email.message import EmailMessage

from app.abstractions.errors import InvalidRecipientError, MailDeliveryError
from app.core.config import settings


class SmtpMailSender:
    def __init__(
        self,
        host: str = settings.SMTP_HOST,
        port: int = settings.SMTP_PORT,
        username: str = settings.SMTP_USERNAME,
        password: str = settings.SMTP_PASSWORD,
        starttls: bool = settings.SMTP_STARTTLS,
        use_ssl: bool = settings.SMTP_SSL,
        timeout: int = settings.SMTP_TIMEOUT_SEC,
        sender: str = settings.MAIL_FROM,
    ) -> None:
        if username and not (starttls or use_ssl):
            raise ValueError("SMTP credentials require SMTP_STARTTLS or SMTP_SSL")
        self._host = host
        self._port = port
        self._username = username
        self._password = password
        self._starttls = starttls
        self._use_ssl = use_ssl
        self._timeout = timeout
        self._sender = sender
        self._tls_context = ssl.create_default_context()

    async def send(self, *, to: str, subject: str, body: str) -> None:
        message = EmailMessage()
        message["From"] = self._sender
        message["To"] = to
        message["Subject"] = subject
        message.set_content(body)
        try:
            await asyncio.to_thread(self._send_sync, message)
        except smtplib.SMTPRecipientsRefused as exc:
            codes = [code for code, _ in exc.recipients.values()]
            if codes and all(code >= 500 for code in codes):
                raise InvalidRecipientError("Recipient refused") from exc
            raise MailDeliveryError("Recipient temporarily refused") from exc
        except (smtplib.SMTPException, OSError) as exc:
            raise MailDeliveryError(f"SMTP error: {exc.__class__.__name__}") from exc

    def _send_sync(self, message: EmailMessage) -> None:
        if self._use_ssl:
            client = smtplib.SMTP_SSL(
                self._host, self._port, timeout=self._timeout, context=self._tls_context
            )
        else:
            client = smtplib.SMTP(self._host, self._port, timeout=self._timeout)
        with client:
            if self._starttls and not self._use_ssl:
                client.starttls(context=self._tls_context)
            if self._username:
                client.login(self._username, self._password)
            client.send_message(message)
