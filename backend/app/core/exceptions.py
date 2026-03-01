class DomainException(Exception):
    """Base exception for all domain-level errors."""

    def __init__(self, message: str, code: str = "DOMAIN_ERROR"):
        self.message = message
        self.code = code
        super().__init__(message)


class EntityNotFoundError(DomainException):
    def __init__(self, entity_type: str, entity_id: str):
        super().__init__(
            message=f"{entity_type} with id '{entity_id}' not found",
            code="NOT_FOUND",
        )


class DuplicateEntityError(DomainException):
    def __init__(self, entity_type: str, field: str, value: str):
        super().__init__(
            message=f"{entity_type} with {field} '{value}' already exists",
            code="DUPLICATE",
        )


class AuthenticationError(DomainException):
    def __init__(self, message: str = "Authentication failed"):
        super().__init__(message=message, code="AUTH_ERROR")


class AuthorizationError(DomainException):
    def __init__(self, message: str = "Not authorized"):
        super().__init__(message=message, code="FORBIDDEN")


class ValidationError(DomainException):
    def __init__(self, message: str):
        super().__init__(message=message, code="VALIDATION_ERROR")


class ModuleLockedError(DomainException):
    def __init__(self, module_id: str):
        super().__init__(
            message=f"Module '{module_id}' is locked. Complete prerequisites first.",
            code="MODULE_LOCKED",
        )


class RateLimitExceededError(DomainException):
    def __init__(self, resource: str):
        super().__init__(
            message=f"Rate limit exceeded for {resource}",
            code="RATE_LIMIT",
        )


class SessionThrottledError(DomainException):
    def __init__(self, minutes: int):
        super().__init__(
            message=f"You've been studying for {minutes} minutes. Take a break!",
            code="SESSION_THROTTLED",
        )
