from typing import Protocol, runtime_checkable


@runtime_checkable
class IEventHandler(Protocol):
    async def handle(self, message_id: str, fields: dict[str, str]) -> None: ...
