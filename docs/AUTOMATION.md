# Automation

Two workflows matter for day-to-day work. The rest are optional GitHub housekeeping inherited from
upstream; they are safe to ignore or delete.

## Required

| Workflow | File | Trigger | What it does |
|---|---|---|---|
| **Build** | `.github/workflows/build_pull_request.yml` | push or PR to `main`, or manual | Runs the tests, builds the `.mpp`, verifies its version, uploads the bundle as an artifact. Skips Markdown-only pushes and retries transient dependency-download failures. |
| **Release** | `.github/workflows/release.yml` | manual only | Runs the same build, regenerates metadata, writes the automatic work report, commits everything to `main`, and publishes the GitHub release. |
| **Upstream sync** | `.github/workflows/upstream_sync.yml` | external cron (7 days), or manual | Mirrors Candy Crush changes from upstream, verifies them, pushes to `main`, and calls **Release**. Stops on conflicts. |

Both build on GitHub's runners, so a phone or a machine without an Android SDK can still produce a
release. Start them from the Actions tab or with the scripts below.

## Scripts

| Script | Use |
|---|---|
| `tools/release.py <version>` | Start **Release** and watch it. `--dry-run` builds without publishing. |
| `tools/new_legacy.py <version>` | Create a frozen `legacy/<version>/patches-bundle.json` so an old release keeps its pinned Add to Morphe button. |
| `tools/new_report.py "<title>"` | Start a manual work report for non-release work. |
| `tools/auto_report.py --version <version>` | Write the automatic release report; the Release workflow runs it. |

Both need `git` and an authenticated `gh`. See [RELEASING.md](RELEASING.md).

## Optional, inherited from upstream

These exist because this repository started as a fork of hxreborn's patches. They are not needed to
build, test or release the bundle.

| Workflow | Purpose | Notes |
|---|---|---|
| `labels.yml` | Applies labels from `.github/labels.json` and triages issues. | Tolerates the missing `app-requests` discussion category. |
| `issue_triage.yml` | Previews and triages app-request issues and discussions. | Manual-only: it assumes the upstream `app-requests` discussion category, and Issues/Discussions are disabled here. |
| `issue_review.yml`, `issue_comments.yml` | Automated replies and issue review. | Inert without matching issues. |
| `stale.yml` | Closes stale issues and discussions. | Manual-only: the sweep needs the upstream discussion categories, and Issues/Discussions are disabled here. |
| `open_pull_request.yml` | Opens a PR when `dev` is pushed. | Never runs: this fork has no `dev` branch. |
| `app_updates.yml` | Manual upstream version check (**no schedule**). | Run it from Actions when you want to see whether Saga, Soda or Blossom has a newer version. Reports to the run summary and artifact; it does not open issues or PRs because this fork has Issues disabled and no `dev` branch. |
| `.releaserc`, `package.json` | semantic-release setup. | Unused. Releases use `release.yml` instead. |

If you want a minimal copy, keep only `build_pull_request.yml`, `release.yml`, `tools/`, `legacy/`
and `docs/`.

## Automated upstream sync

`.github/workflows/upstream_sync.yml` has two independent triggers:

- `workflow_dispatch`, called by cron-job.org every 7 days (primary);
- a GitHub `schedule` on Wednesday 03:00 IST (`cron: "30 21 * * 2"`), the fallback when the
  external timer fails. With nothing to do it stops after the plan step in about a minute.

Both start the same state machine, so the fallback can never double-publish: the second one finds
`base_tag` already advanced and answers "nothing". This lets the phone or a machine without the
Android SDK keep the fork in step with upstream. Failures are handled in [RUNBOOK.md](RUNBOOK.md).

```http
POST https://api.github.com/repos/NitishKartik/candy-crush-morphe-patches/actions/workflows/upstream_sync.yml/dispatches
Authorization: Bearer <fine-grained PAT>
Accept: application/vnd.github+json
Content-Type: application/json

{"ref":"main","inputs":{"dry_run":false}}
```

Token requirements:

- a **dedicated fine-grained PAT** scoped to `NitishKartik/candy-crush-morphe-patches` only with
  **Actions: Read and write** (this is what the live job uses; a classic PAT with `repo` also works);
- an expiry when you can (fine-grained: 30-90 days), otherwise a rotation date;
- stored only in cron-job.org, never in the repository.

**Rotation.** The live token is the dedicated `candy-sync-cron-90d` fine-grained token, created
2026-12-14 with a 90-day expiry, so replace it by about **2027-03-14** (the exact date is on the
token's settings page). It is scoped to this one public repository with Actions access only, so a
leak allows starting or cancelling CI runs, not reading private code, pushing, or publishing.

Rotation steps:

1. Generate a token at
   <https://github.com/settings/personal-access-tokens/new?name=candy-sync-cron-90d&expires_in=90&actions=write>
   with **Only select repositories** -> this repo.
2. `CRONJOB_API_KEY=... GH_DISPATCH_TOKEN=... python3 tools/setup_cron.py` (or edit the job's
   `Authorization` header in the console).
3. Confirm a dispatch returns `204` and a run appears, then **delete the previous token** so no
   unexpiring token is left behind.

If a token is ever created without an expiry, it still works — expiration cannot be added later,
only replaced — and it should then be rotated at least yearly.

A read-only Actions permission fails the dispatch with
`403 Resource not accessible by personal access token`; the response header
`x-accepted-github-permissions: actions=write` names the missing level. Changing the dropdown on an
existing fine-grained token takes effect immediately and does not change the token value.

The live job (created 2026-12-14 through the cron-job.org API):

| Field | Value |
|---|---|
| Title | `Morphe Candy Patches - Weekly Upstream Sync` |
| cron-job.org job id | `9076226` (folder `NitishKartik`) |
| Method / body | `POST`, JSON body above |
| Headers | `Authorization: Bearer <PAT>`, `Accept: application/vnd.github+json`, `Content-Type: application/json` |
| Schedule | every Sunday at 03:20 `Asia/Kolkata` (`wdays: [0]`, `hours: [3]`, `minutes: [20]`) |
| Timeout | 30 s (only the dispatch call; the build runs on GitHub, up to 120 min) |
| Notifications | cron-job.org e-mail on failure |

The whole job is reproducible with one command, which is also the rotation path (it creates the job
when missing and updates it in place otherwise):

```bash
CRONJOB_API_KEY=... GH_DISPATCH_TOKEN=... python3 tools/setup_cron.py
```

`--dry-run` prints the payload with the token redacted; `--weekday/--hour/--minute` move the
schedule. After rotating the PAT, run it once and use the job's test run to confirm a new Upstream
sync run appears under Actions. Editing job `9076226` by hand in
<https://console.cron-job.org/jobs> does the same thing.

The workflow uses the automatic `GITHUB_TOKEN` for git, building and releasing; the PAT is only
needed to start the run from outside GitHub. It mirrors Candy Crush changes, stops on conflicts,
and publishes through `release.yml`. See [UPSTREAM.md](UPSTREAM.md) for the exact rules.

## Secrets and permissions

`GITHUB_TOKEN` is provided automatically. The **Release** workflow needs `contents: write`, which is
declared in the file. No personal token is stored in the repository; `tools/release.py` uses the
local `gh` login.

The build reads Morphe libraries from GitHub Packages, so it needs a token with `read:packages`.
The workflow already passes `secrets.GITHUB_TOKEN`.

## Scheduled jobs

Only `labels.yml` has an in-repository schedule. It cannot publish a release, and a missed or failed
scheduled run never affects a release.

The upstream sync is scheduled **outside** GitHub by cron-job.org (see above). It is the only job
that can push to `main` or publish a release without a person; it still runs every gate before it
does.

`app_updates.yml`, `issue_triage.yml` and `stale.yml` are manual-only on purpose: their upstream
automation needs GitHub Issues/Discussions (disabled in this fork) and the `app-requests` discussion
category or a `dev` branch (neither exists here). Their manual runs are still available for reference.
