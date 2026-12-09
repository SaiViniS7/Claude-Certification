"""Learning-path rules: teach before test, and which lessons are open. Pure functions."""

from __future__ import annotations


def unlocked_lessons(official_order: list[str], completed: set[str], gating: bool) -> set[str]:
    """With gating, a lesson opens once the previous official lesson's knowledge check is passed.

    The first lesson is always open, and completed lessons stay open. Without gating, everything is open.
    """
    if not gating:
        return set(official_order)
    unlocked: set[str] = set()
    previous_done = True
    for lesson_id in official_order:
        if previous_done or lesson_id in completed:
            unlocked.add(lesson_id)
        previous_done = lesson_id in completed
    return unlocked


def check_passed(scores: list[float], pass_pct: float) -> bool:
    if not scores:
        return False
    return sum(scores) / len(scores) * 100 >= pass_pct


def next_lesson(official_order: list[str], completed: set[str]) -> str | None:
    """The first official lesson not yet completed."""
    for lesson_id in official_order:
        if lesson_id not in completed:
            return lesson_id
    return None
