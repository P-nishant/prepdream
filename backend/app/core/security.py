from datetime import datetime, timedelta, timezone
from uuid import UUID

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.exceptions import AuthenticationError


class PasswordHasher:
    """Handles password hashing and verification using bcrypt."""

    def __init__(self) -> None:
        self._context = CryptContext(schemes=["bcrypt"], deprecated="auto")

    def hash(self, password: str) -> str:
        return self._context.hash(password)

    def verify(self, plain_password: str, hashed_password: str) -> bool:
        return self._context.verify(plain_password, hashed_password)


class TokenService:
    """Creates and verifies JWT access/refresh tokens."""

    def __init__(
        self,
        secret_key: str,
        algorithm: str = "HS256",
        access_token_expire_minutes: int = 30,
        refresh_token_expire_days: int = 7,
    ) -> None:
        self._secret_key = secret_key
        self._algorithm = algorithm
        self._access_expire = timedelta(minutes=access_token_expire_minutes)
        self._refresh_expire = timedelta(days=refresh_token_expire_days)

    def create_access_token(self, user_id: UUID) -> str:
        return self._create_token(
            data={"sub": str(user_id), "type": "access"},
            expires_delta=self._access_expire,
        )

    def create_refresh_token(self, user_id: UUID) -> str:
        return self._create_token(
            data={"sub": str(user_id), "type": "refresh"},
            expires_delta=self._refresh_expire,
        )

    def verify_access_token(self, token: str) -> UUID:
        return self._verify_token(token, expected_type="access")

    def verify_refresh_token(self, token: str) -> UUID:
        return self._verify_token(token, expected_type="refresh")

    def _create_token(self, data: dict, expires_delta: timedelta) -> str:
        to_encode = data.copy()
        to_encode["exp"] = datetime.now(timezone.utc) + expires_delta
        return jwt.encode(to_encode, self._secret_key, algorithm=self._algorithm)

    def _verify_token(self, token: str, expected_type: str) -> UUID:
        try:
            payload = jwt.decode(token, self._secret_key, algorithms=[self._algorithm])
            user_id: str | None = payload.get("sub")
            token_type: str | None = payload.get("type")
            if user_id is None or token_type != expected_type:
                raise AuthenticationError("Invalid token payload")
            return UUID(user_id)
        except JWTError as exc:
            raise AuthenticationError("Token verification failed") from exc
