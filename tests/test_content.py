"""Content bank: schema rules, whole-bank validation of the real content, scoring and learning-path rules."""

import copy
from datetime import date

import pytest
from pydantic import ValidationError

from core import learning, progress, scoring
from core.content import load_bank
from core.schemas import Question
from core.syllabus import load_syllabus
from core.validation import validate

GOOD_Q = {
    "id": "Q-T-01",
    "domain": "D4",
    "task_statements": ["4.1"],
    "topic": "t",
    "type": "mcq",
    "difficulty": "beginner",
    "source_type": "official-objective",
    "reference": "guide",
    "last_reviewed": date(2026, 12, 9),
    "stem": "Which option is the right one here?",
    "options": [{"key": k, "text": f"Option {k}"} for k in "ABCD"],
    "correct": ["B"],
    "explanation": "B is right because it is the one that matches the rule exactly.",
    "option_explanations": {k: f"Option {k} explanation that is long enough to be meaningful here." for k in "ABCD"},
    "hint": "Think about the rule.",
}


def make(**changes):
    raw = copy.deepcopy(GOOD_Q)
    raw.update(changes)
    return raw


# ---------------------------------------------------------------- the real bank


def test_real_content_passes_strict_validation():
    bank = load_bank()
    result = validate(bank, load_syllabus(), strict=True)
    assert result.ok, "\n".join(result.errors)
    assert not bank.issues


def test_every_task_statement_has_one_lesson_with_three_levels():
    bank = load_bank()
    syllabus = load_syllabus()
    for ts in syllabus.task_statements:
        lesson = bank.lesson_for_task_statement(ts.id)
        assert lesson is not None, ts.id
        levels = {q.difficulty for q in bank.check_questions(lesson)}
        assert {"beginner", "intermediate", "certification"} <= levels, lesson.id
        if ts.needs_lab:
            assert lesson.lab is not None and lesson.code is not None, lesson.id


def test_supplementary_content_is_separate():
    bank = load_bank()
    for lesson in bank.supplementary_lessons():
        assert not lesson.task_statements
        assert all(q.domain == "SUPP" for q in bank.check_questions(lesson))
    assert all(not q.task_statements for q in bank.questions.values() if q.domain == "SUPP")


def test_no_model_ids_in_content(tmp_path):
    from core import paths

    for file in paths.CONTENT_DIR.rglob("*.yaml"):
        text = file.read_text(encoding="utf-8")
        assert 'model="claude-' not in text and "model='claude-" not in text, file


# ---------------------------------------------------------------- schema rules


def test_good_question_validates():
    assert Question.model_validate(make()).id == "Q-T-01"


@pytest.mark.parametrize(
    "changes",
    [
        {"correct": ["B", "C"]},                                   # single-answer type with two answers
        {"option_explanations": {"A": "x" * 50, "B": "y" * 50}},   # not every option explained
        {"option_explanations": {k: "Same explanation for every option, which is not allowed." for k in "ABCD"}},
        {"option_explanations": {k: f"short {k}" for k in "ABCD"}},
        {"domain": "SUPP", "source_type": "supplementary"},        # SUPP with task statements
        {"task_statements": ["2.1"]},                               # primary TS outside the domain
        {"task_statements": ["4.9x"]},
        {"type": "multi_select", "correct": ["A", "B"], "select_count": 3},
        {"type": "multi_select", "correct": ["A"], "select_count": 1},
        {"options": [{"key": "A", "text": "a"}, {"key": "B", "text": "b"}]},
        {"extra_field": 1},
    ],
)
def test_bad_questions_rejected(changes):
    with pytest.raises(ValidationError):
        Question.model_validate(make(**changes))


def test_supp_question_without_task_statements_is_fine():
    q = Question.model_validate(make(domain="SUPP", source_type="supplementary", task_statements=[]))
    assert q.domain == "SUPP"


def test_validator_flags_missing_levels_and_lab():
    bank = load_bank()
    bank = copy.copy(bank)
    lesson = bank.lessons["L-4.3"]
    bank.lessons = dict(bank.lessons)
    bank.lessons["L-4.3"] = lesson.model_copy(update={"lab": None, "knowledge_check": lesson.knowledge_check[:1]})
    errors = "\n".join(validate(bank, load_syllabus()).errors)
    assert "needs a hands-on lab" in errors
    assert "needs questions at levels" in errors


# ---------------------------------------------------------------- scoring


def test_scoring():
    assert scoring.score_single("B", ["B"]) == 1.0
    assert scoring.score_single("A", ["B"]) == 0.0
    assert scoring.score_single(None, ["B"]) == 0.0
    assert scoring.score_multi(["A", "C"], ["A", "C"]) == 1.0
    assert scoring.score_multi(["A"], ["A", "C"]) == 0.5
    assert scoring.score_multi(["A", "B"], ["A", "C"]) == 0.0      # one right, one wrong
    assert scoring.score_multi(["B", "D"], ["A", "C"]) == 0.0      # never negative
    q = Question.model_validate(make())
    assert scoring.score_answer(q, ["B"]) == 1.0


# ---------------------------------------------------------------- learning path


def test_gating_opens_lessons_in_order():
    order = ["L1", "L2", "L3"]
    assert learning.unlocked_lessons(order, set(), True) == {"L1"}
    assert learning.unlocked_lessons(order, {"L1"}, True) == {"L1", "L2"}
    assert learning.unlocked_lessons(order, {"L1", "L2", "L3"}, True) == set(order)
    assert learning.unlocked_lessons(order, set(), False) == set(order)
    assert learning.next_lesson(order, {"L1"}) == "L2"
    assert learning.next_lesson(order, set(order)) is None
    assert learning.check_passed([1, 1, 0], 70) is False
    assert learning.check_passed([1, 1, 0.5], 70) is True


def test_lesson_completion_awards_xp_once(conn, settings):
    assert progress.complete_lesson(conn, "L-4.1", 1.0, settings) is True
    xp_after_first = progress.total_xp(conn)
    assert xp_after_first == settings["xp"]["lesson_complete"] + settings["xp"]["knowledge_check_pass"]
    assert progress.complete_lesson(conn, "L-4.1", 0.8, settings) is False
    assert progress.total_xp(conn) == xp_after_first
    assert progress.lesson_states(conn)["L-4.1"]["check_score"] == 1.0


def test_attempts_feed_incorrect_notebook(conn):
    progress.record_attempt(conn, "Q-4.1-01", ["A"], 0.0, "knowledge_check", "s1")
    progress.record_attempt(conn, "Q-4.1-01", ["A"], 0.0, "knowledge_check", "s1")
    row = conn.execute("SELECT times_wrong, resolved FROM incorrect_notes WHERE question_id = 'Q-4.1-01'").fetchone()
    assert row["times_wrong"] == 2 and row["resolved"] == 0
    progress.record_attempt(conn, "Q-4.1-01", ["B"], 1.0, "knowledge_check", "s1")
    assert conn.execute("SELECT resolved FROM incorrect_notes").fetchone()[0] == 1
    assert progress.has_attempted(conn, "Q-4.1-01")
