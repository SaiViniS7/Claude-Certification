"""Whole-bank content checks and the coverage / traceability reports.

Errors must be fixed before committing content. Warnings are reported but don't fail the run,
except that `strict=True` turns missing task-statement coverage into errors (final-milestone mode).
"""

from __future__ import annotations

import difflib
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from core.content import ContentBank
from core.schemas import DIFFICULTY_ORDER, KNOWLEDGE_CHECK_TYPES
from core.syllabus import Syllabus

REQUIRED_CHECK_LEVELS = ("beginner", "intermediate", "certification")
NEAR_DUPLICATE_RATIO = 0.9
INDUSTRY_MIN_SHARE = 0.25


@dataclass
class ValidationResult:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def validate(bank: ContentBank, syllabus: Syllabus, strict: bool = False) -> ValidationResult:
    res = ValidationResult()
    ts_ids = {t.id for t in syllabus.task_statements}
    ts_by_id = {t.id: t for t in syllabus.task_statements}

    for issue in bank.issues:
        res.errors.append(f"{issue.file} [{issue.item_id}] {issue.message}")

    # ---- questions
    for q in bank.questions.values():
        unknown = set(q.task_statements) - ts_ids
        if unknown:
            res.errors.append(f"question {q.id}: unknown task statements {sorted(unknown)}")

    stems = [(q.id, " ".join(q.stem.lower().split())) for q in bank.questions.values()]
    for i, (id_a, a) in enumerate(stems):
        for id_b, b in stems[i + 1:]:
            if difflib.SequenceMatcher(None, a, b).ratio() > NEAR_DUPLICATE_RATIO:
                res.errors.append(f"questions {id_a} and {id_b} have near-duplicate stems")

    # ---- lessons
    primary_owner: dict[str, str] = {}
    used_in_check: dict[str, str] = {}
    orders = Counter(l.order for l in bank.official_lessons())
    for lesson in bank.lessons_in_order():
        lid = lesson.id
        unknown = set(lesson.task_statements) - ts_ids
        if unknown:
            res.errors.append(f"lesson {lid}: unknown task statements {sorted(unknown)}")
        for pre in lesson.prerequisites:
            if pre not in bank.lessons:
                res.errors.append(f"lesson {lid}: prerequisite {pre} does not exist")
        if not lesson.is_supplementary and orders[lesson.order] > 1:
            res.errors.append(f"lesson {lid}: order {lesson.order} is used by another official lesson")

        primary = lesson.primary_task_statement
        if primary:
            if primary in primary_owner:
                res.errors.append(f"task statement {primary} has two primary lessons: {primary_owner[primary]} and {lid}")
            primary_owner[primary] = lid
            ts = ts_by_id.get(primary)
            if ts and ts.needs_lab and lesson.lab is None:
                res.errors.append(f"lesson {lid}: task statement {primary} needs a hands-on lab")
            if ts and ts.needs_lab and lesson.code is None:
                res.errors.append(f"lesson {lid}: task statement {primary} needs a code example")

        levels = set()
        for qid in lesson.knowledge_check:
            q = bank.questions.get(qid)
            if q is None:
                res.errors.append(f"lesson {lid}: knowledge-check question {qid} not found (or failed its schema)")
                continue
            if qid in used_in_check:
                res.warnings.append(f"question {qid} is in the knowledge checks of {used_in_check[qid]} and {lid}")
            used_in_check[qid] = lid
            if q.type not in KNOWLEDGE_CHECK_TYPES:
                res.errors.append(f"lesson {lid}: question {qid} type '{q.type}' can't be used in a knowledge check yet")
            if lesson.is_supplementary and q.domain != "SUPP":
                res.errors.append(f"lesson {lid}: supplementary lessons may only check SUPP questions ({qid})")
            if not lesson.is_supplementary:
                if q.domain == "SUPP":
                    res.errors.append(f"lesson {lid}: official lessons can't check SUPP question {qid}")
                elif primary and primary not in q.task_statements:
                    res.errors.append(f"lesson {lid}: question {qid} doesn't cover the lesson's task statement {primary}")
            levels.add(q.difficulty)
        if not lesson.is_supplementary:
            missing = [lvl for lvl in REQUIRED_CHECK_LEVELS if lvl not in levels]
            if missing:
                res.errors.append(f"lesson {lid}: knowledge check needs questions at levels {missing}")

    # ---- coverage
    uncovered = [t.id for t in syllabus.task_statements if t.id not in primary_owner]
    if uncovered:
        msg = f"{len(uncovered)} task statements have no lesson yet: {', '.join(uncovered)}"
        (res.errors if strict else res.warnings).append(msg)

    official = bank.official_lessons()
    if official:
        counts = Counter(l.business_scenario.industry for l in official)
        for industry in ("banking", "insurance", "enterprise_it"):
            share = counts.get(industry, 0) / len(official)
            if share < INDUSTRY_MIN_SHARE:
                res.warnings.append(f"industry '{industry}' appears in only {share:.0%} of lesson scenarios (target ≥25%)")
    return res


# ---------------------------------------------------------------------------- reports


def coverage_markdown(bank: ContentBank, syllabus: Syllabus) -> str:
    questions = list(bank.questions.values())
    lines = [
        "# Content coverage report",
        "",
        "_Generated by `python scripts/validate_content.py --write-docs`. Do not edit by hand._",
        "",
        f"- Lessons: **{len(bank.official_lessons())}** official of {len(syllabus.task_statements)} task statements, "
        f"**{len(bank.supplementary_lessons())}** supplementary",
        f"- Questions: **{sum(q.domain != 'SUPP' for q in questions)}** official, "
        f"**{sum(q.domain == 'SUPP' for q in questions)}** supplementary",
        "",
        "## Questions by domain and difficulty",
        "",
        "| Domain | Beginner | Intermediate | Advanced | Certification | Total |",
        "|---|---|---|---|---|---|",
    ]
    for dom in [d.id for d in syllabus.domains] + ["SUPP"]:
        c = Counter(q.difficulty for q in questions if q.domain == dom)
        lines.append(
            f"| {dom} | {c['beginner']} | {c['intermediate']} | {c['advanced']} | {c['certification']} | {sum(c.values())} |"
        )
    lines += ["", "## Questions by type", "", "| Type | Count |", "|---|---|"]
    for qtype, n in sorted(Counter(q.type for q in questions).items()):
        lines.append(f"| {qtype} | {n} |")
    lines += ["", "## Questions by scenario", "", "| Scenario | Count |", "|---|---|"]
    for s in syllabus.scenarios:
        lines.append(f"| {s.id} {s.name} | {sum(q.scenario == s.id for q in questions)} |")
    lines += ["", "## Lesson scenarios by industry", "", "| Industry | Lessons |", "|---|---|"]
    for industry, n in sorted(Counter(l.business_scenario.industry for l in bank.official_lessons()).items()):
        lines.append(f"| {industry} | {n} |")
    return "\n".join(lines) + "\n"


def traceability_markdown(bank: ContentBank, syllabus: Syllabus) -> str:
    by_ts: dict[str, list] = defaultdict(list)
    for q in bank.questions.values():
        for ts in q.task_statements:
            by_ts[ts].append(q)
    lines = [
        "# Traceability: official objectives → lessons → questions",
        "",
        "_Generated by `python scripts/validate_content.py --write-docs`. Do not edit by hand._",
        "",
        "| Task statement | Primary lesson | Lab | Questions (B/I/A/C) | Scenarios | Question ids |",
        "|---|---|---|---|---|---|",
    ]
    for ts in syllabus.task_statements:
        lesson = bank.lesson_for_task_statement(ts.id)
        qs = sorted(by_ts.get(ts.id, []), key=lambda q: (DIFFICULTY_ORDER[q.difficulty], q.id))
        c = Counter(q.difficulty for q in qs)
        scen = sorted({q.scenario for q in qs if q.scenario})
        lines.append(
            f"| {ts.id} {ts.title} | {lesson.id if lesson else '—'} | "
            f"{'✅' if lesson and lesson.lab else ('—' if not ts.needs_lab else '❌')} | "
            f"{c['beginner']}/{c['intermediate']}/{c['advanced']}/{c['certification']} | "
            f"{', '.join(scen) or '—'} | {', '.join(q.id for q in qs) or '—'} |"
        )
    lines += ["", "Mock-exam appearances are tracked per learner in the app (My Progress → Traceability, milestone 5)."]
    return "\n".join(lines) + "\n"
