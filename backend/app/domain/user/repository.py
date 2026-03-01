from __future__ import annotations

from abc import abstractmethod

from app.core.interfaces.repository import Repository
from app.domain.user.entities import User


class UserRepository(Repository[User]):
    """User-specific repository contract."""

    @abstractmethod
    async def get_by_email(self, email: str) -> User | None: ...

    @abstractmethod
    async def email_exists(self, email: str) -> bool: ...
