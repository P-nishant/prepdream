from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Generic, TypeVar
from uuid import UUID

T = TypeVar("T")


class Repository(ABC, Generic[T]):
    """Abstract base repository.

    Every bounded context defines its own repository interface that extends
    this base with domain-specific query methods.  Infrastructure layer
    provides the concrete implementation (e.g. SQLAlchemy, in-memory).
    """

    @abstractmethod
    async def get_by_id(self, entity_id: UUID) -> T | None: ...

    @abstractmethod
    async def add(self, entity: T) -> T: ...

    @abstractmethod
    async def update(self, entity: T) -> T: ...

    @abstractmethod
    async def delete(self, entity_id: UUID) -> None: ...

    @abstractmethod
    async def list_all(self, limit: int = 100, offset: int = 0) -> list[T]: ...
