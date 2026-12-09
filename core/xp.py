"""XP and level rules. All amounts come from settings (config/settings.yaml → xp, levels)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LevelInfo:
    index: int              # 1-based level number
    name: str
    xp: int                 # learner's total XP
    floor: int              # XP where this level starts
    next_floor: int | None  # XP where the next level starts (None at max level)
    next_name: str | None

    @property
    def progress(self) -> float:
        """Fraction of the way from this level to the next (1.0 at max level)."""
        if self.next_floor is None:
            return 1.0
        span = self.next_floor - self.floor
        return max(0.0, min(1.0, (self.xp - self.floor) / span)) if span > 0 else 1.0

    @property
    def xp_to_next(self) -> int:
        return 0 if self.next_floor is None else max(0, self.next_floor - self.xp)


def level_for(xp: int, levels: list[dict]) -> LevelInfo:
    ordered = sorted(levels, key=lambda lvl: lvl["xp"])
    index = 0
    for i, lvl in enumerate(ordered):
        if xp >= lvl["xp"]:
            index = i
    nxt = ordered[index + 1] if index + 1 < len(ordered) else None
    return LevelInfo(
        index=index + 1,
        name=ordered[index]["name"],
        xp=xp,
        floor=ordered[index]["xp"],
        next_floor=nxt["xp"] if nxt else None,
        next_name=nxt["name"] if nxt else None,
    )


def question_xp(difficulty: str, score: float, hint_used: bool, xp_cfg: dict) -> int:
    """XP for one answer: base(difficulty) × score, minus the hint penalty. Never negative."""
    base = xp_cfg["question_base"].get(difficulty, 0)
    amount = base * max(0.0, min(1.0, score))
    if hint_used:
        amount *= 1 - xp_cfg.get("hint_penalty_pct", 0) / 100
    return max(0, round(amount))


def streak_bonus(streak_days: int, xp_cfg: dict) -> int:
    return min(streak_days * xp_cfg.get("streak_bonus_per_day", 0), xp_cfg.get("streak_bonus_cap", 0))
