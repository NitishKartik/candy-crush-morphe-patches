#!/usr/bin/env python3
"""Give every superseded release its own pinned Add to Morphe button.

Morphe resolves a repository source to ``main/patches-bundle.json``, which is always the
newest release. A release that is no longer the newest therefore needs a frozen bundle at
``legacy/<tag>/patches-bundle.json`` and a pinned link in its notes, or its button quietly
installs something newer than the notes describe.

The upstream sync calls this after a successful release; it is safe to run any time and does
nothing to releases that are already pinned.

Usage:
    python3 tools/pin_old_releases.py
    python3 tools/pin_old_releases.py --dry-run
"""

from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
PINNED_SENTENCE = (
    "This button adds the pinned {version} build from this release, not the latest patches. "
    "If Morphe says the source already exists, delete the latest Candy Crush source first, "
    "then add this one."
)


def gh(*args: str) -> str:
    result = subprocess.run(["gh", *args], text=True, capture_output=True)
    if result.returncode != 0:
        raise SystemExit(f"gh {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout


def release_version(tag: str) -> str:
    return tag[1:] if tag.startswith("v") else tag


def pinned_body(body: str, repo: str, version: str) -> str:
    """Return the notes with a legacy link and pinned wording. Idempotent."""
    if "/tree/main/legacy/" in body:
        return body

    plain = f"github={repo}"
    pinned = f"github={repo}/tree/main/legacy/v{version}"
    if pinned in body or plain not in body:
        return body

    lines = body.splitlines()
    link_at = next((i for i, line in enumerate(lines) if "morphe.software/add-source" in line), None)
    if link_at is None:
        return body

    lines[link_at] = lines[link_at].replace(plain, pinned)
    lines[link_at] = lines[link_at].replace("[**Add to Morphe**]", "[**Add to Morphe (pinned)**]")

    sentence = PINNED_SENTENCE.format(version=version)
    after = link_at + 1
    while after < len(lines) and not lines[after].strip():
        after += 1
    if after < len(lines) and lines[after].startswith("This button adds the latest release"):
        lines[after] = sentence
    else:
        lines[link_at + 1:link_at + 1] = ["", sentence]

    return "\n".join(lines).rstrip("\n") + "\n"


def legacy_bundle(version: str, asset_url: str, published_at: str, description: str) -> dict:
    return {
        "created_at": (published_at or "").replace("Z", ""),
        "description": description,
        "download_url": asset_url,
        "signature_download_url": "",
        "version": version,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dry-run", action="store_true", help="print what would change")
    parser.add_argument("--repo", help="owner/name (defaults to the current gh repository)")
    args = parser.parse_args()

    repo = args.repo or gh("repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner").strip()
    releases = json.loads(gh("api", f"repos/{repo}/releases?per_page=100"))
    releases = [r for r in releases if not r.get("draft")]
    if len(releases) < 2:
        print("only one release; nothing to pin")
        return 0

    pinned = 0
    for release in releases[1:]:
        tag = release["tag_name"]
        version = release_version(tag)
        target = ROOT / "legacy" / tag / "patches-bundle.json"
        asset = next((a for a in release.get("assets", []) if a["name"].endswith(".mpp")), None)
        body = release.get("body") or ""

        if not target.exists():
            if asset is None:
                print(f"skip {tag}: no .mpp asset")
                continue
            bundle = legacy_bundle(
                version,
                asset["browser_download_url"],
                release.get("published_at") or release.get("created_at") or "",
                f"Pinned legacy build {version}. Install this only if you need that version.",
            )
            if args.dry_run:
                print(f"would pin {tag} -> {target.relative_to(ROOT)}")
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(json.dumps(bundle, indent=2) + "\n", encoding="utf-8")
                print(f"pinned {tag} -> {target.relative_to(ROOT)}")
            pinned += 1

        updated = pinned_body(body, repo, version)
        if updated != body:
            if args.dry_run:
                print(f"would rewrite the notes of {tag}")
            else:
                with subprocess.Popen(
                    ["gh", "release", "edit", tag, "--notes-file", "-"],
                    stdin=subprocess.PIPE, text=True,
                ) as proc:
                    proc.communicate(updated)
                    if proc.returncode != 0:
                        raise SystemExit(f"gh release edit {tag} failed")
                print(f"rewrote the notes of {tag}")

    if pinned == 0:
        print("no unpinned old releases")
    return 0


if __name__ == "__main__":
    sys.exit(main())
