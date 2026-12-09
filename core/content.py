"""Content bank: loads and schema-checks lessons and questions from content/.

Layout:
  content/lessons/<D1..D5|SUPP>/<lesson-id>.yaml   one lesson per file
  content/questions/<D1..D5|SUPP>.yaml             a list under `questions:`

Items that fail their schema are left out of the bank and reported in `bank.issues`.
Cross-file rules (references, coverage) are checked by core/validation.py.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import yaml
from pydantic import ValidationError

from core import paths
from core.schemas import Lesson, Question


@dataclass(frozen=True)
class LoadIssue:
    file: str
    item_id: str
    message: str


@dataclass
class ContentBank:
    lessons: dict[str, Lesson] = field(default_factory=dict)
    questions: dict[str, Question] = field(default_factory=dict)
    issues: list[LoadIssue] = field(default_factory=list)
    lesson_files: dict[str, str] = field(default_factory=dict)
    question_files: dict[str, str] = field(default_factory=dict)

    def lessons_in_order(self) -> list[Lesson]:
        """SUPP foundations first, then official lessons in learning-path order."""
        return sorted(self.lessons.values(), key=lambda l: (not l.is_supplementary, l.order, l.id))

    def official_lessons(self) -> list[Lesson]:
        return [l for l in self.lessons_in_order() if not l.is_supplementary]

    def supplementary_lessons(self) -> list[Lesson]:
        return [l for l in self.lessons_in_order() if l.is_supplementary]

    def check_questions(self, lesson: Lesson) -> list[Question]:
        return [self.questions[q] for q in lesson.knowledge_check if q in self.questions]

    def lesson_for_task_statement(self, ts: str) -> Lesson | None:
        for lesson in self.official_lessons():
            if lesson.primary_task_statement == ts:
                return lesson
        return None

    def question_meta(self) -> dict[str, dict]:
        return {
            q.id: {
                "domain": q.domain,
                "difficulty": q.difficulty,
                "task_statements": q.task_statements,
                "topic": q.topic,
            }
            for q in self.questions.values()
        }


def _rel(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


def _first_error(exc: ValidationError) -> str:
    parts = []
    for err in exc.errors()[:3]:
        loc = ".".join(str(p) for p in err["loc"]) or "item"
        parts.append(f"{loc}: {err['msg']}")
    more = len(exc.errors()) - 3
    return "; ".join(parts) + (f" (+{more} more)" if more > 0 else "")


def _read_yaml(path: Path, root: Path, bank: ContentBank):
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        bank.issues.append(LoadIssue(_rel(path, root), "-", f"YAML error: {exc}"))
        return None


def _signature(content_dir: Path) -> tuple:
    files = sorted(content_dir.glob("lessons/**/*.yaml")) + sorted(content_dir.glob("questions/*.yaml"))
    return tuple((str(f), f.stat().st_mtime_ns) for f in files)


def load_bank(content_dir: Path | None = None) -> ContentBank:
    """Load the bank. Cached until any content file changes."""
    content_dir = content_dir or paths.CONTENT_DIR
    return _load(content_dir, _signature(content_dir))


@lru_cache(maxsize=4)
def _load(content_dir: Path, _sig: tuple) -> ContentBank:
    bank = ContentBank()
    root = content_dir.parent

    for file in sorted(content_dir.glob("questions/*.yaml")):
        data = _read_yaml(file, root, bank) or {}
        for raw in data.get("questions", []) or []:
            qid = str(raw.get("id", "?")) if isinstance(raw, dict) else "?"
            if qid in bank.questions:
                bank.issues.append(LoadIssue(_rel(file, root), qid, "duplicate question id"))
                continue
            try:
                bank.questions[qid] = Question.model_validate(raw)
                bank.question_files[qid] = _rel(file, root)
            except ValidationError as exc:
                bank.issues.append(LoadIssue(_rel(file, root), qid, _first_error(exc)))

    for file in sorted(content_dir.glob("lessons/**/*.yaml")):
        raw = _read_yaml(file, root, bank)
        if raw is None:
            continue
        lid = str(raw.get("id", "?")) if isinstance(raw, dict) else "?"
        if lid in bank.lessons:
            bank.issues.append(LoadIssue(_rel(file, root), lid, "duplicate lesson id"))
            continue
        try:
            bank.lessons[lid] = Lesson.model_validate(raw)
            bank.lesson_files[lid] = _rel(file, root)
        except ValidationError as exc:
            bank.issues.append(LoadIssue(_rel(file, root), lid, _first_error(exc)))
    return bank


def question_meta(content_dir: Path | None = None) -> dict[str, dict]:
    """id → {domain, difficulty, task_statements, topic} for every valid question."""
    return load_bank(content_dir).question_meta()
