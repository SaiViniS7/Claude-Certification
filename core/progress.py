"""Progress queries and updates (profile, XP, daily activity, streaks). No Streamlit imports."""

from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime

from core import streaks, xp
from core.db import now_iso
from core.readiness import AttemptRecord

# ---------------------------------------------------------------- profile


def get_profile(conn: sqlite3.Connection) -> dict:
    row = conn.execute("SELECT * FROM user_profile WHERE id = 1").fetchone()
    profile = dict(row) if row else {}
    profile["prefs"] = json.loads(profile.get("prefs") or "{}")
    return profile


_PROFILE_FIELDS = {"display_name", "daily_goal_type", "daily_goal_value", "exam_date", "streak_freezes"}


def update_profile(conn: sqlite3.Connection, **fields) -> None:
    unknown = set(fields) - _PROFILE_FIELDS
    if unknown:
        raise ValueError(f"Unknown profile fields: {sorted(unknown)}")
    if not fields:
        return
    assignments = ", ".join(f"{name} = ?" for name in fields)
    conn.execute(f"UPDATE user_profile SET {assignments} WHERE id = 1", tuple(fields.values()))  # noqa: S608


def effective_goal(profile: dict, settings: dict) -> tuple[str, int]:
    goal_type = profile.get("daily_goal_type") or settings["daily_goal"]["type"]
    goal_value = profile.get("daily_goal_value") or settings["daily_goal"]["value"]
    return goal_type, int(goal_value)


# ---------------------------------------------------------------- XP


def award_xp(conn: sqlite3.Connection, source: str, amount: int, ref: str | None = None) -> int:
    if amount:
        conn.execute(
            "INSERT INTO xp_events (source, amount, ref, ts) VALUES (?, ?, ?, ?)", (source, amount, ref, now_iso())
        )
    return amount


def total_xp(conn: sqlite3.Connection) -> int:
    return int(conn.execute("SELECT COALESCE(SUM(amount), 0) FROM xp_events").fetchone()[0])


def level_info(conn: sqlite3.Connection, settings: dict) -> xp.LevelInfo:
    return xp.level_for(total_xp(conn), settings["levels"])


# ---------------------------------------------------------------- daily activity & streaks


def day_records(conn: sqlite3.Connection) -> dict[date, streaks.DayRecord]:
    return {
        date.fromisoformat(r["date"]): streaks.DayRecord(bool(r["goal_met"]), bool(r["freeze_used"]))
        for r in conn.execute("SELECT date, goal_met, freeze_used FROM daily_activity")
    }


def today_activity(conn: sqlite3.Connection, today: date | None = None) -> dict:
    today = today or date.today()
    row = conn.execute("SELECT * FROM daily_activity WHERE date = ?", (today.isoformat(),)).fetchone()
    return dict(row) if row else {"date": today.isoformat(), "seconds": 0, "questions": 0, "goal_met": 0}


def record_activity(
    conn: sqlite3.Connection, settings: dict, seconds: int = 0, questions: int = 0, today: date | None = None
) -> bool:
    """Add study time / answered questions to today. Returns True when this call newly met the daily goal.

    Newly meeting the goal awards daily-goal XP (+ streak bonus) and may earn a streak freeze.
    """
    today = today or date.today()
    key = today.isoformat()
    conn.execute("INSERT OR IGNORE INTO daily_activity (date) VALUES (?)", (key,))
    conn.execute(
        "UPDATE daily_activity SET seconds = seconds + ?, questions = questions + ? WHERE date = ?",
        (max(0, int(seconds)), max(0, int(questions)), key),
    )
    row = conn.execute("SELECT * FROM daily_activity WHERE date = ?", (key,)).fetchone()
    if row["goal_met"]:
        return False
    goal_type, goal_value = effective_goal(get_profile(conn), settings)
    if not streaks.goal_met(row["seconds"], row["questions"], goal_type, goal_value):
        return False

    conn.execute("UPDATE daily_activity SET goal_met = 1 WHERE date = ?", (key,))
    streak_now = streaks.current_streak(day_records(conn), today)
    award_xp(conn, "daily_goal", settings["xp"]["daily_goal_met"], key)
    award_xp(conn, "streak_bonus", xp.streak_bonus(streak_now, settings["xp"]), key)

    goal_days = conn.execute("SELECT COUNT(*) FROM daily_activity WHERE goal_met = 1").fetchone()[0]
    held = get_profile(conn).get("streak_freezes", 0)
    cfg = settings["streak"]
    if streaks.earns_freeze(goal_days, cfg["freeze_earn_every"], held, cfg["freeze_max"]):
        update_profile(conn, streak_freezes=held + 1)
    return True


def apply_pending_freeze(conn: sqlite3.Connection, today: date | None = None) -> date | None:
    """If yesterday was missed while a streak was alive and a freeze is held, spend it. Returns the day covered."""
    today = today or date.today()
    held = get_profile(conn).get("streak_freezes", 0)
    day = streaks.freeze_to_apply(day_records(conn), today, held)
    if day is None:
        return None
    conn.execute("INSERT OR IGNORE INTO daily_activity (date) VALUES (?)", (day.isoformat(),))
    conn.execute("UPDATE daily_activity SET freeze_used = 1 WHERE date = ?", (day.isoformat(),))
    update_profile(conn, streak_freezes=held - 1)
    return day


def streak_summary(conn: sqlite3.Connection, today: date | None = None) -> dict:
    today = today or date.today()
    days = day_records(conn)
    return {
        "current": streaks.current_streak(days, today),
        "longest": streaks.longest_streak(days),
        "freezes": get_profile(conn).get("streak_freezes", 0),
        "today_met": bool(days.get(today) and days[today].goal_met),
    }


# ---------------------------------------------------------------- learning progress


def lessons_completed(conn: sqlite3.Connection) -> set[str]:
    return {r[0] for r in conn.execute("SELECT lesson_id FROM lesson_progress WHERE status = 'completed'")}


def lesson_states(conn: sqlite3.Connection) -> dict[str, dict]:
    return {r["lesson_id"]: dict(r) for r in conn.execute("SELECT * FROM lesson_progress")}


def open_lesson(conn: sqlite3.Connection, lesson_id: str) -> None:
    conn.execute(
        "INSERT OR IGNORE INTO lesson_progress (lesson_id, status, opened_at) VALUES (?, 'opened', ?)",
        (lesson_id, now_iso()),
    )


def complete_lesson(conn: sqlite3.Connection, lesson_id: str, check_score: float, settings: dict) -> bool:
    """Mark a lesson complete after a passed knowledge check. Returns True (and awards XP) the first time only."""
    open_lesson(conn, lesson_id)
    row = conn.execute("SELECT status, check_score FROM lesson_progress WHERE lesson_id = ?", (lesson_id,)).fetchone()
    best = max(check_score, row["check_score"] or 0.0)
    if row["status"] == "completed":
        conn.execute("UPDATE lesson_progress SET check_score = ? WHERE lesson_id = ?", (best, lesson_id))
        return False
    conn.execute(
        "UPDATE lesson_progress SET status = 'completed', completed_at = ?, check_score = ? WHERE lesson_id = ?",
        (now_iso(), best, lesson_id),
    )
    award_xp(conn, "lesson_complete", settings["xp"]["lesson_complete"], lesson_id)
    award_xp(conn, "knowledge_check_pass", settings["xp"]["knowledge_check_pass"], lesson_id)
    return True


def record_check_score(conn: sqlite3.Connection, lesson_id: str, check_score: float) -> None:
    """Store the best knowledge-check score for a lesson that wasn't passed (yet)."""
    open_lesson(conn, lesson_id)
    conn.execute(
        "UPDATE lesson_progress SET check_score = MAX(COALESCE(check_score, 0), ?) WHERE lesson_id = ?",
        (check_score, lesson_id),
    )


def has_attempted(conn: sqlite3.Connection, question_id: str) -> bool:
    return conn.execute("SELECT 1 FROM question_attempts WHERE question_id = ? LIMIT 1", (question_id,)).fetchone() is not None


def record_attempt(
    conn: sqlite3.Connection,
    question_id: str,
    answer: list[str],
    score: float,
    mode: str,
    session_id: str,
    time_ms: int = 0,
    hint_used: bool = False,
) -> None:
    """Store every attempt; keep the incorrect-answer notebook in step."""
    ts = now_iso()
    conn.execute(
        "INSERT INTO question_attempts (question_id, session_id, mode, answer, score, correct, time_ms, hint_used, ts) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (question_id, session_id, mode, json.dumps(answer), score, int(score >= 1.0), int(time_ms), int(hint_used), ts),
    )
    if score < 1.0:
        conn.execute(
            "INSERT INTO incorrect_notes (question_id, last_answer, times_wrong, resolved, updated_at) "
            "VALUES (?, ?, 1, 0, ?) ON CONFLICT(question_id) DO UPDATE SET "
            "last_answer = excluded.last_answer, times_wrong = times_wrong + 1, resolved = 0, updated_at = excluded.updated_at",
            (question_id, json.dumps(answer), ts),
        )
    else:
        conn.execute("UPDATE incorrect_notes SET resolved = 1, updated_at = ? WHERE question_id = ?", (ts, question_id))


def log_reteach(conn: sqlite3.Connection, task_statement: str, trigger: str) -> None:
    conn.execute(
        "INSERT INTO reteach_events (task_statement, trigger, ts) VALUES (?, ?, ?)", (task_statement, trigger, now_iso())
    )


def due_reviews(conn: sqlite3.Connection, today: date | None = None) -> int:
    today = today or date.today()
    return int(conn.execute("SELECT COUNT(*) FROM srs_state WHERE due_date <= ?", (today.isoformat(),)).fetchone()[0])


def attempt_records(conn: sqlite3.Connection, question_meta: dict[str, dict]) -> list[AttemptRecord]:
    """Join stored attempts with question metadata. Attempts for questions no longer in the bank are skipped."""
    records = []
    for row in conn.execute("SELECT question_id, score, ts FROM question_attempts ORDER BY ts"):
        meta = question_meta.get(row["question_id"])
        if not meta:
            continue
        records.append(
            AttemptRecord(
                question_id=row["question_id"],
                domain=meta["domain"],
                difficulty=meta["difficulty"],
                task_statements=tuple(meta.get("task_statements", ())),
                score=float(row["score"]),
                ts=datetime.fromisoformat(row["ts"]),
            )
        )
    return records
