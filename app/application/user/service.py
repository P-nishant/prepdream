from __future__ import annotations

import logging
from uuid import UUID

from app.core.events.bus import EventBus
from app.core.exceptions import (
    AuthenticationError, DuplicateEntityError, EntityNotFoundError, RateLimitExceededError,
)
from app.core.interfaces.cache import CacheService
from app.core.security import PasswordHasher, TokenService
from app.application.dto.user import (
    LoginRequest, RegisterRequest, TokenResponse, UpdateProfileRequest, UserResponse,
)
from app.application.interfaces.unit_of_work import AbstractUnitOfWork
from app.domain.user.entities import User
from app.domain.user.events import UserLoggedIn

logger = logging.getLogger(__name__)

MAX_LOGIN_ATTEMPTS = 5
LOGIN_LOCKOUT_SECONDS = 900  # 15 minutes


class UserService:
    def __init__(
        self,
        uow: AbstractUnitOfWork,
        event_bus: EventBus,
        password_hasher: PasswordHasher,
        token_service: TokenService,
        cache: CacheService,
    ) -> None:
        self._uow = uow
        self._event_bus = event_bus
        self._hasher = password_hasher
        self._tokens = token_service
        self._cache = cache

    async def register(self, req: RegisterRequest) -> TokenResponse:
        async with self._uow:
            if await self._uow.users.email_exists(req.email):
                raise DuplicateEntityError("User", "email", req.email)

            hashed = self._hasher.hash(req.password)
            user = User.create(
                email=req.email,
                password_hash=hashed,
                display_name=req.display_name,
            )
            await self._uow.users.add(user)
            await self._uow.commit()

        await self._event_bus.publish_all(user.collect_events())
        logger.info("User registered: %s", user.id)

        return TokenResponse(
            access_token=self._tokens.create_access_token(user.id),
            refresh_token=self._tokens.create_refresh_token(user.id),
        )

    async def login(self, req: LoginRequest) -> TokenResponse:
        rate_key = f"login_attempts:{req.email}"
        attempts_raw = await self._cache.get(rate_key)
        if attempts_raw and int(attempts_raw) >= MAX_LOGIN_ATTEMPTS:
            raise RateLimitExceededError("login (too many failed attempts, try again later)")

        async with self._uow:
            user = await self._uow.users.get_by_email(req.email)
            if user is None or not self._hasher.verify(req.password, user.password_hash):
                current = int(attempts_raw) if attempts_raw else 0
                await self._cache.set(rate_key, str(current + 1), ttl_seconds=LOGIN_LOCKOUT_SECONDS)
                raise AuthenticationError("Invalid email or password")

            await self._cache.delete(rate_key)

            user.record_activity()
            await self._uow.users.update(user)
            await self._uow.commit()

        await self._event_bus.publish(UserLoggedIn(user_id=user.id))
        await self._event_bus.publish_all(user.collect_events())

        return TokenResponse(
            access_token=self._tokens.create_access_token(user.id),
            refresh_token=self._tokens.create_refresh_token(user.id),
        )

    async def refresh_token(self, refresh_token: str) -> TokenResponse:
        user_id = self._tokens.verify_refresh_token(refresh_token)
        return TokenResponse(
            access_token=self._tokens.create_access_token(user_id),
            refresh_token=self._tokens.create_refresh_token(user_id),
        )

    async def get_profile(self, user_id: UUID) -> UserResponse:
        async with self._uow:
            user = await self._uow.users.get_by_id(user_id)
            if user is None:
                raise EntityNotFoundError("User", str(user_id))
            return self._to_response(user)

    async def update_profile(self, user_id: UUID, req: UpdateProfileRequest) -> UserResponse:
        async with self._uow:
            user = await self._uow.users.get_by_id(user_id)
            if user is None:
                raise EntityNotFoundError("User", str(user_id))
            user.update_profile(display_name=req.display_name, avatar_url=req.avatar_url)
            await self._uow.users.update(user)
            await self._uow.commit()

        await self._event_bus.publish_all(user.collect_events())
        return self._to_response(user)

    @staticmethod
    def _to_response(user: User) -> UserResponse:
        return UserResponse(
            id=user.id, email=str(user.email), display_name=str(user.display_name),
            avatar_url=user.avatar_url, total_xp=user.total_xp, level=user.level,
            current_streak=user.current_streak, longest_streak=user.longest_streak,
            last_active_date=user.last_active_date, created_at=user.created_at,
        )
