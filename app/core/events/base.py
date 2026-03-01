from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import UUID, uuid4


@dataclass(frozen=True)
class DomainEvent:
    """Base class for all domain events.

    Frozen so events are immutable once created.  Every event carries
    a unique id and a UTC timestamp for auditing and idempotency.
    """

    event_id: UUID = field(default_factory=uuid4, compare=False)
    occurred_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc),
        compare=False,
    )


class AggregateRoot:
    """Mixin for domain aggregates that can emit domain events.

    Events are collected internally and flushed after the unit-of-work
    commits, ensuring they are only published when the write succeeds.
    """

    def __init__(self) -> None:
        self._pending_events: list[DomainEvent] = []

    def _record_event(self, event: DomainEvent) -> None:
        self._pending_events.append(event)

    def collect_events(self) -> list[DomainEvent]:
        events = self._pending_events.copy()
        self._pending_events.clear()
        return events
