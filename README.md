# Claude Academy

A local, gamified study app for the **Claude Certified Architect – Foundations (CCAR-F)** exam.
It follows the official exam guide (v1.1): 5 domains, 30 task statements and 6 scenarios.
It runs entirely on your computer, and your progress stays in a local SQLite file.

> All practice questions are original. They are not official Anthropic exam questions.

## What works today
- **Dashboard:** learning-path progress, a readiness indicator (with the formula shown), XP and level,
  daily goal, streak with freezes, a mastery heatmap for all 30 task statements, and the official blueprint.
- **Learning Path:** 30 lessons, one per official exam objective, in a beginner-friendly order, plus two
  optional foundation lessons marked "not on the exam". Each lesson has a plain explanation, a diagram, a
  banking / insurance / IT scenario, common mistakes, exam tips, interview practice, a hands-on lab where the
  objective needs one, and a knowledge check that explains every option. Pass the check to open the next lesson,
  or press "Teach me again" for a different explanation.
- **Settings:** your name, daily goal, exam date, domain weights (official by default), AI connection check,
  progress export (JSON / CSV) and reset.

Quizzes, revision, games, mock exams and the AI tutor are added in later milestones.

## Setup

You need **Python 3.11 or newer**.

### Windows (PowerShell)
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python -m streamlit run app.py
```

### macOS / Linux
```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

The app opens at http://localhost:8501. The database is created on first launch in `data/`.

## Optional: AI features
The app works fully offline. To enable AI features later:
1. Easiest: run `ant auth login` once (browser sign-in; the SDK picks it up automatically).
2. Or copy `.env.example` to `.env` and set `ANTHROPIC_API_KEY=...`.

Then use **Settings → AI connection → Test connection**. Your key is never shown, logged or stored by the app,
and `.env` is git-ignored.

## Tests
```powershell
.\.venv\Scripts\python -m pytest
```

## Your data
- Progress: `data/academy.db`. Personal settings: `data/user_settings.yaml`. Both are git-ignored.
- Set `CLAUDE_ACADEMY_DATA_DIR` to keep them somewhere else.
- Export or reset from **Settings → Your data**.

## Project layout and contributing
See [CLAUDE.md](CLAUDE.md) for the architecture, conventions and how to add content.
The official syllabus mapping is in [docs/syllabus_map.md](docs/syllabus_map.md).
