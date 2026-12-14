# Upstream sync dry run and cron setup

- **Date:** 2026-12-14
- **Author:** DeepSeek V4.1
- **Version:** 1.104.0-candy-crush.1 (published live by this task; the Release workflow wrote its
  own release report)
- **Related:** `reports/2026-12-14-review-fixes-for-the-upstream-auto-sync-bot.md`,
  design `docs/superpowers/specs/2026-12-14-upstream-auto-sync-design.md`

## What changed

The dispatch-only sync workflow ran green for the first time, and the external cron that starts it
now exists. Two CI-only defects were fixed to get there, and `docs/AUTOMATION.md` records the live
cron configuration instead of setup instructions.

## Why

The bot had only ever been exercised locally. Three consecutive GitHub runs failed for reasons that
never appear on a phone (missing test dependencies, a hard-coded upstream repo slug), and the timer
still had to be created by hand. Both are now closed.

## Details

- `.github/scripts/test_app_updates.py` now resolves the release URL from `GITHUB_REPOSITORY` (then
  `REPO`, then the upstream default), the same resolution `replies.py` and `app_update.py` use. The
  test previously hard-coded `hxreborn/morphe-patches`, so it failed under CI where
  `GITHUB_REPOSITORY` is the fork. Verified passing with the variable unset, set to the fork, and set
  to upstream.
- `.github/workflows/upstream_sync.yml` installs `requests google-play-scraper` before
  `.github/scripts/test_app_updates.py`, which imports both.
- `docs/AUTOMATION.md` documents the live cron-job.org job: id `9076226`, folder `NitishKartik`,
  every Sunday 03:20 `Asia/Kolkata`, `POST` with `{"ref":"main","inputs":{"dry_run":false}}`;
  failure e-mail notifications are on. The PAT requirement now also accepts a classic `repo` token,
  because that is what the account uses and it dispatches successfully.
- External, not in the repository: cron-job.org job `9076226`
  (`Morphe Candy Patches - Weekly Upstream Sync`) was created through the cron-job.org API and is
  enabled; next execution 2026-12-20 03:20 IST.
- The first live sync published `v1.104.0-candy-crush.1` from upstream `v1.104.0`, then advanced
  `base_tag`; no manual step was needed after the dispatch.
- `tools/pin_old_releases.py` (with `tools/test_pin_old_releases.py`) freezes every superseded
  release at `legacy/<tag>/patches-bundle.json` and rewrites its notes to the pinned Add to Morphe
  link, so an old release keeps installing its own build. The sync's `finalize` job runs it after
  each successful release, and `v1.101.0-candy-crush.1` was pinned with it during this task.

## Verification

- Dry run [49239859964](https://github.com/NitishKartik/candy-crush-morphe-patches/actions/runs/49239859964)
  succeeded in 7m25s: plan `sync` (`v1.101.0` -> `v1.104.0`, version `1.104.0-candy-crush.1`),
  apply, unit tests (both suites), bundle build, bundle-version check, exact-target patch check,
  summary and artifact upload. Commit, push, release and finalize were skipped as
  `dry_run=true` intends.
- `git fetch` plus `python3 tools/upstream_sync.py check` reports `action: sync`, targets Saga
  `1.341.2.1`, Soda `1.332.6`, Blossom `100.235.1.0`, and `new_versions: {}`.
- The exact-target check reported `3 targets, 3 failed` as **warnings**: no mirror supplied those
  exact builds, and no new version was declared, so `app_updates.py --verify-targets` exited 0.
  This is the designed degradation; see the follow-ups.
- Cron path proved end to end: dispatching the workflow with the cron job's stored `Authorization`
  header and body returned `204` and created a run, so the timer needs no manual test.
- Live run
  [49241055374](https://github.com/NitishKartik/candy-crush-morphe-patches/actions/runs/49241055374),
  dispatched with that same token and body (`dry_run=false`), succeeded in 12m: sync 6m50s, release
  5m1s, finalize 8s. It pushed `ecc427b9c` (apply) and `daf2f7d66` (attempt record), published
  `v1.104.0-candy-crush.1` with asset `patches-1.104.0-candy-crush.1.mpp` (4,303,482 bytes, not a
  draft) via `1dc2c100a`, then advanced the state in `12045c590`.
- Post-run state on `main`: `.github/upstream-sync.json` is `{base_tag: v1.104.0, pending_version:
  null, target_tag: null, attempts: 0}`; `patches-bundle.json` is version
  `1.104.0-candy-crush.1` with the release `download_url`; `gradle.properties` and
  `patches-list.json` agree. A fresh `check` answers `action: nothing` ("base is up to date").
- The three Candy blocks in `AppCompatibilities.kt` carry Saga `1.341.2.1`, Soda `1.332.6` and
  Blossom `100.235.1.0`; the file did not change in the sync commit because those targets were
  already present, so upstream's `AppCompatibilities.kt` edit touched only non-Candy entries.
- `tools/test_upstream_sync.py` and `.github/scripts/test_app_updates.py` pass locally, and
  `README.md` already lists the supported builds with the Add to Morphe source button.

## Follow-ups

- The exact-target check has never patched a real APK on CI: the three declared builds were not
  served by any source the resolver consults, and Play downloads here go through Aurora's anonymous
  token, so there is no user credential to add. The check therefore warns instead of failing; the
  on-device tests in `reports/` remain the real build verification.
- The cron job authenticates with a classic `repo` PAT shared with the Telegram jobs. Replace it with
  a dedicated fine-grained PAT (`Actions: write` on this repo, 90-day expiry) when one exists; only
  the `Authorization` header changes.
- First unattended run is the next Sunday fire (2026-12-20 03:20 IST). The live path is already
  proven by the manual live run above, so a failure there would point at the timer, not the bot.
