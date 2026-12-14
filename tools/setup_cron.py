#!/usr/bin/env python3
"""Create or refresh the cron-job.org job that starts the upstream sync.

The job only dispatches a workflow; the token is stored in cron-job.org, never in this
repository. Running this again with a new token is the supported rotation path.

Environment:
    CRONJOB_API_KEY    cron-job.org REST API key
    GH_DISPATCH_TOKEN  GitHub PAT that may dispatch workflows on this repo

Usage:
    CRONJOB_API_KEY=... GH_DISPATCH_TOKEN=... python3 tools/setup_cron.py
    CRONJOB_API_KEY=... GH_DISPATCH_TOKEN=... python3 tools/setup_cron.py --dry-run
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

API = "https://api.cron-job.org"
DEFAULT_JOB_ID = 9076226
TIMEZONE = "Asia/Kolkata"


def repo_slug() -> str:
    result = subprocess.run(
        ["gh", "repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner"],
        text=True, capture_output=True,
    )
    if result.returncode == 0 and result.stdout.strip():
        return result.stdout.strip()
    return "NitishKartik/candy-crush-morphe-patches"


def call(method: str, path: str, api_key: str, payload: dict | None = None) -> dict:
    data = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(
        f"{API}{path}", data=data, method=method,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read()
            return json.loads(body) if body else {}
    except urllib.error.HTTPError as error:
        raise SystemExit(f"{method} {path} failed: {error.code} {error.read().decode()[:300]}")


def job_payload(repo: str, token: str, weekday: int, hour: int, minute: int) -> dict:
    return {
        "title": "Morphe Candy Patches - Weekly Upstream Sync",
        "url": f"https://api.github.com/repos/{repo}/actions/workflows/upstream_sync.yml/dispatches",
        "enabled": True,
        "saveResponses": True,
        "type": 0,
        "requestTimeout": 30,
        "redirectSuccess": False,
        "schedule": {
            "timezone": TIMEZONE,
            "expiresAt": 0,
            "hours": [hour],
            "minutes": [minute],
            "mdays": [-1],
            "wdays": [weekday],
            "months": [-1],
        },
        "requestMethod": 1,
        "extendedData": {
            "headers": {
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "Content-Type": "application/json",
            },
            "body": json.dumps({"ref": "main", "inputs": {"dry_run": False}}),
        },
        "notification": {
            "onFailure": True, "onFailureCount": 1, "onSuccess": False,
            "onDisable": True, "onSslCertExpiry": False, "onSslCertExpirySeconds": 604800,
            "mode": 1, "selectedChannels": [],
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", default=None, help="owner/name (defaults to the gh repository)")
    parser.add_argument("--job-id", type=int, default=DEFAULT_JOB_ID)
    parser.add_argument("--weekday", type=int, default=0, help="0 = Sunday")
    parser.add_argument("--hour", type=int, default=3)
    parser.add_argument("--minute", type=int, default=20)
    parser.add_argument("--dry-run", action="store_true", help="print the payload and stop")
    args = parser.parse_args()

    api_key = os.environ.get("CRONJOB_API_KEY", "").strip()
    token = os.environ.get("GH_DISPATCH_TOKEN", "").strip()
    if args.dry_run and not token:
        token = "<GH_DISPATCH_TOKEN>"
    if not api_key or not token:
        raise SystemExit("set CRONJOB_API_KEY and GH_DISPATCH_TOKEN")

    repo = args.repo or repo_slug()
    payload = {"job": job_payload(repo, token, args.weekday, args.hour, args.minute)}

    if args.dry_run:
        shown = json.loads(json.dumps(payload))
        shown["job"]["extendedData"]["headers"]["Authorization"] = "Bearer <redacted>"
        print(json.dumps(shown, indent=2))
        return 0

    known = True
    try:
        call("GET", f"/jobs/{args.job_id}", api_key)
    except SystemExit:
        known = False

    if known:
        call("PATCH", f"/jobs/{args.job_id}", api_key, payload)
        action = "updated"
    else:
        created = call("PUT", "/jobs", api_key, payload)
        action = f"created id {created.get('jobId')}"

    job = call("GET", f"/jobs/{args.job_id if known else created.get('jobId')}", api_key).get("jobDetails", {})
    print(f"{action}: {job.get('title')}")
    print(f"  url: {job.get('url')}")
    print(f"  enabled: {job.get('enabled')}")
    print(f"  schedule: {json.dumps(job.get('schedule'))}")
    print(f"  next run (epoch): {job.get('nextExecution')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
