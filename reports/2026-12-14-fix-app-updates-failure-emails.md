# Fix App updates failure emails

- **Date:** 2026-12-14
- **Author:** OpenCode (DeepSeek V4.1 Flash Free)
- **Version:** no bundle change (workflow only)
- **Related:** failed run `49151019953` (commit `ae7068ee7`)

## What changed

The inherited automation that targets Issues/Discussions is now manual-only. `App updates` lost its
weekly schedule and its issue-sync/draft bump-PR steps; `Close stale issues` and `Triage issues` lost
their schedules. All three still run the version check or preview logic when dispatched by hand.

## Why

The weekly `App updates` run failed and sent a failure email. Root cause: this repository has
**GitHub Issues disabled**, but `app_updates.py --issues` runs `gh issue list`, which exits 1 with
`the 'NitishKartik/candy-crush-morphe-patches' repository has disabled issues`. The next job
(`bump_prs.py`) could not have worked either: it fetches `origin/dev`, a branch this fork does not have.

The same root cause produced more failure emails: `stale.yml` ran hourly and daily and failed with
`Could not resolve to a DiscussionCategory with the slug app-requests`, and `issue_triage.yml` failed
daily for the same missing category. This repository has both `has_issues` and `has_discussions` set
to false.

The maintainer chose to disable the weekly schedule rather than enable Issues or port PR bumping.

## Details

- Files touched:
  - `.github/workflows/app_updates.yml` — removed the `schedule` trigger, the `--issues` flag,
    `issues: write`, and the `bump-prs` job; manual-only and detection-only
  - `.github/workflows/stale.yml` — removed the hourly and daily `schedule` triggers; manual-only
  - `.github/workflows/issue_triage.yml` — removed the daily `schedule` trigger; issue/discussion
    events and manual dispatch remain
  - `docs/AUTOMATION.md` — documents the manual-only workflows and why
  - GitHub Actions setting — disabled the orphaned `Verify candy build` workflow (its
    `.github/workflows/verify-candy.yml` is no longer on `main`)
  - `reports/2026-12-14-fix-app-updates-failure-emails.md` — this report
- Behaviour changes:
  - No more scheduled `App updates`, stale sweep or triage runs, and no more failure emails from them.
  - Running `App updates` manually still checks Saga/Soda/Blossom versions and writes
    `app-updates.md` / `app-updates.json` to the summary and artifact.
- Generated files regenerated: none.

## Verification

YAML parses and the trigger/job list is as intended:

```bash
python3 -c "import yaml; d=yaml.safe_load(open('.github/workflows/app_updates.yml')); print(list(d[True]), list(d['jobs']))"
# ['workflow_dispatch'] ['week', 'check']
```

The original failures were reproduced locally:

```bash
gh issue list --label app-update --state all --limit 5
# the 'NitishKartik/candy-crush-morphe-patches' repository has disabled issues
gh api repos/NitishKartik/candy-crush-morphe-patches -q '{issues: .has_issues, discussions: .has_discussions}'
# {"discussions":false,"issues":false}
```

A manual `App updates` dispatch of the fixed workflow passed in 3m57s (run `49152587922`) and found
Soda `1.333.1`, Saga `1.342.2.4` and Blossom `100.236.1.0`, with `3 apps, 0 with no source answering`.

A full audit of the Actions workflows confirmed that after the changes only `labels.yml` keeps a
schedule; it runs daily and succeeds. `Verify candy build` was disabled because its workflow file is
gone from `main`, and the remaining workflows are event-driven on Issues/Discussions (which stay
inert while those features are off) or are the manual `Build`/`Release` entries.

Build run `49153279764` for the workflow commit passed.

- [x] Build workflow passed (workflow-only change, run green)
- [ ] Release dry run passed
- [ ] Device test on <game> <version>
- [x] Not tested, reason: no bundle or patch code changed; the affected workflows were validated by
      YAML parsing and the manual `App updates` dispatch above.

## Breaking changes / migration

None for users. Contributors can still run the version check from Actions → **App updates** →
**Run workflow**.

## Follow-ups

The schedules are removed, so the next scheduled slots no longer run. If Issues/Discussions are ever
enabled on the repository, the upstream workflows can be restored by re-adding their `schedule`
blocks. Until then, use Actions → **App updates** → **Run workflow** when you want a version check.
