#!/usr/bin/env python3
"""Create a pinned legacy bundle so an old release can still be added to Morphe.

Morphe adds a repository source from <repo>/main/patches-bundle.json, which always
means the latest release. A bundle under legacy/<version>/ lets an old release keep
its own Add to Morphe button without ever updating past that version.

Usage:
    python3 tools/new_legacy.py 1.87.0-candy-crush.2
    python3 tools/new_legacy.py 1.87.0-candy-crush.2 --url https://... --description "..."

Then commit and push:
    git add legacy && git commit -m "feat: pin legacy bundle <version>" && git push
"""

from __future__ import annotations

import argparse
import datetime
import json
import pathlib
import subprocess
import sys


def repo_name() -> str:
    result = subprocess.run(
        ["gh", "repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner"],
        text=True, capture_output=True,
    )
    if result.returncode != 0:
        raise SystemExit(result.stderr.strip() or "could not read the repository name")
    return result.stdout.strip()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("version", help="release tag without v, e.g. 1.87.0-candy-crush.2")
    parser.add_argument("--url", help="direct .mpp download URL (defaults to the release asset)")
    parser.add_argument("--description", default=None, help="human readable description")
    parser.add_argument("--created-at", default=None, help="ISO timestamp (defaults to now)")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    repo = repo_name()

    url = args.url or (
        f"https://github.com/{repo}/releases/download/"
        f"v{args.version}/patches-{args.version}.mpp"
    )
    created_at = args.created_at or datetime.datetime.now(
        datetime.timezone.utc
    ).strftime("%Y-%m-%dT%H:%M:%S")

    bundle = {
        "created_at": created_at,
        "description": args.description or (
            f"Pinned legacy build {args.version}. Install this only if you need that version."
        ),
        "download_url": url,
        "signature_download_url": "",
        "version": args.version,
    }

    path = pathlib.Path("legacy") / args.version / "patches-bundle.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(bundle, indent=2) + "\n", encoding="utf-8")

    print(f"Created {path}")
    print("Pinned Add to Morphe link:")
    print(
        "  https://morphe.software/add-source?github="
        f"{repo}/tree/main/legacy/{args.version}"
        f"&name=Candy%20Crush%20{args.version}"
    )
    print("\nNext:")
    print(f"  git add legacy && git commit -m 'feat: pin legacy bundle {args.version}' && git push")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
