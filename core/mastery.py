"""Mastery per official task statement (the unit the exam is written against).

Accuracy = recency-decayed mean score of all attempts tagged with the task statement (any difficulty).
Levels:
  Not started – no attempts
  Learning    – attempted, but below the "practising" bar
  Practising  – ≥ min_attempts_practising attempts and accuracy ≥ practising_pct
  Mastered    – ≥ min_attempts_mastered attempts, accuracy ≥ mastered_pct, and at least one fully
                correct certification-level answer
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from core.readiness import AttemptRecord, decayed_mean

LEVELS = ("Not started", "Learning", "Practising", "Mastered")


@dataclass(frozen=True)
class MasteryInfo:
    task_statement: str
    level: str
    attempts: int
    accuracy: float | None          # 0..1

    @property
    def level_index(self) -> int:
        return LEVELS.index(self.level)


def mastery_for(
    ts_id: str, attempts: list[AttemptRecord], now: datetime, half_life_days: float, cfg: dict
) -> MasteryInfo:
    rows = [a for a in attempts if ts_id in a.task_statements]
    if not rows:
        return MasteryInfo(ts_id, "Not started", 0, None)
    accuracy = decayed_mean(rows, now, half_life_days) or 0.0
    pct = accuracy * 100
    cert_correct = any(a.difficulty == "certification" and a.score >= 1.0 for a in rows)
    if len(rows) >= cfg["min_attempts_mastered"] and pct >= cfg["mastered_pct"] and cert_correct:
        level = "Mastered"
    elif len(rows) >= cfg["min_attempts_practising"] and pct >= cfg["practising_pct"]:
        level = "Practising"
    else:
        level = "Learning"
    return MasteryInfo(ts_id, level, len(rows), accuracy)


def mastery_map(
    ts_ids: list[str], attempts: list[AttemptRecord], now: datetime, half_life_days: float, cfg: dict
) -> dict[str, MasteryInfo]:
    return {ts: mastery_for(ts, attempts, now, half_life_days, cfg) for ts in ts_ids}
