"""Check the content bank. Exit code 1 if there are errors.

Usage:
  python scripts/validate_content.py                 # check, print errors and warnings
  python scripts/validate_content.py --write-docs    # also regenerate docs/coverage_report.md and docs/traceability.md
  python scripts/validate_content.py --strict        # missing task-statement lessons become errors
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core import paths  # noqa: E402
from core.content import load_bank  # noqa: E402
from core.syllabus import load_syllabus  # noqa: E402
from core.validation import coverage_markdown, traceability_markdown, validate  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--write-docs", action="store_true")
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()

    bank = load_bank()
    syllabus = load_syllabus()
    result = validate(bank, syllabus, strict=args.strict)

    print(f"Lessons: {len(bank.official_lessons())} official, {len(bank.supplementary_lessons())} supplementary")
    print(f"Questions: {len(bank.questions)}")
    for w in result.warnings:
        print(f"WARNING  {w}")
    for e in result.errors:
        print(f"ERROR    {e}")

    if args.write_docs:
        docs = paths.ROOT / "docs"
        (docs / "coverage_report.md").write_text(coverage_markdown(bank, syllabus), encoding="utf-8")
        (docs / "traceability.md").write_text(traceability_markdown(bank, syllabus), encoding="utf-8")
        print("Wrote docs/coverage_report.md and docs/traceability.md")

    print("OK" if result.ok else f"FAILED with {len(result.errors)} error(s)")
    return 0 if result.ok else 1


if __name__ == "__main__":
    sys.exit(main())
