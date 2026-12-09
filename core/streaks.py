"""Daily goal and streak rules.

A day "keeps" the streak when the daily goal was met or a streak freeze covered it. Today counts as soon as
the goal is met; until then the streak shown is the run ending yesterday (so it isn't lost mid-day).
A freeze covers exactly one missed day, and only while a streak is alive.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta


@dataclass(frozen=True)
class DayRecord:
    goal_met: bool = False
    freeze_used: bool = False

    @property
    def kept(self) -> bool:
        return self.goal_met or self.freeze_used


def goal_met(seconds: int, questions: int, goal_type: str, goal_value: int) -> bool:
    if goal_type == "questions":
        return questions >= goal_value
    return seconds >= goal_value * 60


def _kept(days: dict[date, DayRecord], day: date) -> bool:
    record = days.get(day)
    return bool(record and record.kept)


def current_streak(days: dict[date, DayRecord], today: date) -> int:
    cursor = today if _kept(days, today) else today - timedelta(days=1)
    count = 0
    while _kept(days, cursor):
        count += 1
        cursor -= timedelta(days=1)
    return count


def longest_streak(days: dict[date, DayRecord]) -> int:
    best = run = 0
    previous: date | None = None
    for day in sorted(d for d, r in days.items() if r.kept):
        run = run + 1 if previous and day - previous == timedelta(days=1) else 1
        best = max(best, run)
        previous = day
    return best


def freeze_to_apply(days: dict[date, DayRecord], today: date, freezes_available: int) -> date | None:
    """Return the missed day a freeze should cover, or None.

    Applies only when yesterday was missed, the day before was kept (a streak was alive), and a freeze is held.
    """
    if freezes_available <= 0:
        return None
    yesterday = today - timedelta(days=1)
    if _kept(days, yesterday):
        return None
    if _kept(days, yesterday - timedelta(days=1)):
        return yesterday
    return None


def earns_freeze(total_goal_days: int, every: int, held: int, maximum: int) -> bool:
    """Called after a day newly meets its goal: earn a freeze on every Nth goal day, up to the cap."""
    return every > 0 and total_goal_days > 0 and total_goal_days % every == 0 and held < maximum
