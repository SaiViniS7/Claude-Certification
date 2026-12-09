"""Typed access to content/syllabus.yaml, the official objective map."""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import yaml

from core import paths


@dataclass(frozen=True)
class Domain:
    id: str
    name: str
    weight: int


@dataclass(frozen=True)
class TaskStatement:
    id: str
    domain: str
    title: str
    needs_lab: bool
    key_points: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class Scenario:
    id: str
    name: str
    summary: str
    primary_domains: tuple[str, ...]


@dataclass(frozen=True)
class Syllabus:
    source: dict
    exam_format: dict
    domains: tuple[Domain, ...]
    task_statements: tuple[TaskStatement, ...]
    scenarios: tuple[Scenario, ...]
    out_of_scope: tuple[str, ...]
    exercises: tuple[dict, ...]
    prep_courses: tuple[dict, ...]

    def domain(self, domain_id: str) -> Domain:
        return next(d for d in self.domains if d.id == domain_id)

    def task_statement(self, ts_id: str) -> TaskStatement:
        return next(t for t in self.task_statements if t.id == ts_id)

    def statements_for(self, domain_id: str) -> list[TaskStatement]:
        return [t for t in self.task_statements if t.domain == domain_id]

    @property
    def official_weights(self) -> dict[str, int]:
        return {d.id: d.weight for d in self.domains}


def parse_syllabus(raw: dict) -> Syllabus:
    return Syllabus(
        source=raw.get("source", {}),
        exam_format=raw.get("exam_format", {}),
        domains=tuple(Domain(d["id"], d["name"], int(d["weight"])) for d in raw["domains"]),
        task_statements=tuple(
            TaskStatement(
                id=str(t["id"]),
                domain=t["domain"],
                title=t["title"],
                needs_lab=bool(t.get("needs_lab", False)),
                key_points=tuple(t.get("key_points", [])),
            )
            for t in raw["task_statements"]
        ),
        scenarios=tuple(
            Scenario(s["id"], s["name"], s["summary"], tuple(s.get("primary_domains", [])))
            for s in raw["scenarios"]
        ),
        out_of_scope=tuple(raw.get("out_of_scope", [])),
        exercises=tuple(raw.get("exercises", [])),
        prep_courses=tuple(raw.get("prep_courses", [])),
    )


@lru_cache(maxsize=4)
def load_syllabus(path: Path | None = None) -> Syllabus:
    with (path or paths.SYLLABUS_FILE).open(encoding="utf-8") as fh:
        return parse_syllabus(yaml.safe_load(fh))
