# Automated upstream Candy Crush sync bot

- **Date:** 2026-12-14
- **Author:** DeepSeek V4.1
- **Version:** 1.101.0-candy-crush.1 (no release in this task)
- **Related:** design `docs/superpowers/specs/2026-12-14-upstream-auto-sync-design.md`,
  plan `docs/superpowers/plans/2026-12-14-upstream-auto-sync.md`

## What changed

Added a dispatch-only workflow, `.github/workflows/upstream_sync.yml`, that mirrors Candy
Crush–related changes from [hxreborn/morphe-patches](https://github.com/hxreborn/morphe-patches)
and publishes a fork release automatically. An external cron (`cron-job.org`) starts it every
7 days. It refuses to merge fork-owned files or shared helpers the Candy patches import, and it
never pushes or releases unless the tests, build and exact-build patch check pass.

## Why

The fork only changed when a person noticed upstream had moved and did the rebase by hand. The
request was to keep it current automatically on a weekly schedule, while keeping the three
configurable options and the Candy-only scope.

## Details

- New files:
  - `.github/workflows/upstream_sync.yml` — plan, apply, gates, push, call Release, finalize.
  - `tools/upstream_sync.py` — tag detection, allowlist, guards, compat replacement, option
    audit, versioning, pending-release state machine, CLI.
  - `tools/upstream_sync.json` — upstream repo, games, allowlist, fork-owned baseline, shared
    helper guard, build files, custom option anchors.
  - `tools/test_upstream_sync.py` — 37 unit tests.
  - `.github/upstream-sync.json` — `base_tag`, `pending_version`, `target_tag`, `attempts`.
- Changed files:
  - `.github/workflows/release.yml` — added `workflow_call`, checks out `main`, and uses
    `.github/upstream-sync-notes.md` when the `notes` input is empty.
  - `.github/scripts/app_updates.py` — added `--verify-targets` to patch-check an exact
    `{package: version}` set; the existing store-readiness path is untouched.
  - `docs/UPSTREAM.md`, `docs/AUTOMATION.md`, `AGENTS.md`, `README.md` — document the bot,
    the external cron request, and the PAT requirements.
- Behaviour changes: any passing sync commits to `main` and publishes without a device test.
  A failed release is retried on the next run (max 3 attempts) using the committed pending
  version and notes.
- Upstream files applied from `v1.101.0` to `v1.104.0` in the verified dry run:
  - `patches/src/main/kotlin/app/morphe/patches/candycrushsaga/ads/HideAdsPatch.kt`
  - `build.gradle.kts`, `patches/build.gradle.kts`, `settings.gradle.kts`,
    `gradle/libs.versions.toml`, `spotless/*` (patcher 2.8.2→2.9.0, patches plugin 2.1.2→2.2.0,
    spotless 8.12.0)
- Generated files: none in this task (the first real sync will regenerate them on release).

## Verification

Ran the real sync against upstream `v1.101.0..v1.104.0` in an isolated `git worktree`:

```bash
python3 tools/upstream_sync.py --repo . apply --target v1.104.0 --version 1.104.0-candy-crush.1
```

Result:

- action `applied`, version `1.104.0-candy-crush.1`;
- `HideAdsPatch.kt` changed only the expected instruction;
- `AppCompatibilities.kt` had no diff (upstream targets match the fork);
- the three custom option patches, the extension Java, `modifiers.cpp` and both
  `libccsmodifiers.so` were untouched;
- branding in `patches/build.gradle.kts` stayed `Candy Crush patches` / `NitishKartik`;
- `spotless/` support files were created so the new build block resolves;
- state and notes were written with `base_tag` still at `v1.101.0`.

Tests:

```bash
python3 tools/test_upstream_sync.py          # 37 tests OK
python3 .github/scripts/test_app_updates.py  # exact-target verification passes
python3 -m py_compile tools/upstream_sync.py .github/scripts/app_updates.py
```

- [ ] Build workflow passed — not run yet; requires the GitHub runner (no Android SDK here).
- [ ] Release dry run passed — not run yet; see the next step.
- [ ] Device test on Candy Crush Saga — not done; no bundle was published.
- [x] Not tested on device; the first `upstream_sync.yml` dispatch with `dry_run=true` is the
  next check, followed by one live run.

## Next steps

1. Push these commits and run **Upstream sync** with `dry_run=true`; read the run summary.
2. Create a fine-grained PAT (this repo only, **Actions: write**, 90-day expiry) and add it to
   `cron-job.org` with the request in `docs/AUTOMATION.md`.
3. Run it once live and watch the release/retry path.

## Breaking changes / migration

None for users. Maintainers must know that:

- editing the three custom option patches or the guarded native files is still allowed, but an
  upstream change to those same files stops the bot for a manual merge;
- an upstream change to an imported shared helper (analytics, androidauto, manifest, smali,
  `Availability.kt`, `BinaryFiles.kt`) also stops the bot by design.
