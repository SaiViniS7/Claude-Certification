# Claude Academy — Build Plan (rev. 2, aligned to the official exam guide)

## Context
You want a local, gamified Streamlit app to prepare for **Claude Certified Architect – Foundations (CCAR-F)**, and to become able to design and run real enterprise Claude systems. The workspace is empty, so this is a greenfield build. Your decisions so far:
- **Require Python 3.11+.** This PC has only 3.10, so you install 3.11+ before milestone 2. The README covers it.
- **Features first.** About 12 strong questions per domain at first, then grow to 30+ per domain, with a coverage report each pass.

**Primary source:** *Claude Certified Architect – Foundations Exam Guide v1.1 (Nov 2026)*, which you supplied. It gets copied to `docs/official/` and git-ignored, so it isn't redistributed if the repo is ever pushed.

## What the official guide changes (vs. your brief)
| Item | Your brief | Official guide → what the app does |
|---|---|---|
| Domain numbering | D2 Claude Code, D3 Prompting, D4 Tools/MCP | **D1 Agentic Arch & Orchestration 27% · D2 Tool Design & MCP 18% · D3 Claude Code Config & Workflows 20% · D4 Prompt Eng & Structured Output 20% · D5 Context Mgmt & Reliability 15%.** Official numbering used everywhere, `verified: true`. |
| Learning order | D3→D4→D1→D5→D2 (old numbers) | Same order in the new numbers: **D4 → D2 → D1 → D5 → D3**, with SUPP foundations first. |
| Syllabus granularity | Topic list | **30 official task statements** (1.1–1.7, 2.1–2.5, 3.1–3.6, 4.1–4.6, 5.1–5.6). Each lesson maps to one or more statements, and every question carries a `task_statement` tag. |
| Exam format | Unknown | **60 items, 120 min. Multiple-choice (1 of 4) and multiple-response ("select N"). 4 scenarios drawn at random from 6. Scaled score 100–1000, pass 720. $125, valid 12 months.** Domain % correct is shown on the score report. |
| Scenarios | — | **6 official scenarios** (S1 Customer Support Agent, S2 Code Gen with Claude Code, S3 Multi-Agent Research, S4 Developer Productivity, S5 Claude Code in CI, S6 Structured Data Extraction). Questions get a `scenario` tag, and the mock exam is built from 4 random scenarios. |
| Out of scope (officially) | Several of your topics | Streaming/SSE, prompt-caching details, embeddings/vector DBs (so RAG internals), computer use, vision, auth/billing, rate limits/pricing, tokenisation, fine-tuning, Constitutional AI/RLHF, cloud-provider config, MCP hosting. These stay as **SUPP** (clearly labelled "not on the exam") and are kept out of mock exams and readiness. |
| Agent SDK | Barely mentioned | It's central to the exam: agentic loop, hooks (PostToolUse, tool-call interception), Task tool + `allowedTools`, AgentDefinition, `--resume`, `fork_session`. Gets its own lessons in D1. |

**Two accuracy conflicts to teach explicitly** (shown as a "Current API note" beside the exam answer):
1. The guide teaches `tool_choice: "any"` and forced tool selection. On the newest models (e.g. Opus 5.5, Sonnet 5.5), the current API rejects those (400) and recommends `auto` + `strict: true` or structured outputs (`output_config.format`). Questions keep the guide's exam framing, and the explanation adds the current-API caveat.
2. The guide names the subagent spawner the **Task tool**. Milestone 1 checks the current Claude Code / Agent SDK docs for any rename, and records the result in `docs/syllabus_map.md`.

**Things I can't replicate exactly, labelled as such in the UI:** the scaled score. The mock exam reports percent correct and an *estimated* band. The practice pass threshold (default 72%) is labelled "approximation – the real exam uses scaled scoring with a 720 cut score."

**Confirmed again by your certification-page screenshots:** the same 5 domains and weights. The page also lists the free **Anthropic Academy prep courses**, "most candidates complete them in order": AI Fluency: Framework & Foundations (100), Claude 101 (100), Building with the Claude API (100–200), Claude with Amazon Bedrock (100–200), Claude on Google Cloud (100–200), Introduction to Model Context Protocol (200), Claude Code in Action (200). These go into `config/settings.yaml` as an editable list. The Learning Path gets an **"Official prep courses"** checklist where you tick each course off (a DB table `course_progress`; done courses earn XP). Each course is mapped to the domains it supports. Bedrock and Google Cloud are marked optional, because cloud-provider config is officially out of scope. Course URLs aren't in the screenshot, so you paste them into Settings, or I add them once confirmed.

**The guide's 12 sample questions are not copied into the bank.** All bank questions are original and labelled "Original practice question – not an official Anthropic exam question." The Learning Path links to guide §9 for the official samples. The guide's 4 preparation exercises become the hands-on "Labs" tab of the matching lessons.

## Learning-quality requirements (added by you mid-build) → how each is met
| Requirement | Implementation |
|---|---|
| Every official objective has ≥1 dedicated lesson | **30 core lessons, one per task statement** (L-1.1 … L-5.6), plus SUPP lessons. The validator fails if any task statement lacks a primary lesson. |
| Every lesson has beginner, intermediate and certification questions | The lesson's `knowledge_check` must include ≥1 question at each of those three levels, enforced by the validator. **Minimum 90 official questions** in milestone 4, rising to 150+. |
| Every wrong answer gives a meaningful explanation | `option_explanations` required for every option, at least 40 characters each, and not a copy of another option's explanation (validator check). |
| Banking / insurance / enterprise IT examples | `business_scenario.industry` required on every lesson. The coverage report shows the industry mix (target: each industry in ≥25% of lessons). |
| Hands-on labs where implementation is required | `lab` required on lessons whose task statement has implementation-type "Skills in" bullets (flagged `needs_lab: true` in syllabus.yaml). Labs include steps, starter code, a self-check list and expected results. |
| Never mix SUPP with official syllabus | SUPP content uses a different visual badge and colour, is excluded from readiness, mastery and mock exams, and sits in its own Learning Path section. Validator: SUPP items can't carry task_statements. |
| Mastery per task statement | A `ts_mastery` view over attempts: recency-decayed accuracy per task statement, plus mastery levels (Not started / Learning / Practising / Mastered). Shown as a 30-cell heatmap on the Dashboard and My Progress. |
| Teach before test | A question is served only if its lesson has been opened (the default; an "unlock all" toggle exists in Settings). The mock exam warns if you haven't studied every lesson yet. |
| "Teach Me Again" | After 2+ misses on the same task statement within the window, the next question is replaced by a re-teach card: the lesson's `reteach` section (a different analogy, a different industry example, a worked contrast of correct vs tempting-wrong answer), then one confirmation question. A button on every wrong-answer screen does the same on demand. |
| Visual architecture challenges | The "Design the AI System" and "MCP Mission" games render your chosen components and connections live as Graphviz diagrams, then show the reference architecture next to yours with differences highlighted. Covers agentic loops, coordinator/subagents, MCP host/client/server/tools/resources, hooks and tool-choice flows. |
| Traceability objectives ↔ lessons ↔ questions ↔ mocks | Every item carries `task_statements`. A **Traceability** tab in My Progress (and `docs/traceability.md`, generated by the validator) shows TS → lessons → question IDs → how often it appeared in your mocks → your mastery. Mock review groups results by task statement. |

## Folder structure
```
claude_academy/
├── app.py                 # st.navigation; DB init on first run; theme injection
├── CLAUDE.md  README.md  requirements.txt (pinned)  .env.example  .gitignore
├── .streamlit/config.toml # dark navy/purple base theme
├── config/settings.yaml   # domains (official, verified), task statements, scenarios, exam format, XP, levels,
│                          # daily goal, SM-2, readiness, model_id default
├── content/
│   ├── syllabus.yaml                    # 5 domains → 30 task statements → knowledge/skills bullets (paraphrased), 6 scenarios
│   ├── lessons/<domain>/<topic>.yaml    # one lesson per file
│   ├── questions/D1.yaml … D5.yaml, SUPP.yaml
│   ├── flashcards/<domain>.yaml
│   ├── glossary.yaml
│   └── games/*.yaml                     # one file per game
├── core/   config.py db.py migrations/ schemas.py content.py quiz_engine.py srs.py xp.py streaks.py
│           achievements.py readiness.py reports.py mock_exam.py
├── pages/  9 sidebar pages, registered explicitly (a page appears only once its milestone ships)
├── games/  one module per game, each exposing render()
├── tutor/  client.py prompts.py offline.py
├── ui/     theme.css components.py (cards, rings, label chips, scenario banner, timer fragment)
├── scripts/init_db.py  scripts/validate_content.py
├── docs/   syllabus_map.md  coverage_report.md  official/ (your PDF, git-ignored)
└── tests/
```
Additions to your layout: `pydantic` + `PyYAML`, so one schema is shared by the app and the validator (the guide also lists Pydantic validation-retry loops as in scope, so the app's own code becomes a worked example). Plus `content/syllabus.yaml` as the official objective map.

## Content schemas (pydantic, documented in CLAUDE.md)
Common fields: `id, domain (D1–D5|SUPP), task_statements: ["2.1", …], topic, source_type (official-objective|docs-based|supplementary|ai-generated), reference, last_reviewed`.
- **Question:** `type, difficulty, scenario (S1–S6|null), stem, code?, options[{key,text}], correct[], select_count?, pairs?, answers?, explanation, option_explanations{every key}, current_api_note?, hint, tags`. Type rules are enforced: mcq/scenario/code/architecture/debugging/true_false need exactly 1 correct answer. `multi_select` has `select_count` = len(correct), mirroring the exam's "select N" format.
- **Lesson:** `id, domain, task_statements, order, title, level, prerequisites`, then sections `simple_explanation, why_it_matters, how_claude_uses_it, business_scenario{industry: banking|insurance|enterprise_it, text}, diagram{kind: mermaid|graphviz, source}, implementation, code{language, source, runnable}, common_mistakes, interview_questions, lab?` (from the guide's exercises), `knowledge_check: [question ids]`.
- **Flashcard:** `id, domain, task_statements, front, definition, purpose, use_case`.
- **Game items:** a small schema per game file.

Diagrams: Mermaid via a small HTML component with a CDN script (if you're offline, the diagram source is shown instead); Graphviz via `st.graphviz_chart`.

## Database (SQLite `data/academy.db`, git-ignored)
`schema_version` · `user_profile` · `lesson_progress` · `question_attempts` (question_id, session_id, mode, answer JSON, score 0–1, correct, time_ms, hint_used, ts) · `incorrect_notes` · `srs_state` (item_type, item_id, ef, interval, reps, due_date, lapses) · `xp_events` · `achievements` · `daily_activity` (date, minutes, questions, freeze_used) · `bookmarks` · `game_results` · `mock_attempts` + `mock_answers` (scenario, flagged, time_ms) · `daily_boss` · `tutor_sessions` (token counts only, never keys) · `ai_questions` (kept apart from the main bank).

Numbered, additive SQL migrations tracked in `schema_version`. `init_db` runs on every launch (idempotent). Settings has JSON/CSV export and a confirmed reset.

## Key logic
- **Scoring:** multiple-response = max(0, (correct picked − wrong picked) / total correct). Match = share of correct pairs. "Correct" = score 1.0. In the mock exam, multiple-response is all-or-nothing, which is the stricter assumption (labelled). XP = base × difficulty multiplier × score, minus the hint penalty. All values in config.
- **SM-2:** quiz grades map wrong→1, partial→3, correct→4, fast-correct→5. Flashcards map Again/Hard/Good/Easy → 1/3/4/5. Lapses ≥ 2 raise priority.
- **Adaptive selection:** weighted pick from due SRS items, then weak task statements, then unseen, then not seen recently. No repeats within a session.
- **Readiness (working shown on screen):** per domain, recency-decayed accuracy on advanced and certification questions (in-scope only). A domain counts only after a minimum number of attempts (default 10). Readiness = Σ official weight × domain score. Also shown per task statement as a 30-cell heatmap. Labelled "study indicator, not a pass prediction."
- **Mock exam:** 4 of 6 scenarios × 15 items (60 total, configurable), with the domain mix checked against the official weights. 120-min countdown via `st.fragment(run_every=1)` against a wall-clock deadline, auto-submit, flag/back-navigation, no hints. Review shows domain % correct, as on the real score report.
- **Streaks:** a day counts when the daily goal is met. An optional freeze covers one missed day. Daily boss is seeded by date so it's the same all day.

## AI Tutor (Python `anthropic` SDK)
- `ANTHROPIC_API_KEY` from env or `.env` (or an `ant auth login` profile). `MODEL_ID` default `claude-opus-5-5`, in config only.
- `client.messages.stream(...)`. System prompt = lesson text with `cache_control`, plus your weak task statements. Adaptive thinking, effort set in config. Prompt grading and question generation return `output_config.format` JSON. `stop_reason` is checked (including `refusal`) before reading. Typed error chain with friendly messages. Token and cache-read usage summed per session.
- Settings shows whether a key is detected, with a "test connection" button.
- **Offline:** pure-Python TF-IDF search over lessons, glossary and explanations.
- Before writing this code I'll read the skill's `python/claude-api/README.md`, `streaming.md` and `tool-use.md`.

## Milestones (each ends: validator ✓ → pytest ✓ → `streamlit run` smoke check → git commit → report)
1. **Syllabus mapping:** `docs/syllabus_map.md` and `content/syllabus.yaml` built from the guide (30 task statements, 6 scenarios, in-scope and out-of-scope lists). Check current docs on the two conflicts above and list anything still unverified. `git init`.
2. **Foundation:** structure, config, DB + migrations, theme, navigation, Dashboard (real data, zero state), Settings (weights editor, export/reset, key status), CLAUDE.md, README, first tests.
3. **Content + Learning Path:** schemas, validator, lessons in D4 → D2 → D1 → D5 → D3 order (SUPP foundations first), lesson viewer with diagrams, labs and a knowledge check that gates the next topic.
4. **Quiz engine:** all 9 types (exam-style MCQ and multiple-response foremost), feedback, hints, bookmarks, retry, adaptive mode, at least 12 questions per domain, at least 1 per task statement, plus SUPP.
5. **Gamification:** XP, levels, streak + freeze, badges, readiness + task-statement heatmap, dashboard charts, weekly report, My Progress.
6. **Revision Centre:** SM-2, incorrect-answer notebook, flashcards, weak-topic and 10-minute sessions, today's schedule.
7. **Games:** all 10, playable, saving results, giving XP. The Scenario Simulator uses the 6 official scenario contexts.
8. **Mock exam:** scenario-based 60/120 flow, review, history trend.
9. **AI Tutor:** online + offline.
10. **Final QA + content growth:** toward 30+ per domain (150+) and at least 5 per task statement, at least a third certification-level scenario items, coverage report, full click-through, docs updated, list of items to verify.

Milestones 1–4 are realistic for this session. Later milestones continue in later sessions, and each one leaves the app runnable and committed.

## Verification
- `python scripts/validate_content.py`: schema, unique IDs, near-duplicate stems (difflib > 0.9), correct-count and `select_count` rules, every option explained, lesson/topic/task-statement references resolve, coverage table by domain × difficulty × type × task statement × scenario.
- `pytest`: scoring/partial credit, XP, streak + freeze, SM-2, readiness (minimum-attempt gate, decay, in-scope filter), mock-exam draw (4 scenarios, weight mix), migrations on a temp DB, validator good/bad fixtures, offline tutor search. The API client is mocked.
- `streamlit run app.py` + a click-through of every shipped page in the built-in browser, checking the console for errors.
