from __future__ import annotations

import logging
from collections import defaultdict
from typing import Any, Callable, Coroutine, Type

from app.core.events.base import DomainEvent

logger = logging.getLogger(__name__)

EventHandler = Callable[[Any], Coroutine[Any, Any, None]]


class EventBus:
    """In-process asynchronous event bus.

    Phase 1 uses a simple in-memory dispatcher.  In Phase 2 this can be
    swapped for Kafka / RabbitMQ by implementing the same publish interface.
    """

    def __init__(self) -> None:
        self._handlers: dict[Type[DomainEvent], list[EventHandler]] = defaultdict(list)

    def subscribe(
        self, event_type: Type[DomainEvent], handler: EventHandler
    ) -> None:
        self._handlers[event_type].append(handler)
        logger.info(
            "EventBus: %s subscribed to %s",
            getattr(handler, "__qualname__", str(handler)),
            event_type.__name__,
        )

    async def publish(self, event: DomainEvent) -> None:
        handlers = self._handlers.get(type(event), [])
        for handler in handlers:
            try:
                await handler(event)
            except Exception:
                logger.exception(
                    "EventBus: handler %s failed for %s (event_id=%s)",
                    getattr(handler, "__qualname__", str(handler)),
                    type(event).__name__,
                    event.event_id,
                )

    async def publish_all(self, events: list[DomainEvent]) -> None:
        for event in events:
            await self.publish(event)
