"""Answer scoring. Pure functions.

Practice scoring (partial credit, labelled in the UI):
  single answer   1 if the one correct key is chosen, else 0
  multi_select    max(0, (correct picked − wrong picked) / number correct)
The mock exam (milestone 8) scores multiple-response all-or-nothing instead.
"""

from __future__ import annotations

from collections.abc import Iterable

from core.schemas import SINGLE_ANSWER_TYPES, Question


def score_single(selected: str | None, correct: Iterable[str]) -> float:
    return 1.0 if selected is not None and selected in set(correct) else 0.0


def score_multi(selected: Iterable[str], correct: Iterable[str]) -> float:
    picked, right = set(selected), set(correct)
    if not right:
        return 0.0
    hits = len(picked & right)
    misses = len(picked - right)
    return max(0.0, (hits - misses) / len(right))


def score_answer(question: Question, answer: list[str]) -> float:
    if question.type in SINGLE_ANSWER_TYPES:
        return score_single(answer[0] if answer else None, question.correct)
    if question.type == "multi_select":
        return score_multi(answer, question.correct)
    raise ValueError(f"scoring for type '{question.type}' arrives with the quiz engine")
