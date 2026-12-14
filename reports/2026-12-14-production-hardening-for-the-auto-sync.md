# Production hardening for the auto-sync

- **Date:** 2026-12-14
- **Author:** DeepSeek V4.1
- **Version:** 1.104.0-candy-crush.1
- **Related:** `reports/2026-12-14-upstream-sync-dry-run-and-cron-setup.md`,
  design `docs/superpowers/specs/2026-12-14-upstream-auto-sync-design.md`

## What changed

Moved the sync from "works" to "operable without the author present": protected `main`, a second
trigger, verifiable release artifacts, dependency updates, and written recovery steps.

## Why

The bot is the only writer to `main`. A single timer, unsigned downloads and no runbook are the
usual ways a small pipeline becomes a liability, especially when the owner is travelling.

## Details

- **Branch protection (external, via API).** Ruleset `29459668` `protect-main` on `refs/heads/main`
  now blocks branch deletion and force-pushes and allows the bot's normal commits. It deliberately
  does not require pull requests, because the sync and Release workflows push directly.
- **Repository security (external, via API).** Dependabot alerts enabled; secret scanning and push
  protection were already on for the public repo. `gh api` refuses to enable validity checks and
  non-provider patterns here, so they stay disabled.
- **Fallback trigger.** `upstream_sync.yml` now also has
  `schedule: cron: "30 21 * * 2"` (Wednesday 03:00 IST). cron-job.org stays the primary Sunday
  trigger. Both enter the same state machine, so the fallback cannot double-publish: the second one
  finds `base_tag` advanced and answers "nothing". All `inputs.dry_run == false` conditions became
  `inputs.dry_run != true`, because a `schedule` event has no inputs and `null == false` would have
  silently skipped the commit and release steps.
- **Release integrity.** `release.yml` writes `patches-<version>.mpp.sha256`, publishes it next to
  the bundle, appends the `sha256sum -c` line to the notes, and uploads it with the artifacts. The
  existing `v1.104.0-candy-crush.1` release got its checksum asset and notes line by hand.
- **Dependencies.** `.github/dependabot.yml` keeps the workflow actions current weekly.
- **Operability.** `docs/RUNBOOK.md` covers every failure mode (manual merge, tests, build, release,
  finalize, expired cron token, bad release, monthly health check); `SECURITY.md` states who can
  write `main`, the token model and rotation. `README.md` gained Upstream sync, release and license
  badges plus the checksum note, outside the generated markers so the release regeneration keeps
  them. `AGENTS.md`, `docs/AUTOMATION.md` and `docs/UPSTREAM.md` describe the fallback and the
  runbook.

## Verification

- `yaml.safe_load` parses `upstream_sync.yml`, `release.yml` and `dependabot.yml`; the sync triggers
  are `workflow_dispatch` and `schedule`, and both gated steps now read `inputs.dry_run != true`.
- Ruleset read back as `protect-main active [deletion, non_fast_forward]` on `refs/heads/main`.
- `v1.104.0-candy-crush.1` now has `patches-1.104.0-candy-crush.1.mpp.sha256`; the hash
  `cf44820b575428129aa6ac3c117878909fb533a1b86ee7952d9caeebdfe70d2e` was computed from the
  downloaded asset (4,303,482 bytes) and the release notes carry the verification line.
- `python3 tools/test_pin_old_releases.py` and `python3 tools/test_upstream_sync.py` pass.
- The timer authenticates with a **dedicated fine-grained PAT** (`Actions: Read and write`, this repo
  only): dispatch with it returned `204`, run `49264252862` finished green (plan step success,
  release and finalize correctly skipped), and `tools/setup_cron.py` wrote it into job `9076226`.
  The job reads back enabled, Sunday 03:20 IST, e-mail on failure, `dry_run: false`; the local copy
  was overwritten and deleted, and no token value exists in the repository.
- The first replacement token had no expiry (allowed for personal fine-grained tokens, but it cannot
  be changed later). It was superseded the same day by `candy-sync-cron-90d` with a **90-day
  expiry**, which dispatches (`204`), powered run `49266760593` (green), and is the only token in
  job `9076226` (verified by hash). Rotate it by about **2027-03-14**; the previous token must be
  deleted in GitHub settings so no unexpiring token remains.

## Follow-ups

- The exact-target check remains advisory: no mirror serves the declared builds once they are a few
  days old, and the Play path uses Aurora's anonymous token. On-device tests stay the real proof.
- The cron job still uses the shared classic `repo` PAT; a dedicated fine-grained token
  (`Actions: write`, 90-day expiry) only needs the `Authorization` header replaced.
- A GitHub App would remove the PAT entirely, but app creation and private-key storage need a
  person at the console.
