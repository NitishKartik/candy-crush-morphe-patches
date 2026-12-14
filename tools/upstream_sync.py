#!/usr/bin/env python3
"""Inspect hxreborn/morphe-patches and sync the Candy Crush parts of this fork.

CLI:
    python3 tools/upstream_sync.py check --json
    python3 tools/upstream_sync.py apply --target v1.104.0 --version 1.104.0-candy-crush.1
    python3 tools/upstream_sync.py finalize
    python3 tools/upstream_sync.py retry-info

The script never merges fork-owned, shared-helper or build changes; it stops
and reports what needs a human. See docs/UPSTREAM.md.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

CONFIG_PATH = Path(__file__).resolve().parent / "upstream_sync.json"
STATE_PATH = Path(".github/upstream-sync.json")
NOTES_PATH = Path(".github/upstream-sync-notes.md")
COMPAT_PATH = "patches/src/main/kotlin/app/morphe/patches/shared/compat/AppCompatibilities.kt"
STABLE_TAG = re.compile(r"^v\d+\.\d+\.\d+$")
COMPAT_BLOCK = re.compile(r"= Compatibility\((.*?)^    \)", re.MULTILINE | re.DOTALL)
PACKAGE_NAME = re.compile(r'packageName\s*=\s*"([^"]+)"')
TARGET_VERSION = re.compile(r'AppTarget\(version\s*=\s*"([^"]+)"')


def load_json(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def version_key(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in re.findall(r"\d+", version))


def latest_stable_tag(tags: list[str]) -> str | None:
    stable = [tag for tag in tags if STABLE_TAG.fullmatch(tag)]
    return max(stable, key=version_key) if stable else None


def parse_targets(compat_text: str) -> dict[str, list[str]]:
    targets: dict[str, list[str]] = {}
    for match in COMPAT_BLOCK.finditer(compat_text):
        block = match.group(1)
        package = PACKAGE_NAME.search(block)
        if not package:
            continue
        versions = TARGET_VERSION.findall(block)
        if versions:
            targets[package.group(1)] = versions
    return targets


def newer_targets(
    upstream: dict[str, list[str]], local: dict[str, list[str]], packages: list[str]
) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    for package in packages:
        current = local.get(package) or []
        newest_local = max((version_key(v) for v in current), default=())
        newer = [v for v in upstream.get(package, []) if version_key(v) > newest_local]
        if newer:
            result[package] = newer
    return result


def next_version(base: str, existing_tags: list[str]) -> str:
    pattern = re.compile(rf"^v{re.escape(base)}-candy-crush\.(\d+)$")
    used = [int(match.group(1)) for tag in existing_tags if (match := pattern.match(tag))]
    return f"{base}-candy-crush.{max(used, default=0) + 1}"


def git(repo: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True
    )
    if done.returncode != 0:
        raise SystemExit(done.stderr.strip() or f"git {' '.join(args)} failed")
    return done.stdout.strip()


def changed_paths(repo: Path, base: str, target: str, paths: list[str]) -> list[str]:
    out = git(repo, "diff", "--name-only", base, target, "--", *paths)
    return [line for line in out.splitlines() if line]


def fork_owned_paths(repo: Path, base: str, allowlist: list[str]) -> list[str]:
    # A fork-owned file is one where the fork's HEAD differs from the upstream
    # base it claims to mirror; those must never be merged from upstream.
    return changed_paths(repo, base, "HEAD", allowlist)


def guard_changes(
    changed: list[str],
    fork_owned: list[str],
    config: dict,
    all_changed: list[str] | None = None,
) -> list[str]:
    reasons: list[str] = []
    owned = set(fork_owned)
    for path in changed:
        if path in owned:
            reasons.append(f"fork-owned file changed: {path}")

    # Build/dependency files are applied through 3-way merge, so they are not a
    # stop reason. Only shared helpers that Candy imports are unsafe to apply
    # piecemeal, because upstream's helper may reference removed apps.
    scan = all_changed if all_changed is not None else changed
    guard = config.get("shared_guard", {})
    prefixes = tuple(guard.get("prefixes", []))
    exceptions = set(guard.get("exceptions", []))
    for path in scan:
        if path in exceptions:
            continue
        if prefixes and path.startswith(prefixes):
            reasons.append(f"shared helper changed (manual merge required): {path}")
    return reasons


def assert_baseline(repo: Path, baseline: list[str]) -> None:
    missing = [rel for rel in baseline if not (Path(repo) / rel).is_file()]
    if missing:
        raise SystemExit(
            "fork-owned baseline files are missing:\n  " + "\n  ".join(missing)
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check")
    check.add_argument("--repo", default=".")
    check.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if args.command == "check":
        print("not implemented yet")
        return 1
    return 2


if __name__ == "__main__":
    sys.exit(main())
