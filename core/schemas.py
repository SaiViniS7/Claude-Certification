"""Content schemas (pydantic). One definition shared by the app and scripts/validate_content.py.

Rules that need the whole content bank (references between files, coverage) live in core/validation.py.
Rules about a single item live here as field/model validators.
"""

from __future__ import annotations

import re
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

DomainId = Literal["D1", "D2", "D3", "D4", "D5", "SUPP"]
Difficulty = Literal["beginner", "intermediate", "advanced", "certification"]
Industry = Literal["banking", "insurance", "enterprise_it"]
SourceType = Literal["official-objective", "docs-based", "supplementary", "ai-generated"]
ScenarioId = Literal["S1", "S2", "S3", "S4", "S5", "S6"]

QUESTION_TYPES = (
    "mcq", "multi_select", "true_false", "scenario", "code", "architecture", "debugging", "match", "fill_blank",
)
SINGLE_ANSWER_TYPES = {"mcq", "true_false", "scenario", "code", "architecture", "debugging"}
# Types the lesson knowledge check can render (milestone 3). The quiz engine adds match / fill_blank.
KNOWLEDGE_CHECK_TYPES = SINGLE_ANSWER_TYPES | {"multi_select"}

DIFFICULTY_ORDER = {"beginner": 0, "intermediate": 1, "advanced": 2, "certification": 3}
MIN_EXPLANATION_CHARS = 40
TS_PATTERN = re.compile(r"^[1-5]\.[1-7]$")


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Traceable(Strict):
    """Fields every content item carries."""

    id: str
    domain: DomainId
    task_statements: tuple[str, ...] = ()
    source_type: SourceType
    reference: str = Field(min_length=3)
    last_reviewed: date

    @field_validator("task_statements")
    @classmethod
    def _ts_format(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        for ts in value:
            if not TS_PATTERN.match(ts):
                raise ValueError(f"task statement '{ts}' must look like '2.1'")
        return value

    @model_validator(mode="after")
    def _official_vs_supp(self):
        if self.domain == "SUPP":
            if self.task_statements:
                raise ValueError("SUPP (not on the exam) items must not carry task_statements")
            if self.source_type == "official-objective":
                raise ValueError("SUPP items cannot use source_type 'official-objective'")
        else:
            if not self.task_statements:
                raise ValueError("official items need at least one task statement")
            wrong = [ts for ts in self.task_statements if f"D{ts[0]}" != self.domain]
            if wrong and self.task_statements[0] in wrong:
                raise ValueError(f"the first (primary) task statement must belong to {self.domain}")
        return self


# ---------------------------------------------------------------------------- questions


class Option(Strict):
    key: str = Field(pattern=r"^[A-H]$")
    text: str = Field(min_length=1)


class MatchPair(Strict):
    left: str
    right: str


class Question(Traceable):
    type: Literal[
        "mcq", "multi_select", "true_false", "scenario", "code", "architecture", "debugging", "match", "fill_blank"
    ]
    difficulty: Difficulty
    topic: str
    scenario: ScenarioId | None = None
    industry: Industry | None = None
    stem: str = Field(min_length=15)
    code: str | None = None
    code_language: str = "python"
    options: tuple[Option, ...] = ()
    correct: tuple[str, ...] = ()
    select_count: int | None = None
    pairs: tuple[MatchPair, ...] = ()
    answers: tuple[str, ...] = ()           # fill_blank: accepted answers (case-insensitive)
    explanation: str = Field(min_length=MIN_EXPLANATION_CHARS)
    option_explanations: dict[str, str] = {}
    current_docs_note: str | None = None
    hint: str = Field(min_length=10)
    tags: tuple[str, ...] = ()

    @model_validator(mode="after")
    def _type_rules(self):
        keys = [o.key for o in self.options]
        if self.type in SINGLE_ANSWER_TYPES or self.type == "multi_select":
            if len(keys) != len(set(keys)):
                raise ValueError("option keys must be unique")
            expected = 2 if self.type == "true_false" else 4
            if self.type == "true_false" and len(keys) != 2:
                raise ValueError("true_false needs exactly 2 options")
            if self.type != "true_false" and len(keys) < expected:
                raise ValueError(f"{self.type} needs at least {expected} options")
            if not set(self.correct) <= set(keys):
                raise ValueError("every correct key must be an option key")
            if self.type in SINGLE_ANSWER_TYPES and len(self.correct) != 1:
                raise ValueError(f"{self.type} needs exactly one correct answer")
            if self.type == "multi_select":
                if len(self.correct) < 2:
                    raise ValueError("multi_select needs at least two correct answers")
                if self.select_count != len(self.correct):
                    raise ValueError("multi_select select_count must equal the number of correct answers")
                if len(self.correct) >= len(keys):
                    raise ValueError("multi_select needs at least one wrong option")
            # Every option, right or wrong, must explain itself.
            missing = set(keys) - set(self.option_explanations)
            extra = set(self.option_explanations) - set(keys)
            if missing or extra:
                raise ValueError(f"option_explanations must cover exactly the options (missing {sorted(missing)}, extra {sorted(extra)})")
            texts = [t.strip().lower() for t in self.option_explanations.values()]
            if len(set(texts)) != len(texts):
                raise ValueError("each option explanation must be different")
            short = [k for k, t in self.option_explanations.items() if len(t.strip()) < MIN_EXPLANATION_CHARS]
            if short:
                raise ValueError(f"option explanations too short (<{MIN_EXPLANATION_CHARS} chars) for {short}")
        elif self.type == "match":
            if len(self.pairs) < 3:
                raise ValueError("match needs at least 3 pairs")
        elif self.type == "fill_blank":
            if "____" not in self.stem or not self.answers:
                raise ValueError("fill_blank needs '____' in the stem and at least one accepted answer")
        if self.domain == "SUPP" and self.scenario:
            raise ValueError("SUPP questions cannot use an exam scenario")
        return self


# ---------------------------------------------------------------------------- lessons


class Term(Strict):
    term: str
    definition: str


class BusinessScenario(Strict):
    industry: Industry
    title: str
    text: str = Field(min_length=120)


class Diagram(Strict):
    kind: Literal["graphviz"]          # rendered offline by st.graphviz_chart
    source: str
    caption: str


class CodeBlock(Strict):
    language: str
    source: str
    caption: str
    runnable: bool = False             # True only when run-checked against the pinned SDK


class Mistake(Strict):
    mistake: str
    fix: str


class InterviewQuestion(Strict):
    q: str
    a: str = Field(min_length=60)


class Lab(Strict):
    title: str
    exercise: Literal["EX1", "EX2", "EX3", "EX4"] | None = None   # official prep exercise it builds toward
    goal: str
    steps: tuple[str, ...] = Field(min_length=3)
    starter_code: CodeBlock | None = None
    self_check: tuple[str, ...] = Field(min_length=2)
    expected_result: str


class Contrast(Strict):
    tempting: str                      # the wrong idea learners fall for
    correct: str
    why: str


class Reteach(Strict):
    """Second explanation used by 'Teach me again': a new angle, not a repeat."""

    analogy: str = Field(min_length=60)
    industry_example: BusinessScenario
    contrast: Contrast


class Lesson(Traceable):
    order: int = Field(ge=0)            # position in the learning path (SUPP lessons sort first)
    title: str
    level: Literal["beginner", "intermediate", "advanced"]
    est_minutes: int = Field(ge=5, le=90)
    prerequisites: tuple[str, ...] = ()
    objectives: tuple[str, ...] = Field(min_length=2)
    simple_explanation: str = Field(min_length=200)
    why_it_matters: str = Field(min_length=80)
    how_claude_uses_it: str = Field(min_length=80)
    key_concepts: tuple[Term, ...] = Field(min_length=2)
    business_scenario: BusinessScenario
    diagram: Diagram
    implementation: str = Field(min_length=80)
    code: CodeBlock | None = None
    common_mistakes: tuple[Mistake, ...] = Field(min_length=2)
    exam_tips: tuple[str, ...] = Field(min_length=1)
    current_docs_note: str | None = None
    interview_questions: tuple[InterviewQuestion, ...] = Field(min_length=2)
    lab: Lab | None = None
    reteach: Reteach
    knowledge_check: tuple[str, ...] = Field(min_length=2)

    @property
    def is_supplementary(self) -> bool:
        return self.domain == "SUPP"

    @property
    def primary_task_statement(self) -> str | None:
        return self.task_statements[0] if self.task_statements else None
