#!/usr/bin/env python3
"""Trigger the GitHub Release workflow and wait for it.

Usage:
    python3 tools/release.py 1.101.0-candy-crush.2
    python3 tools/release.py 1.101.0-candy-crush.2 --notes "What changed"
    python3 tools/release.py 1.101.0-candy-crush.2 --notes-file notes.md
    python3 tools/release.py 1.101.0-candy-crush.2 --dry-run
    python3 tools/release.py 1.101.0-candy-crush.2 --no-watch

Requires: git, python3 and an authenticated `gh` CLI.
The actual build runs on GitHub Actions, so this works from any device,
including Termux without an Android SDK.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import time

WORKFLOW = "release.yml"


def run(cmd: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(cmd, text=True, capture_output=True)
    if check and result.returncode != 0:
        sys.stderr.write(result.stdout)
        sys.stderr.write(result.stderr)
        raise SystemExit(f"command failed: {' '.join(cmd)}")
    return result


def repo_name() -> str:
    result = run(["gh", "repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner"])
    return result.stdout.strip()


def ensure_clean_tree() -> None:
    status = run(["git", "status", "--porcelain"]).stdout.strip()
    if status:
        raise SystemExit(
            "working tree is not clean; commit or stash changes first:\n" + status
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("version", help="version to release, e.g. 1.101.0-candy-crush.2")
    parser.add_argument("--notes", help="release notes in Markdown")
    parser.add_argument("--notes-file", help="read release notes from this file")
    parser.add_argument("--dry-run", action="store_true", help="build and prepare without publishing")
    parser.add_argument("--no-watch", action="store_true", help="do not wait for the workflow")
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    if args.notes and args.notes_file:
        raise SystemExit("use either --notes or --notes-file, not both")

    notes = args.notes
    if args.notes_file:
        notes = open(args.notes_file, encoding="utf-8").read()

    ensure_clean_tree()

    repo = repo_name()
    dispatch = [
        "gh", "workflow", "run", WORKFLOW,
        "--ref", "main",
        "-f", f"version={args.version}",
    ]
    if args.dry_run:
        dispatch += ["-f", "dry_run=true"]
    if notes:
        dispatch += ["-f", f"notes={notes}"]

    print(f"Triggering {WORKFLOW} for {args.version} in {repo}...")
    run(dispatch)

    if args.no_watch:
        print("Workflow started. Open the Actions tab to follow it.")
        return 0

    # The run takes a moment to appear in the list.
    run_id = None
    for _ in range(20):
        time.sleep(3)
        result = run([
            "gh", "run", "list",
            "--workflow", WORKFLOW,
            "--limit", "1",
            "--json", "databaseId,status,conclusion,createdAt",
        ])
        import json
        runs = json.loads(result.stdout or "[]")
        if runs:
            run_id = str(runs[0]["databaseId"])
            break

    if not run_id:
        raise SystemExit("could not find the workflow run; open the Actions tab")

    print(f"Watching run {run_id}...")
    watch = subprocess.run(["gh", "run", "watch", run_id, "--exit-status", "--interval", "15"])
    if watch.returncode != 0:
        print(f"\nRelease failed. Logs: gh run view {run_id} --log-failed")
        return watch.returncode

    if args.dry_run:
        print(f"Dry run finished successfully: gh run view {run_id}")
    else:
        print(f"Released: https://github.com/{repo}/releases/tag/v{args.version}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
