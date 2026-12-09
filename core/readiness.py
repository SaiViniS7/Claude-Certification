"""Certification readiness: a transparent study indicator, NOT a prediction of passing.

Formula (shown in the UI):
  1. Use only official (non-supplementary) attempts at the configured difficulties
     (default: advanced and certification).
  2. Each attempt is weighted by recency: w = 0.5 ** (age_days / half_life_days).
  3. Domain score = Σ(w × score) / Σ(w), where score is 0..1 (partial credit counts).
  4. A domain "counts" once it has at least `min_attempts` qualifying attempts.
  5. Readiness = Σ(weight_d × score_d) / Σ(weight_d) over all domains — shown only when every
     domain counts. Until then, per-domain progress toward the minimum is shown instead.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class AttemptRecord:
    question_id: str
    domain: str                     # D1..D5 or SUPP
    difficulty: str
    task_statements: tuple[str, ...]
    score: float                    # 0..1
    ts: datetime

    @property
    def official(self) -> bool:
        return self.domain != "SUPP"


@dataclass(frozen=True)
class DomainReadiness:
    domain: str
    weight: float
    attempts: int
    score: float | None             # 0..1, None with no qualifying attempts
    counted: bool


@dataclass(frozen=True)
class ReadinessResult:
    score: float | None             # 0..1, None until every domain counts
    domains: tuple[DomainReadiness, ...]
    min_attempts: int

    @property
    def domains_counted(self) -> int:
        return sum(d.counted for d in self.domains)

    @property
    def unlock_progress(self) -> float:
        """Share of required qualifying attempts completed across all domains (0..1)."""
        need = self.min_attempts * len(self.domains)
        have = sum(min(d.attempts, self.min_attempts) for d in self.domains)
        return have / need if need else 0.0


def decay_weight(age_days: float, half_life_days: float) -> float:
    if half_life_days <= 0:
        return 1.0
    return 0.5 ** (max(0.0, age_days) / half_life_days)


def decayed_mean(records: list[AttemptRecord], now: datetime, half_life_days: float) -> float | None:
    total_w = total = 0.0
    for r in records:
        w = decay_weight((now - r.ts).total_seconds() / 86400, half_life_days)
        total_w += w
        total += w * r.score
    return total / total_w if total_w else None


def compute_readiness(
    attempts: list[AttemptRecord],
    weights: dict[str, float],
    now: datetime,
    half_life_days: float,
    min_attempts: int,
    difficulties: list[str],
) -> ReadinessResult:
    qualifying = [a for a in attempts if a.official and a.difficulty in difficulties]
    domains = []
    for domain_id, weight in weights.items():
        rows = [a for a in qualifying if a.domain == domain_id]
        domains.append(
            DomainReadiness(
                domain=domain_id,
                weight=float(weight),
                attempts=len(rows),
                score=decayed_mean(rows, now, half_life_days),
                counted=len(rows) >= min_attempts,
            )
        )
    score = None
    total_weight = sum(d.weight for d in domains)
    if domains and all(d.counted for d in domains) and total_weight > 0:
        score = sum(d.weight * (d.score or 0.0) for d in domains) / total_weight
    return ReadinessResult(score=score, domains=tuple(domains), min_attempts=min_attempts)
