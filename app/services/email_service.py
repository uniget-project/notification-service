from app.abstractions.errors import MailDeliveryError
from app.abstractions.mail import IMailSender
from app.repositories.sent_mail import SentMailRepository

VERIFY_CODE_SUBJECT = "Код подтверждения Uniget"
VERIFY_CODE_BODY = (
    "Ваш код подтверждения: {code}\n\n"
    "Если вы не регистрировались в Uniget, просто проигнорируйте это письмо."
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
        if await self._sent.is_sent(message_id):
            return
        if not await self._sent.try_lock(message_id):
            raise MailDeliveryError("Mail is being sent by another worker")

        try:
            await self._sender.send(
                to=email,
                subject=VERIFY_CODE_SUBJECT,
                body=VERIFY_CODE_BODY.format(code=code),
            )
        except Exception:
            await self._sent.unlock(message_id)
            raise
        await self._sent.mark_sent(message_id)
