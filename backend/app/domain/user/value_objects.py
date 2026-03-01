from __future__ import annotations

import re
from dataclasses import dataclass

from app.core.exceptions import ValidationError


@dataclass(frozen=True)
class Email:
    value: str

    def __post_init__(self) -> None:
        if not re.match(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$", self.value):
            raise ValidationError(f"Invalid email format: {self.value}")

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True)
class DisplayName:
    value: str

    def __post_init__(self) -> None:
        if not self.value or len(self.value.strip()) < 2:
            raise ValidationError("Display name must be at least 2 characters")
        if len(self.value) > 100:
            raise ValidationError("Display name must be at most 100 characters")

    def __str__(self) -> str:
        return self.value
