# Fix App updates failure emails

- **Date:** 2026-12-14
- **Author:** OpenCode (DeepSeek V4.1 Flash Free)
- **Version:** no bundle change (workflow only)
- **Related:** failed run `49151019953` (commit `ae7068ee7`)

## What changed

The inherited `App updates` workflow no longer runs on a weekly schedule and no longer calls the
upstream issue sync or draft bump-PR job. It is manual-only (`workflow_dispatch`) and reports detected
upstream versions to the Actions run summary and the `app-updates` artifact.

## Why

The weekly run failed and sent a failure email. Root cause: this repository has **GitHub Issues
disabled**, but `app_updates.py --issues` runs `gh issue list`, which exits 1 with
`the 'NitishKartik/candy-crush-morphe-patches' repository has disabled issues`. The next job
(`bump_prs.py`) could not have worked either: it fetches `origin/dev`, a branch this fork does not have.

The maintainer chose to disable the weekly schedule rather than enable Issues or port PR bumping.

## Details

- Files touched:
  - `.github/workflows/app_updates.yml` — removed the `schedule` trigger, the `--issues` flag,
    `issues: write`, and the `bump-prs` job; it is now manual-only and detection-only
  - `docs/AUTOMATION.md` — documents the manual-only workflow and why
  - `reports/2026-12-14-fix-app-updates-failure-emails.md` — this report
- Behaviour changes:
  - No more weekly `App updates` runs and no more failure emails from them.
  - Running the workflow manually still checks Saga/Soda/Blossom versions and writes
    `app-updates.md` / `app-updates.json` to the summary and artifact.
- Generated files regenerated: none.

## Verification

YAML parses and the trigger/job list is as intended:

```bash
python3 -c "import yaml; d=yaml.safe_load(open('.github/workflows/app_updates.yml')); print(list(d[True]), list(d['jobs']))"
# ['workflow_dispatch'] ['week', 'check']
```

The original failure was reproduced locally:

```bash
gh issue list --label app-update --state all --limit 5
# the 'NitishKartik/candy-crush-morphe-patches' repository has disabled issues
```

- [ ] Build workflow passed (no source/build change)
- [ ] Release dry run passed
- [ ] Device test on <game> <version>
- [x] Not tested, reason: manual `App updates` dispatch is triggered after the push and watched; its
      result is recorded in the follow-up below.

## Breaking changes / migration

None for users. Contributors can still run the version check from Actions → **App updates** →
**Run workflow**.

## Follow-ups

Watch the manual dispatch after pushing to confirm the run finishes green and the summary lists the
current candidates (at the time of the failure: Soda `1.333.1`, Saga `1.342.2.4`, Blossom
`100.236.1.0`).
