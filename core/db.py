"""SQLite persistence with numbered, additive SQL migrations.

Migrations live in core/migrations/NNN_name.sql and are applied in numeric order. Each applied file is
recorded in `schema_version`, so running init_db() on every launch is safe and never wipes progress.
"""

from __future__ import annotations

import csv
import io
import json
import re
import sqlite3
import zipfile
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Iterator

from core import paths

_MIGRATION_RE = re.compile(r"^(\d{3})_[\w-]+\.sql$")

# Tables holding the learner's progress (everything except schema bookkeeping). Used by export and reset.
USER_TABLES = (
    "user_profile",
    "lesson_progress",
    "question_attempts",
    "incorrect_notes",
    "srs_state",
    "xp_events",
    "achievements",
    "daily_activity",
    "bookmarks",
    "game_results",
    "mock_answers",
    "mock_attempts",
    "daily_boss",
    "course_progress",
    "reteach_events",
    "tutor_sessions",
    "ai_questions",
)


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def connect(db_file: Path | None = None) -> sqlite3.Connection:
    conn = sqlite3.connect(db_file or paths.db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def get_conn(db_file: Path | None = None) -> Iterator[sqlite3.Connection]:
    """Open a connection, commit on success, roll back on error, always close."""
    conn = connect(db_file)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def available_migrations(migrations_dir: Path | None = None) -> list[tuple[int, Path]]:
    folder = migrations_dir or paths.MIGRATIONS_DIR
    found = []
    for file in folder.glob("*.sql"):
        match = _MIGRATION_RE.match(file.name)
        if match:
            found.append((int(match.group(1)), file))
    return sorted(found)


def applied_versions(conn: sqlite3.Connection) -> set[int]:
    conn.execute(
        "CREATE TABLE IF NOT EXISTS schema_version ("
        " version INTEGER PRIMARY KEY, name TEXT NOT NULL, applied_at TEXT NOT NULL)"
    )
    return {row[0] for row in conn.execute("SELECT version FROM schema_version")}


def migrate(conn: sqlite3.Connection, migrations_dir: Path | None = None) -> list[str]:
    """Apply pending migrations; return the names applied this call."""
    done = applied_versions(conn)
    applied = []
    for version, file in available_migrations(migrations_dir):
        if version in done:
            continue
        conn.executescript(file.read_text(encoding="utf-8"))
        conn.execute(
            "INSERT INTO schema_version (version, name, applied_at) VALUES (?, ?, ?)",
            (version, file.name, now_iso()),
        )
        conn.commit()
        applied.append(file.name)
    return applied


def ensure_profile(conn: sqlite3.Connection) -> None:
    conn.execute(
        "INSERT OR IGNORE INTO user_profile (id, display_name, created_at) VALUES (1, 'Learner', ?)",
        (now_iso(),),
    )


def init_db(db_file: Path | None = None) -> list[str]:
    """Create or upgrade the database. Idempotent; called on every app launch."""
    with get_conn(db_file) as conn:
        applied = migrate(conn)
        ensure_profile(conn)
    return applied


def _table_rows(conn: sqlite3.Connection, table: str) -> list[dict]:
    return [dict(row) for row in conn.execute(f"SELECT * FROM {table}")]  # noqa: S608 – fixed table names


def export_json(db_file: Path | None = None) -> str:
    with get_conn(db_file) as conn:
        payload = {
            "exported_at": now_iso(),
            "schema_versions": sorted(applied_versions(conn)),
            "tables": {table: _table_rows(conn, table) for table in USER_TABLES},
        }
    return json.dumps(payload, indent=2, ensure_ascii=False)


def export_csv_zip(db_file: Path | None = None) -> bytes:
    buffer = io.BytesIO()
    with get_conn(db_file) as conn, zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for table in USER_TABLES:
            rows = _table_rows(conn, table)
            columns = [d[1] for d in conn.execute(f"PRAGMA table_info({table})")]
            text = io.StringIO()
            writer = csv.DictWriter(text, fieldnames=columns)
            writer.writeheader()
            writer.writerows(rows)
            archive.writestr(f"{table}.csv", text.getvalue())
    return buffer.getvalue()


def reset_progress(db_file: Path | None = None) -> None:
    """Delete all learner data but keep the schema (and recreate the default profile)."""
    with get_conn(db_file) as conn:
        for table in USER_TABLES:
            conn.execute(f"DELETE FROM {table}")  # noqa: S608 – fixed table names
        ensure_profile(conn)
