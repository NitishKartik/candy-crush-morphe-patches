# Automation

Two workflows matter for day-to-day work. The rest are optional GitHub housekeeping inherited from
upstream; they are safe to ignore or delete.

## Required

| Workflow | File | Trigger | What it does |
|---|---|---|---|
| **Build** | `.github/workflows/build_pull_request.yml` | push or PR to `main`, or manual | Runs the tests, builds the `.mpp`, verifies its version, uploads the bundle as an artifact. |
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

`.github/workflows/upstream_sync.yml` is dispatch-only. An external cron calls it every 7 days.
This lets the phone or a machine without the Android SDK keep the fork in step with upstream.

```http
POST https://api.github.com/repos/NitishKartik/candy-crush-morphe-patches/actions/workflows/upstream_sync.yml/dispatches
Authorization: Bearer <fine-grained PAT>
Accept: application/vnd.github+json
Content-Type: application/json

{"ref":"main","inputs":{"dry_run":"false"}}
```

Token requirements:

- fine-grained, scoped to `NitishKartik/candy-crush-morphe-patches` only;
- permission **Actions: write**;
- an expiry (for example 90 days) that you rotate in cron-job.org;
- stored only in cron-job.org, never in the repository.

cron-job.org setup:

1. Create a job with the URL above.
2. Method `POST`, add the three headers with the PAT, and the JSON body above.
3. Schedule every 7 days (for example Monday 04:00 UTC).
4. Run it once manually and read the Actions run before trusting the schedule.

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
