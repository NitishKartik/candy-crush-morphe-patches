# Review fixes for the upstream auto-sync bot

- **Date:** 2026-12-14
- **Author:** DeepSeek V4.1
- **Version:** 1.101.0-candy-crush.1 (no release in this task)
- **Related:** `reports/2026-12-14-automated-upstream-candy-crush-sync-bot.md`,
  design `docs/superpowers/specs/2026-12-14-upstream-auto-sync-design.md`

## What changed

A fresh-context review of the new automation found two defects that would have stopped it on its
first or second run, plus several ways it could publish or stall without proof. This report records
the fixes in `b736411b3`. The design doc now carries an "Implementation revisions" section for the
deliberate deviations from the original design.

## Why

The bot is the only thing that pushes to `main` without a person, so "it passes the tests" was not
enough; the workflow semantics and the state machine needed an independent audit.

## Details

- `.github/workflows/upstream_sync.yml`
  - Build step now receives `GITHUB_TOKEN`, which `settings.gradle.kts` needs for the Morphe
    GitHub Packages registry. Without it every run failed during configuration.
  - Tests, build, bundle check and exact-target patch check run for `sync` **and** `retry`
    (`changed == 'true'`), not only the first attempt. A retry can no longer reach `main` and
    publish without the gates.
  - `plan.json`, `targets.json` and the verification report live in `$RUNNER_TEMP`, so
    `git add -A` no longer commits run artifacts to `main`.
  - `finalize` only runs after a changed sync and a successful release.
- `.github/workflows/release.yml`
  - The only job runs for `workflow_call` as well as `main`. A dispatch from a branch previously
    let the called workflow report success with every job skipped.
- `tools/upstream_sync.py`
  - `fork_owned_paths` unions `fork_owned_baseline` and always excludes
    `AppCompatibilities.kt`. The fork keeps the non-Candy entries frozen, so the file always differs
    from upstream after a sync and would otherwise block the second run.
  - A pending release that is already published is cleared by `check` and no longer wedges every
    future sync; `plan` ignores stale pending state.
  - `finalize` refuses to advance `base_tag` unless `patches-bundle.json` reports the pending
    version.
  - `apply_patch` uses `git diff --binary` and preserves the trailing blank line binary hunks
    require.
  - `run_apply` reports the versions it added (computed before the compat replacement) and lists
    the compat file in the notes when it changed.
- `tools/upstream_sync.json`
  - All five checked-in Candy/Blossom `.so` files are baseline-guarded, not just the two custom
    modifiers libraries.
- `.github/scripts/app_updates.py`
  - `--verify-targets` writes its report and exits `0`; the workflow classifies each failure as a
    warning (un-sourceable build) or fatal (patch failure / new build). Previously `bash -e`
    aborted before the classifier ran, making every failure fatal and the warning path dead.
- Docs: `docs/UPSTREAM.md` and the design doc describe the actual guard, retry and finalize rules.

## Verification

```bash
python3 tools/test_upstream_sync.py          # 45 tests OK
python3 .github/scripts/test_app_updates.py  # exact-target verification + report exit code
python3 -m py_compile tools/upstream_sync.py .github/scripts/app_updates.py
```

Real integration in an isolated worktree at this commit:

```bash
python3 tools/upstream_sync.py --repo . apply --target v1.104.0 --version 1.104.0-candy-crush.1
```

- action `applied`, six changed paths (HideAds, build files, spotless);
- `AppCompatibilities.kt` not in `fork_owned_paths` after the apply;
- all five `.so` files in the guarded set;
- simulating the published bundle and running `finalize` advanced `base_tag` to `v1.104.0`, cleared
  pending and removed the notes;
- the next `check` reported `nothing / base is up to date`.

Both workflow files parse with PyYAML; no token is stored in the repository.

- [ ] Build workflow passed — requires the GitHub runner.
- [ ] Release dry run passed — the first live dispatch is still pending.
- [x] Not tested on device; no bundle was published in this task.

## Breaking changes / migration

None for users. Maintainers should know that finalize now fails loudly if a release did not
actually publish; that is intentional, and the next run retries the pending version.
