from app.abstractions.errors import MailDeliveryError
from app.abstractions.mail import IMailSender
from app.repositories.sent_mail import SentMailRepository

VERIFY_CODE_SUBJECT = "Код подтверждения Uniget"
VERIFY_CODE_BODY = (
    "Ваш код подтверждения: {code}\n\n"
    "Если вы не регистрировались в Uniget, просто проигнорируйте это письмо."
)

BLOCKED_SUBJECT = "Аккаунт Uniget заблокирован"
BLOCKED_BODY = (
    "Ваш аккаунт в Uniget заблокирован.\n\n"
    "Если вы считаете, что это ошибка, обратитесь в поддержку Uniget."
)


class EmailService:
    def __init__(self, sender: IMailSender, sent: SentMailRepository) -> None:
        self._sender = sender
        self._sent = sent

    async def send_verification_code(
        self,
        *,
        message_id: str,
        email: str,
        code: str,
    ) -> None:
        await self._send_once(
            message_id,
            to=email,
            subject=VERIFY_CODE_SUBJECT,
            body=VERIFY_CODE_BODY.format(code=code),
        )

    async def send_blocked_notice(self, *, event_id: str, email: str) -> None:
        await self._send_once(
            event_id,
            to=email,
            subject=BLOCKED_SUBJECT,
            body=BLOCKED_BODY,
        )

    async def _send_once(self, key: str, *, to: str, subject: str, body: str) -> None:
        if await self._sent.is_sent(key):
            return
        if not await self._sent.try_lock(key):
            raise MailDeliveryError("Mail is being sent by another worker")

        try:
            await self._sender.send(to=to, subject=subject, body=body)
        except Exception:
            await self._sent.unlock(key)
            raise
        await self._sent.mark_sent(key)
