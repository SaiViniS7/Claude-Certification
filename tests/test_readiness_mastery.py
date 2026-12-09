from datetime import datetime, timedelta

import pytest

from core.mastery import mastery_for
from core.readiness import AttemptRecord, compute_readiness, decay_weight

NOW = datetime(2026, 12, 9, 12, 0)
WEIGHTS = {"D1": 27, "D2": 18, "D3": 20, "D4": 20, "D5": 15}
DIFFS = ["advanced", "certification"]
MASTERY_CFG = {"min_attempts_practising": 3, "min_attempts_mastered": 5, "practising_pct": 60, "mastered_pct": 85}


def attempt(domain="D1", difficulty="certification", score=1.0, days_ago=0, ts=("1.1",)):
    return AttemptRecord("Q", domain, difficulty, ts, score, NOW - timedelta(days=days_ago))


def test_decay_weight_half_life():
    assert decay_weight(0, 14) == 1.0
    assert decay_weight(14, 14) == pytest.approx(0.5)
    assert decay_weight(28, 14) == pytest.approx(0.25)


def test_readiness_hidden_until_every_domain_has_min_attempts():
    attempts = [attempt("D1") for _ in range(10)]
    result = compute_readiness(attempts, WEIGHTS, NOW, 14, 10, DIFFS)
    assert result.score is None
    assert result.domains_counted == 1
    assert result.unlock_progress == pytest.approx(10 / 50)


def test_readiness_is_weighted_average_of_domain_scores():
    attempts = []
    for domain in WEIGHTS:
        score = 1.0 if domain == "D1" else 0.5
        attempts += [attempt(domain, score=score) for _ in range(10)]
    result = compute_readiness(attempts, WEIGHTS, NOW, 14, 10, DIFFS)
    expected = (27 * 1.0 + 73 * 0.5) / 100
    assert result.score == pytest.approx(expected)


def test_readiness_ignores_supplementary_and_easy_questions():
    attempts = [attempt("SUPP") for _ in range(20)] + [attempt("D1", difficulty="beginner") for _ in range(20)]
    result = compute_readiness(attempts, WEIGHTS, NOW, 14, 10, DIFFS)
    assert all(d.attempts == 0 for d in result.domains)


def test_recent_answers_weigh_more():
    old_wrong = [attempt("D1", score=0.0, days_ago=56) for _ in range(5)]
    new_right = [attempt("D1", score=1.0, days_ago=0) for _ in range(5)]
    result = compute_readiness(old_wrong + new_right, {"D1": 100}, NOW, 14, 10, DIFFS)
    assert result.score is not None and result.score > 0.9


def test_mastery_levels():
    assert mastery_for("1.1", [], NOW, 14, MASTERY_CFG).level == "Not started"
    assert mastery_for("1.1", [attempt(score=0.0)], NOW, 14, MASTERY_CFG).level == "Learning"
    practising = [attempt(difficulty="intermediate", score=1.0) for _ in range(3)]
    assert mastery_for("1.1", practising, NOW, 14, MASTERY_CFG).level == "Practising"
    # 5 correct but none at certification level → not yet mastered
    no_cert = [attempt(difficulty="intermediate") for _ in range(5)]
    assert mastery_for("1.1", no_cert, NOW, 14, MASTERY_CFG).level == "Practising"
    mastered = no_cert + [attempt(difficulty="certification")]
    info = mastery_for("1.1", mastered, NOW, 14, MASTERY_CFG)
    assert info.level == "Mastered" and info.attempts == 6


def test_mastery_counts_only_tagged_task_statement():
    attempts = [attempt(ts=("2.1",)) for _ in range(6)]
    assert mastery_for("1.1", attempts, NOW, 14, MASTERY_CFG).attempts == 0
