#!/usr/bin/env python3
"""Start a new work report.

Usage:
    python3 tools/new_report.py "Fix Soda crash on 1.332.6"
    python3 tools/new_report.py "Fix Soda crash" --author "Jane"
    python3 tools/new_report.py "Fix Soda crash" --date 2026-12-11 --dry-run

Creates reports/YYYY-MM-DD-<slug>.md from reports/TEMPLATE.md and adds the row to the
table in reports/README.md (newest first). Open the file and fill it in before committing.
"""

from __future__ import annotations

import argparse
import datetime
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
TEMPLATE = REPORTS / "TEMPLATE.md"
INDEX = REPORTS / "README.md"
HEADER = "| Date | Report | Scope |\n|---|---|---|\n"


def slugify(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return slug[:60] or "change"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("title", help="short title, e.g. 'Fix Soda crash on 1.332.6'")
    parser.add_argument("--date", default=datetime.date.today().isoformat(), help="YYYY-MM-DD")
    parser.add_argument("--author", default="<your name or AI model>", help="who did the work")
    parser.add_argument("--scope", default="", help="optional scope for the index table")
    parser.add_argument("--dry-run", action="store_true", help="print the path without writing")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    slug = slugify(args.title)
    name = f"{args.date}-{slug}.md"
    path = REPORTS / name

    if path.exists():
        raise SystemExit(f"{path.relative_to(ROOT)} already exists; pick another title")

    text = TEMPLATE.read_text(encoding="utf-8")
    text = text.replace("# <Short title>", f"# {args.title}", 1)
    text = text.replace("YYYY-MM-DD", args.date, 1)
    text = text.replace("<name, or AI model and tool>", args.author, 1)

    if args.dry_run:
        print(f"would create {path.relative_to(ROOT)}")
        print(f"would index it as: | {args.date} | [{args.title}]({name}) | {args.scope or args.title} |")
        return 0

    REPORTS.mkdir(exist_ok=True)
    path.write_text(text, encoding="utf-8")

    index = INDEX.read_text(encoding="utf-8")
    if name in index:
        print(f"created {path.relative_to(ROOT)} (already indexed)")
        return 0
    if HEADER not in index:
        raise SystemExit("reports/README.md is missing the report table header")

    row = f"| {args.date} | [{args.title}]({name}) | {args.scope or args.title} |\n"
    index = index.replace(HEADER, HEADER + row, 1)
    INDEX.write_text(index, encoding="utf-8")

    print(f"created {path.relative_to(ROOT)}")
    print("Fill it in, then commit it with your change.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
