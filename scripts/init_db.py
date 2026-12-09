"""Create or upgrade the database. The app also runs this automatically on launch.

Usage:  python scripts/init_db.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core import db, paths  # noqa: E402


def main() -> None:
    applied = db.init_db()
    print(f"Database: {paths.db_path()}")
    print("Applied migrations: " + (", ".join(applied) if applied else "none (already up to date)"))


if __name__ == "__main__":
    main()
