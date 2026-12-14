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
import tempfile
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


def fork_owned_paths(
    repo: Path, base: str, allowlist: list[str], baseline: list[str] | None = None
) -> list[str]:
    # A fork-owned file is one where the fork's HEAD differs from the upstream
    # base it claims to mirror, plus every file the fork is known to own. Those
    # must never be merged from upstream.
    #
    # AppCompatibilities.kt is deliberately excluded: the fork keeps the other
    # apps' entries frozen at base, so the file always differs from upstream
    # after a sync. Only its three Candy blocks are maintained here.
    derived = changed_paths(repo, base, "HEAD", allowlist)
    owned = set(baseline or []) | set(derived)
    owned.discard(COMPAT_PATH)
    return sorted(owned)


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
    replacements = []
    for package in packages:
        block = local_blocks[package]
        replacements.append(
            (block["start"], block["end"], upstream_blocks[package])
        )
    # Replace bottom-up so earlier line indices stay valid when a block's
    # replacement changes the number of lines.
    for start, end, replacement in sorted(replacements, reverse=True):
        lines[start : end + 1] = [replacement]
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


def state_without_stale_pending(state: dict, published_version: str) -> tuple[dict, bool]:
    """Treat a pending release that is already published as complete.

    A manual release with a newer suffix (or a finalize that never ran) can
    leave a pending version behind. Keeping it would make every later sync a
    no-op, so the release is cleared and the base advances before planning.
    """
    pending = state.get("pending_version")
    if pending and release_key(published_version) >= release_key(pending):
        return state_after_success(state), True
    return state, False


def plan(
    state: dict,
    published_version: str,
    latest_tag: str,
    new_versions: dict[str, list[str]],
    changed_paths: list[str],
) -> dict:
    state, _ = state_without_stale_pending(state, published_version)
    pending = state.get("pending_version")
    if pending:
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


def repo_tags(repo: Path) -> list[str]:
    return git(repo, "tag", "--list").splitlines()


def published_version(repo: Path) -> str:
    path = Path(repo) / "patches-bundle.json"
    if not path.is_file():
        return ""
    return load_json(path).get("version", "")


def read_text(path: Path) -> str:
    return Path(path).read_text(encoding="utf-8")


def write_json(path: Path, data: dict) -> None:
    Path(path).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def run_check(repo: Path, config: dict, state: dict, published: str) -> dict:
    state, stale = state_without_stale_pending(state, published)
    if stale:
        # Persist the clear even when the run then reports "nothing", so a
        # published pending release can never wedge future syncs.
        write_json(Path(repo) / STATE_PATH, state)
    packages = list(config["games"])
    tags = repo_tags(repo)
    target = latest_stable_tag(tags)
    base = state.get("base_tag")
    result = {
        "action": "nothing",
        "version": None,
        "target_tag": target,
        "base_tag": base,
        "changed_paths": [],
        "new_versions": {},
        "targets": {},
        "reasons": [],
        "published_version": published,
        "reason": "",
    }
    if stale:
        result["stale_pending_cleared"] = True
    if not target or target == base:
        result["reason"] = "base is up to date"
        return result

    candy_changed = changed_paths(repo, base, target, config["allowlist"])
    all_changed = changed_paths(repo, base, target, None)
    local_targets = parse_targets(read_text(Path(repo) / COMPAT_PATH))
    upstream_targets = parse_targets(git(repo, "show", f"{target}:{COMPAT_PATH}"))
    new_versions = newer_targets(upstream_targets, local_targets, packages)
    newest_targets = {
        package: max(upstream_targets[package], key=version_key)
        for package in packages
        if upstream_targets.get(package)
    }
    fork_owned = fork_owned_paths(
        repo, base, config["allowlist"], config.get("fork_owned_baseline", [])
    )
    decision = plan(state, published, target, new_versions, candy_changed)

    result.update(
        {
            "action": decision["action"],
            "version": decision.get("version"),
            "changed_paths": candy_changed,
            "new_versions": new_versions,
            "targets": newest_targets,
            "reason": decision["reason"],
        }
    )
    if decision["action"] == "sync":
        reasons = guard_changes(
            candy_changed, fork_owned, config, all_changed=all_changed
        )
        if reasons:
            result["action"] = "blocked"
            result["reasons"] = reasons
            result["reason"] = "; ".join(reasons)
        else:
            base_version = target[1:] if target.startswith("v") else target
            result["version"] = next_version(base_version, tags)
    return result


def apply_patch(repo: Path, base: str, target: str, paths: list[str]) -> None:
    """Apply upstream's diff for the given paths with a 3-way merge."""
    # Keep the raw output: git's binary patch format needs its trailing blank
    # line, which str.strip() in git() would remove.
    done = subprocess.run(
        ["git", "-C", str(repo), "diff", "--binary", base, target, "--", *paths],
        capture_output=True,
        text=True,
    )
    if done.returncode != 0:
        raise SystemExit(done.stderr.strip() or "git diff failed")
    diff = done.stdout
    if not diff.strip():
        return
    with tempfile.NamedTemporaryFile("w", suffix=".patch", delete=False) as handle:
        handle.write(diff)
        patch_file = handle.name
    try:
        done = subprocess.run(
            ["git", "-C", str(repo), "apply", "--3way", "--whitespace=nowarn", patch_file],
            capture_output=True,
            text=True,
        )
        if done.returncode != 0:
            raise SystemExit(
                "upstream sync conflict while applying Candy changes:\n"
                + (done.stderr.strip() or done.stdout.strip())
            )
    finally:
        Path(patch_file).unlink(missing_ok=True)


def set_gradle_version(repo: Path, version: str) -> None:
    path = Path(repo) / "gradle.properties"
    text = path.read_text(encoding="utf-8")
    text = re.sub(r"(?m)^version\s*=.*$", f"version = {version}", text, count=1)
    path.write_text(text, encoding="utf-8")


def run_apply(
    repo: Path, config: dict, state: dict, target: str, version: str
) -> dict:
    base = state["base_tag"]
    packages = list(config["games"])
    assert_baseline(repo, config.get("fork_owned_baseline", []))

    candy_changed = changed_paths(repo, base, target, config["allowlist"])
    all_changed = changed_paths(repo, base, target, None)
    fork_owned = fork_owned_paths(
        repo, base, config["allowlist"], config.get("fork_owned_baseline", [])
    )
    reasons = guard_changes(candy_changed, fork_owned, config, all_changed=all_changed)
    if reasons:
        raise SystemExit("upstream sync blocked:\n  " + "\n  ".join(reasons))

    apply_paths = [
        path
        for path in candy_changed
        if path != COMPAT_PATH and path not in set(fork_owned)
    ]
    changed_set = set(all_changed)
    for path in config.get("build_files", []):
        if path in changed_set or any(
            item.startswith(path + "/") for item in all_changed
        ):
            apply_paths.append(path)
    if apply_paths:
        apply_patch(repo, base, target, apply_paths)

    compat_path = Path(repo) / COMPAT_PATH
    local = read_text(compat_path)
    upstream = git(repo, "show", f"{target}:{COMPAT_PATH}")
    # Compare against the pre-sync targets: after the replacement the local
    # file already matches upstream, which would hide the new game builds.
    new_versions = newer_targets(
        parse_targets(upstream), parse_targets(local), packages
    )
    replaced = replace_compat_blocks(local, upstream, packages)
    changed = sorted(apply_paths)
    if replaced != local:
        compat_path.write_text(replaced, encoding="utf-8")
        changed.append(COMPAT_PATH)

    problems = audit_options(repo, config)
    if problems:
        raise SystemExit(
            "custom patch options changed and need a human:\n  " + "\n  ".join(problems)
        )

    set_gradle_version(repo, version)

    write_notes(
        Path(repo) / NOTES_PATH,
        version=version,
        target_tag=target,
        changed=changed,
        new_versions=new_versions,
    )
    write_json(Path(repo) / STATE_PATH, state_after_sync(state, target, version))
    return {
        "action": "applied",
        "version": version,
        "target_tag": target,
        "changed_paths": changed,
        "new_versions": new_versions,
    }


def run_finalize(repo: Path) -> dict:
    state_file = Path(repo) / STATE_PATH
    state = load_json(state_file)
    pending = state.get("pending_version")
    if not pending:
        return {"action": "nothing", "reason": "no pending release"}
    published = published_version(repo)
    if release_key(published) < release_key(pending):
        raise SystemExit(
            f"release {pending} is not published yet "
            f"(patches-bundle.json is {published or 'missing'}); refusing to advance base_tag"
        )
    state = state_after_success(state)
    write_json(state_file, state)
    notes = Path(repo) / NOTES_PATH
    notes.unlink(missing_ok=True)
    return {"action": "finalized", "base_tag": state.get("base_tag")}


def run_retry_info(repo: Path) -> dict:
    state = load_json(Path(repo) / STATE_PATH)
    notes = Path(repo) / NOTES_PATH
    return {
        "action": "retry",
        "version": state.get("pending_version"),
        "target_tag": state.get("target_tag"),
        "attempts": state.get("attempts", 0),
        "notes": read_text(notes) if notes.is_file() else "",
    }


def run_record_attempt(repo: Path) -> dict:
    state_file = Path(repo) / STATE_PATH
    state = state_after_attempt(load_json(state_file))
    write_json(state_file, state)
    return {"action": "attempt", "attempts": state["attempts"]}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".")
    parser.add_argument("--config", default=str(CONFIG_PATH))
    sub = parser.add_subparsers(dest="command", required=True)

    check = sub.add_parser("check")
    check.add_argument("--json", action="store_true")

    apply_cmd = sub.add_parser("apply")
    apply_cmd.add_argument("--target", required=True)
    apply_cmd.add_argument("--version", required=True)

    sub.add_parser("finalize")
    sub.add_parser("retry-info")
    sub.add_parser("record-attempt")

    args = parser.parse_args(argv)
    repo = Path(args.repo)
    config = load_json(Path(args.config))
    state = load_json(repo / STATE_PATH)

    if args.command == "check":
        result = run_check(repo, config, state, published_version(repo))
    elif args.command == "apply":
        result = run_apply(repo, config, state, args.target, args.version)
    elif args.command == "finalize":
        result = run_finalize(repo)
    elif args.command == "record-attempt":
        result = run_record_attempt(repo)
    else:
        result = run_retry_info(repo)

    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
