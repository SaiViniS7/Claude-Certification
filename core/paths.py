"""Filesystem locations. The data directory can be redirected with CLAUDE_ACADEMY_DATA_DIR (tests use this)."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_FILE = ROOT / "config" / "settings.yaml"
CONTENT_DIR = ROOT / "content"
SYLLABUS_FILE = CONTENT_DIR / "syllabus.yaml"
MIGRATIONS_DIR = ROOT / "core" / "migrations"
UI_DIR = ROOT / "ui"


def data_dir() -> Path:
    configured = os.environ.get("CLAUDE_ACADEMY_DATA_DIR", "").strip()
    path = Path(configured) if configured else ROOT / "data"
    path.mkdir(parents=True, exist_ok=True)
    return path


def db_path() -> Path:
    return data_dir() / "academy.db"


def user_settings_path() -> Path:
    return data_dir() / "user_settings.yaml"
