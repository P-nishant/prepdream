from __future__ import annotations

from abc import ABC, abstractmethod
from types import TracebackType
from typing import Type


class UnitOfWork(ABC):
    """Abstract unit-of-work that manages transactional boundaries.

    Concrete implementations (e.g. SqlAlchemyUnitOfWork) expose repository
    properties so that all repositories within a single use-case share
    the same database session / transaction.
    """

    @abstractmethod
    async def __aenter__(self) -> UnitOfWork: ...

    @abstractmethod
    async def __aexit__(
        self,
        exc_type: Type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None: ...

    @abstractmethod
    async def commit(self) -> None: ...

    @abstractmethod
    async def rollback(self) -> None: ...
