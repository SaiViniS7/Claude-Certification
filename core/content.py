"""Content bank access. Milestone 2 exposes question metadata only; milestone 3 adds typed schemas.

Question files live in content/questions/*.yaml as a list under `questions:`.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import yaml

from core import paths


def _question_files(content_dir: Path) -> list[Path]:
    folder = content_dir / "questions"
    return sorted(folder.glob("*.yaml")) if folder.exists() else []


@lru_cache(maxsize=4)
def question_meta(content_dir: Path | None = None) -> dict[str, dict]:
    """id → {domain, difficulty, task_statements, topic} for every question in the bank."""
    meta: dict[str, dict] = {}
    for file in _question_files(content_dir or paths.CONTENT_DIR):
        data = yaml.safe_load(file.read_text(encoding="utf-8")) or {}
        for q in data.get("questions", []):
            meta[q["id"]] = {
                "domain": q["domain"],
                "difficulty": q["difficulty"],
                "task_statements": tuple(str(t) for t in q.get("task_statements", [])),
                "topic": q.get("topic", ""),
            }
    return meta
