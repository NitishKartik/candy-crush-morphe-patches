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


def changed_paths(
    repo: Path, base: str, target: str, paths: list[str] | None
) -> list[str]:
    args = ["diff", "--name-only", base, target]
    if paths is not None:
        args += ["--", *paths]
    out = git(repo, *args)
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


COMPAT_START = re.compile(r"^    val [A-Z0-9_]+ = Compatibility\($")


def _compat_blocks(text: str) -> list[dict]:
    lines = text.splitlines(keepends=True)
    blocks: list[dict] = []
    index = 0
    while index < len(lines):
        if COMPAT_START.match(lines[index]):
            end = index + 1
            while end < len(lines) and lines[end].rstrip("\n") != "    )":
                end += 1
            if end >= len(lines):
                break
            block = "".join(lines[index : end + 1])
            package = PACKAGE_NAME.search(block)
            if package:
                blocks.append(
                    {
                        "package": package.group(1),
                        "start": index,
                        "end": end,
                        "text": block,
                    }
                )
            index = end + 1
        else:
            index += 1
    return blocks


def replace_compat_blocks(local: str, upstream: str, packages: list[str]) -> str:
    """Replace only the named packages' Compatibility blocks, leaving all others."""
    upstream_blocks = {b["package"]: b["text"] for b in _compat_blocks(upstream)}
    local_blocks = {b["package"]: b for b in _compat_blocks(local)}
    for package in packages:
        if package not in local_blocks:
            raise SystemExit(f"local compat is missing block {package}")
        if package not in upstream_blocks:
            raise SystemExit(f"upstream compat is missing block {package}")
    lines = local.splitlines(keepends=True)
    for package in packages:
        block = local_blocks[package]
        lines[block["start"] : block["end"] + 1] = [upstream_blocks[package]]
    return "".join(lines)


def audit_options(repo: Path, config: dict) -> list[str]:
    problems: list[str] = []
    for rel, snippets in config.get("custom_options", {}).items():
        path = Path(repo) / rel
        text = path.read_text(encoding="utf-8") if path.is_file() else ""
        missing = [snippet for snippet in snippets if snippet not in text]
        if missing:
            problems.append(f"{rel}: missing " + ", ".join(missing))
    return problems


def release_key(version: str) -> tuple[tuple[int, ...], int]:
    match = re.match(r"^(\d+(?:\.\d+)*)-candy-crush\.(\d+)$", version)
    if not match:
        return (version_key(version), 0)
    return (version_key(match.group(1)), int(match.group(2)))


def plan(
    state: dict,
    published_version: str,
    latest_tag: str,
    new_versions: dict[str, list[str]],
    changed_paths: list[str],
) -> dict:
    pending = state.get("pending_version")
    if pending:
        if release_key(published_version) >= release_key(pending):
            return {"action": "nothing", "version": None,
                    "reason": f"{pending} is already published"}
        if int(state.get("attempts", 0)) >= 3:
            return {"action": "blocked", "version": pending,
                    "reason": f"{pending} failed 3 releases; manual release required"}
        return {"action": "retry", "version": pending,
                "reason": f"releasing pending {pending}"}
    if new_versions or changed_paths:
        return {"action": "sync", "version": None,
                "reason": f"candy changes between {state.get('base_tag')} and {latest_tag}"}
    return {"action": "nothing", "version": None,
            "reason": "no Candy Crush changes upstream"}


def state_after_sync(state: dict, target_tag: str, version: str) -> dict:
    return {
        **state,
        "pending_version": version,
        "target_tag": target_tag,
        "attempts": 0,
    }


def state_after_success(state: dict) -> dict:
    return {
        **state,
        "base_tag": state.get("target_tag") or state.get("base_tag"),
        "pending_version": None,
        "target_tag": None,
        "attempts": 0,
    }


def state_after_attempt(state: dict, max_attempts: int = 3) -> dict:
    return {**state, "attempts": min(int(state.get("attempts", 0)) + 1, max_attempts)}


def write_notes(
    path: Path,
    version: str,
    target_tag: str,
    changed: list[str],
    new_versions: dict[str, list[str]],
    repo: str = "NitishKartik/candy-crush-morphe-patches",
) -> None:
    lines = [
        f"[**Add to Morphe**](https://morphe.software/add-source?github={repo}"
        "&app=com.king.candycrushsaga&name=Candy%20Crush%20Custom)",
        "",
        f"Automatic sync to upstream `{target_tag}`. Bundle `{version}`.",
        "",
        "Candy Crush Saga, Candy Crush Soda Saga and Blossom Blast Saga only.",
    ]
    if new_versions:
        lines += ["", "**New supported game builds:**"]
        for package, versions in sorted(new_versions.items()):
            lines.append(f"- `{package}`: " + ", ".join(f"`{v}`" for v in versions))
    if changed:
        lines += ["", f"**Upstream files synced ({len(changed)}):**"]
        lines += [f"- `{rel}`" for rel in changed]
    lines += [
        "",
        "The booster quantity, unlimited-lives hours and extra-moves options are preserved.",
        "",
    ]
    Path(path).write_text("\n".join(lines), encoding="utf-8")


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
