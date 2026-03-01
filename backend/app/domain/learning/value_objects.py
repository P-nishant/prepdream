from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from app.core.exceptions import ValidationError


@dataclass(frozen=True)
class UnlockCondition:
    """Describes what must be satisfied before a module can be unlocked."""

    depends_on_module_id: UUID
    required_completion_percent: float = 80.0

    def __post_init__(self) -> None:
        if not (0 <= self.required_completion_percent <= 100):
            raise ValidationError(
                "required_completion_percent must be between 0 and 100"
            )

    def is_satisfied(self, actual_completion: float) -> bool:
        return actual_completion >= self.required_completion_percent

    def to_dict(self) -> dict:
        return {
            "depends_on": str(self.depends_on_module_id),
            "threshold": self.required_completion_percent,
        }

    @classmethod
    def from_dict(cls, data: dict) -> UnlockCondition:
        return cls(
            depends_on_module_id=UUID(data["depends_on"]),
            required_completion_percent=data.get("threshold", 80.0),
        )


@dataclass(frozen=True)
class MasteryScore:
    """Composite score capturing how well a student has mastered a topic."""

    accuracy: float
    consistency: float
    speed_factor: float

    @property
    def value(self) -> float:
        return (self.accuracy * 0.6) + (self.consistency * 0.3) + (self.speed_factor * 0.1)

    def __post_init__(self) -> None:
        for name, val in [
            ("accuracy", self.accuracy),
            ("consistency", self.consistency),
            ("speed_factor", self.speed_factor),
        ]:
            if not (0.0 <= val <= 1.0):
                raise ValidationError(f"{name} must be between 0.0 and 1.0")
