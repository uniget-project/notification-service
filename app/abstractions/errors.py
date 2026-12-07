class NotificationError(Exception):
    pass


class NotificationNotFoundError(NotificationError):
    pass


class InvalidCursorError(NotificationError):
    pass


class MailDeliveryError(NotificationError):
    pass


class InvalidRecipientError(MailDeliveryError):
    pass


class PermanentEventError(NotificationError):
    pass
