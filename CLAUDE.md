# Claude Academy — project guide for Claude Code

A local Streamlit app that prepares the user for the **Claude Certified Architect – Foundations (CCAR-F)** exam.
It is built milestone by milestone. The approved plan (all 10 milestones, schemas, the user's
learning-quality requirements) is in `docs/build_plan.md`. Read it before starting a milestone.
See `docs/syllabus_map.md` for the official syllabus mapping.

## Continuing on another machine
1. `git clone` the repo, then create the venv and install requirements (see Run).
2. Copy the official exam guide PDF into `docs/official/` by hand (it is git-ignored).
3. Progress in `data/` is local; move it with Settings → Your data → Export if needed.

## Status
| Milestone | State |
|---|---|
| 1 Syllabus mapping (`content/syllabus.yaml`, `docs/syllabus_map.md`) | done |
| 2 Foundation: config, DB, theme, Dashboard, Settings, tests | done |
| 3 Content schemas, validator, 30 lessons + 2 SUPP, 94 questions, Learning Path | done |
| 4 Quiz engine (all 9 types, adaptive, bookmarks); grow the bank to 12+ per domain | next |
| 5–10 Gamification, Revision Centre, games, mock exam, AI Tutor, final QA | planned |

**Rule: no placeholders.** A page is added to `st.navigation` in `app.py` only when it works end to end.
Settings never shows options for features that don't exist yet.

## Run
```powershell
py -3.12 -m venv .venv            # Python 3.11+ required
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python -m streamlit run app.py
```
The DB is created and migrated automatically on launch (`scripts/init_db.py` does the same by hand).

## Test
```powershell
.\.venv\Scripts\python -m pytest
```
Tests use a temp data dir via the `data_dir` fixture (`CLAUDE_ACADEMY_DATA_DIR`). They never touch `data/`.
Streamlit pages can be exercised headless with `streamlit.testing.v1.AppTest` (`switch_page('views/settings.py')`).

## Architecture
```
app.py            entry: page config, .env, init_db, theme, study-time tracking, sidebar, st.navigation
views/            one file per page (NOT pages/, so Streamlit's auto-discovery stays off)
core/             pure logic + data access, no Streamlit imports
  paths.py        all filesystem locations; data_dir() honours CLAUDE_ACADEMY_DATA_DIR
  config.py       config/settings.yaml (defaults) deep-merged with data/user_settings.yaml (user overrides)
  db.py           SQLite connect/get_conn, migrations, export (JSON / CSV zip), reset
  migrations/     NNN_name.sql, additive only, applied in order, tracked in schema_version
  syllabus.py     typed, cached view of content/syllabus.yaml (domains, 30 task statements, scenarios)
  schemas.py      pydantic Lesson / Question schemas (single-item rules)
  content.py      load_bank(): loads + schema-checks content/, cached until a file changes
  validation.py   whole-bank rules, coverage and traceability reports
  scoring.py      answer scoring (multi_select partial credit)
  learning.py     teach-before-test gating, next lesson
  xp.py streaks.py readiness.py mastery.py   pure functions, fully unit-tested
  progress.py     DB-backed profile, XP, activity, streaks, lesson progress, attempts, incorrect notebook
ui/               theme.css (role tokens), components.py (header, tiles, chips, data_table),
                  charts.py (rings, heatmap, themed graphviz), question.py (widgets + per-option feedback)
tutor/            Anthropic client: key detection, model id, connection test (tutor chat in milestone 9)
content/          learning content as YAML, separate from code
config/           settings.yaml defaults
docs/             syllabus map; docs/official/ holds the exam guide PDF (git-ignored)
```

## Conventions
- **Official vs supplementary.** Official domains are D1–D5 with the guide's numbering and weights.
  Out-of-scope material is domain `SUPP`, always labelled "Not on the exam" (`supp_badge()`), and is
  excluded from readiness, mastery and mock exams. SUPP items never carry task statements.
- **Traceability.** Every lesson and question lists `task_statements` (e.g. `"2.1"`). Mastery is tracked per task statement.
- **Never invent exam facts.** Format, weights, scoring and fees come only from `content/syllabus.yaml`, which
  cites the guide. Unverified items are listed in `docs/syllabus_map.md`.
- **Model IDs live in config only** (`config/settings.yaml` → `model.model_id`, env `MODEL_ID` overrides).
- **Secrets.** `ANTHROPIC_API_KEY` comes from the environment or `.env` (or an `ant auth login` profile). Never
  display, log or store it. `.env`, `data/` and `*.db` are git-ignored.
- **HTML.** Any text placed in `unsafe_allow_html` markup goes through `html.escape`.
- **No `st.dataframe` / `st.table`.** They import pyarrow, whose DLLs fail to load on Windows when the project
  path is long ("filename or extension is too long"). Use `ui.components.data_table(rows, numeric=...)`.
- **Charts.** Plotly with `theme=None` and the tokens in `ui/charts.py`. The mastery heatmap uses the
  ordinal blue ramp `--ca-m0..m3` plus a text label (never colour alone). Single-series charts have no legend.
- **Settings.** Read with `config.load_settings()`. Write user changes only with `config.save_overrides()` /
  `remove_override()`, never by editing `config/settings.yaml` from the app.
- **DB changes.** Add a new `core/migrations/NNN_*.sql`. Never edit an applied migration. Add any new user
  table to `db.USER_TABLES` so export and reset include it.
- **Plain text in the UI.** Use short sentences and everyday words.

## Key formulas (also shown in the UI)
- Readiness: official questions at advanced and certification difficulty only. Recency weight `0.5^(age/14d)`.
  A domain counts after 10 qualifying answers, and the overall score shows only when all 5 count.
  Weighted by domain weights. Labelled "study indicator, not a pass prediction".
- Mastery per task statement: Learning → Practising (≥3 answers, ≥60%) → Mastered (≥5 answers, ≥85%,
  at least one correct certification-level answer).
- Streak: a day counts when the goal is met or a freeze covers it. A freeze covers one missed day only.
  One freeze is earned every 7 goal days, max 2 held.

## Adding content
Read `docs/content_guide.md` (fields, lengths, accuracy rules) and copy the shape of `content/lessons/D4/L-4.1.yaml`.
- Lessons: `content/lessons/<D1..D5|SUPP>/<id>.yaml`. Questions: `content/questions/<D1..D5|SUPP>.yaml`.
- Every official lesson's knowledge check has beginner + intermediate + certification questions on its task statement.
- Diagrams are graphviz DOT only (rendered offline by `st.graphviz_chart`, themed by `ui.charts.themed_dot`).
- Where current docs differ from the guide, add `current_docs_note` (list in `docs/syllabus_map.md` §4).
- Then run `.\.venv\Scripts\python scripts\validate_content.py --strict --write-docs` (regenerates
  `docs/coverage_report.md` and `docs/traceability.md`) and `pytest` (which also runs strict validation).
- Never copy the guide's sample questions. The UI adds the "Original practice question" notice; keep it out of stems.

## Git
Commit at the end of every milestone. Commit messages end with
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
