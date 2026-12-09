-- 001: initial schema. Migrations are additive only: never drop or rename a table holding user progress.

CREATE TABLE IF NOT EXISTS user_profile (
    id               INTEGER PRIMARY KEY CHECK (id = 1),
    display_name     TEXT    NOT NULL DEFAULT 'Learner',
    created_at       TEXT    NOT NULL,
    daily_goal_type  TEXT,               -- NULL = use settings default
    daily_goal_value INTEGER,
    exam_date        TEXT,               -- optional ISO date
    streak_freezes   INTEGER NOT NULL DEFAULT 0,
    prefs            TEXT    NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS lesson_progress (
    lesson_id    TEXT PRIMARY KEY,
    status       TEXT NOT NULL DEFAULT 'opened',   -- opened | completed
    opened_at    TEXT NOT NULL,
    completed_at TEXT,
    check_score  REAL,
    time_spent_s INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS question_attempts (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    question_id TEXT    NOT NULL,
    session_id  TEXT    NOT NULL,
    mode        TEXT    NOT NULL,      -- practice | adaptive | knowledge_check | speed | boss | revision
    answer      TEXT    NOT NULL,      -- JSON
    score       REAL    NOT NULL,      -- 0..1
    correct     INTEGER NOT NULL,      -- 1 when score == 1
    time_ms     INTEGER NOT NULL DEFAULT 0,
    hint_used   INTEGER NOT NULL DEFAULT 0,
    ts          TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_attempts_question ON question_attempts (question_id);
CREATE INDEX IF NOT EXISTS ix_attempts_ts ON question_attempts (ts);

CREATE TABLE IF NOT EXISTS incorrect_notes (
    question_id   TEXT PRIMARY KEY,
    last_answer   TEXT,
    personal_note TEXT NOT NULL DEFAULT '',
    times_wrong   INTEGER NOT NULL DEFAULT 0,
    resolved      INTEGER NOT NULL DEFAULT 0,
    updated_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS srs_state (
    item_type     TEXT    NOT NULL,    -- question | flashcard
    item_id       TEXT    NOT NULL,
    ef            REAL    NOT NULL DEFAULT 2.5,
    interval_days INTEGER NOT NULL DEFAULT 0,
    reps          INTEGER NOT NULL DEFAULT 0,
    lapses        INTEGER NOT NULL DEFAULT 0,
    last_grade    INTEGER,
    due_date      TEXT    NOT NULL,
    updated_at    TEXT    NOT NULL,
    PRIMARY KEY (item_type, item_id)
);

CREATE TABLE IF NOT EXISTS xp_events (
    id     INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT    NOT NULL,
    amount INTEGER NOT NULL,
    ref    TEXT,
    ts     TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS achievements (
    badge_id    TEXT PRIMARY KEY,
    unlocked_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS daily_activity (
    date        TEXT PRIMARY KEY,      -- local ISO date
    seconds     INTEGER NOT NULL DEFAULT 0,
    questions   INTEGER NOT NULL DEFAULT 0,
    goal_met    INTEGER NOT NULL DEFAULT 0,
    freeze_used INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS bookmarks (
    question_id TEXT PRIMARY KEY,
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS game_results (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    game      TEXT NOT NULL,
    score     REAL NOT NULL,
    max_score REAL NOT NULL,
    xp        INTEGER NOT NULL DEFAULT 0,
    details   TEXT NOT NULL DEFAULT '{}',
    ts        TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS mock_attempts (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at  TEXT NOT NULL,
    finished_at TEXT,
    n_items     INTEGER NOT NULL,
    duration_s  INTEGER,
    score_pct   REAL,
    passed      INTEGER,
    scenarios   TEXT NOT NULL DEFAULT '[]',
    settings    TEXT NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS mock_answers (
    attempt_id  INTEGER NOT NULL REFERENCES mock_attempts (id) ON DELETE CASCADE,
    position    INTEGER NOT NULL,
    question_id TEXT    NOT NULL,
    scenario    TEXT,
    answer      TEXT,
    correct     INTEGER,
    flagged     INTEGER NOT NULL DEFAULT 0,
    time_ms     INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (attempt_id, position)
);

CREATE TABLE IF NOT EXISTS daily_boss (
    date      TEXT PRIMARY KEY,
    item_id   TEXT NOT NULL,
    completed INTEGER NOT NULL DEFAULT 0,
    score     REAL
);

CREATE TABLE IF NOT EXISTS course_progress (
    course_id    TEXT PRIMARY KEY,
    completed_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS reteach_events (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    task_statement TEXT NOT NULL,
    trigger        TEXT NOT NULL,      -- auto | manual
    ts             TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tutor_sessions (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at        TEXT    NOT NULL,
    requests          INTEGER NOT NULL DEFAULT 0,
    input_tokens      INTEGER NOT NULL DEFAULT 0,
    output_tokens     INTEGER NOT NULL DEFAULT 0,
    cache_read_tokens INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS ai_questions (
    id             TEXT PRIMARY KEY,
    payload        TEXT NOT NULL,      -- JSON question, source_type ai-generated
    task_statements TEXT NOT NULL DEFAULT '[]',
    created_at     TEXT NOT NULL
);
