import socket
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_NAME: str
    DB_USER: str
    DB_PASSWORD: str

    SECRET_KEY: str
    ALGORITHM: str = "HS256"

    REDIS_URL: str = "redis://queue-redis:6379/0"

    CONSUMER_GROUP: str = "notification-service"
    CONSUMER_NAME: str = Field(default_factory=socket.gethostname)
    STREAM_BLOCK_MS: int = 5000
    STREAM_BATCH_SIZE: int = 10
    STREAM_CLAIM_IDLE_MS: int = 30_000
    STREAM_MAX_DELIVERIES: int = 5

    MAIL_STREAM: str = "mail:outbox"
    MAIL_DEAD_STREAM: str = "mail:outbox:dead"
    MAIL_MAX_AGE_SEC: int = 60 * 10
    MAIL_MAX_DELIVERIES: int = 20
    MAIL_SENT_TTL_SEC: int = 60 * 60 * 24

    NOTIFICATION_STREAM: str = "notification.requested"
    NOTIFICATION_DEAD_STREAM: str = "notification.requested:dead"

    USER_REGISTERED_STREAM: str = "user.registered"
    USER_REGISTERED_DEAD_STREAM: str = "user.registered:dead"
    USER_BLOCKED_STREAM: str = "user.blocked"
    USER_BLOCKED_DEAD_STREAM: str = "user.blocked:dead"
    USER_UNBLOCKED_STREAM: str = "user.unblocked"
    USER_UNBLOCKED_DEAD_STREAM: str = "user.unblocked:dead"

    BLOCKED_USERS_KEY: str = "auth:blocked_users"

    SMTP_HOST: str = "mailpit"
    SMTP_PORT: int = 1025
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_STARTTLS: bool = False
    SMTP_SSL: bool = False
    SMTP_TIMEOUT_SEC: int = 10
    MAIL_FROM: str = "Uniget <no-reply@uniget.local>"

    DEBUG: bool = False
    SERVICE_NAME: str = "notification-service"
    CORS_ORIGINS: str = (
        "http://192.168.0.213,http://localhost:5173,http://localhost:3000"
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def DATABASE_URL(self) -> str:
        return (
            f"postgresql+asyncpg://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
