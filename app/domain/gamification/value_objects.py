from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class XPAmount:
    """Ensures XP values are within sensible bounds."""

    value: int

    def __post_init__(self) -> None:
        if self.value < 0:
            object.__setattr__(self, "value", 0)

    def __int__(self) -> int:
        return self.value
