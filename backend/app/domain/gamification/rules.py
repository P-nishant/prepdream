"""Gamification rules engine.

Centralised place for all XP reward values, leveling formula, and
achievement condition checks.  Changing rewards or adding new rules
never touches service or infrastructure code.
"""

from __future__ import annotations

from app.core.types import XPSource


# ── XP Reward Table ──────────────────────────────────────────────

XP_REWARDS: dict[XPSource, int] = {
    XPSource.CHUNK_COMPLETION: 5,
    XPSource.QUIZ: 10,
    XPSource.STREAK: 15,
    XPSource.FEYNMAN: 20,
    XPSource.MODULE_COMPLETION: 100,
    XPSource.EVENT: 30,
    XPSource.CHALLENGE: 200,
    XPSource.BONUS: 0,
}

QUIZ_PERFECT_BONUS = 25


def get_xp_reward(source: XPSource) -> int:
    return XP_REWARDS.get(source, 0)


# ── Leveling ─────────────────────────────────────────────────────

def xp_required_for_level(level: int) -> int:
    """Exponential curve: each level requires progressively more XP."""
    return int(100 * (level ** 1.5))


def calculate_level(total_xp: int) -> int:
    level = 1
    while total_xp >= xp_required_for_level(level + 1):
        level += 1
    return level


# ── Achievement Conditions ───────────────────────────────────────

ACHIEVEMENT_CONDITIONS: dict[str, dict] = {
    "first_steps": {
        "description": "Complete your first module",
        "condition_type": "module_count",
        "threshold": 1,
    },
    "quiz_machine": {
        "description": "Complete 50 quizzes",
        "condition_type": "quiz_count",
        "threshold": 50,
    },
    "week_warrior": {
        "description": "Maintain a 7-day streak",
        "condition_type": "streak",
        "threshold": 7,
    },
    "centurion": {
        "description": "Maintain a 100-day streak",
        "condition_type": "streak",
        "threshold": 100,
    },
    "knowledge_seeker": {
        "description": "Complete 10 modules",
        "condition_type": "module_count",
        "threshold": 10,
    },
}


def check_streak_achievement(current_streak: int) -> list[str]:
    """Return achievement keys unlocked at this streak count."""
    unlocked = []
    for key, cond in ACHIEVEMENT_CONDITIONS.items():
        if cond["condition_type"] == "streak" and current_streak >= cond["threshold"]:
            unlocked.append(key)
    return unlocked
