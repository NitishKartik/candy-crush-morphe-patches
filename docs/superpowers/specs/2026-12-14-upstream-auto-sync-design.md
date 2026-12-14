# Upstream auto-sync bot — design

- **Date:** 2026-12-14
- **Status:** deployed and verified on 2026-12-14; see implementation revisions below
- **Owner:** NitishKartik
- **Related:** `docs/UPSTREAM.md`, `docs/RELEASING.md`, `.github/workflows/release.yml`,
  `.github/scripts/app_updates.py`

## Intent

Keep this Candy Crush–only fork automatically in step with
[hxreborn/morphe-patches](https://github.com/hxreborn/morphe-patches), and publish a new fork
release when upstream changes Candy Crush patch code or adds support for a newer game build.

The bot is triggered from outside GitHub by `cron-job.org` once every 7 days. It runs entirely in
GitHub Actions because the phone has no Android SDK.

## What "newer" means

The trigger is **Candy Crush–related**, not the upstream release number:

1. Any file change under the three games' patch packages, their extension modules, their resources,
   their compatibility entries, or the Candy-specific shared extension registrations.
2. A newer supported build in upstream's
   `patches/src/main/kotlin/app/morphe/patches/shared/compat/AppCompatibilities.kt` for
   `com.king.candycrushsaga`, `com.king.candycrushsodasaga` or `com.king.blossomblast`.

An upstream release that only changes other apps or unrelated shared code is ignored.

**Recon result at design time:** upstream stable `v1.104.0` supports the same three game builds as
this fork, and the Candy delta from `v1.101.0` to `v1.104.0` is only
`candycrushsaga/ads/HideAdsPatch.kt` (2 lines) plus compat-table churn. So the first real run would
release `1.104.0-candy-crush.1` to pick up that patch change.

## Goals

- Detect Candy Crush–related upstream changes without a local clone.
- Port only the Candy parts of upstream; never re-add the apps this fork removed.
- Preserve the three configurable options exactly:
  - booster quantity (`intOption`, default 1000),
  - unlimited-lives hours (`intOption`, default 24),
  - extra moves (`intOption`, default 5).
- Build, test and publish automatically when every gate passes.
- Never publish a half-applied or conflicting sync.
- Leave a report the maintainer can read after the run.

## Non-goals

- Writing brand-new patch support for a game build that upstream has not supported.
- Rebuilding the custom native `.so` files automatically. If upstream touches the custom
  native/JNI chain, the bot stops and asks for a human merge.
- Syncing non-Candy apps, branding, docs or upstream's release pipeline.
- Replacing `tools/release.py` for manual releases.

## Anti-goals (these make the bot a failure even if it runs)

- Publishing a release where a custom option disappeared or became hardcoded.
- Re-adding removed apps to the bundle.
- Pushing to `main` after a failed build or failed patch check.
- Retrying forever after a real conflict and silently skipping the update.

## Approaches considered

1. **Check and report only.** Small and safe, but does not satisfy the requested automation.
2. **Prepare a branch / draft PR.** Safer, but the maintainer chose full automation.
3. **Full auto release and push (chosen).** The bot applies the upstream change, verifies it, pushes
   to `main`, and publishes the release.

The chosen approach is only acceptable with hard gates before `main` is touched; those gates are part
of the design below.

## Trigger and authentication

- New workflow `.github/workflows/upstream_sync.yml`, `workflow_dispatch` only.
- `cron-job.org` sends, every 7 days:

  ```
  POST https://api.github.com/repos/NitishKartik/candy-crush-morphe-patches/actions/workflows/upstream_sync.yml/dispatches
  Authorization: Bearer <fine-grained PAT>
  Accept: application/vnd.github+json
  Body: {"ref":"main","inputs":{"dry_run":"false"}}
  ```

- The PAT is **fine-grained, this repository only, Actions: write, 90-day expiry**, stored only in
  cron-job.org. No PAT is stored in the repository. The workflow uses the automatic `GITHUB_TOKEN`
  for git and releases.
- `concurrency: upstream-sync`, no cancel, so a slow run is not overlapped.
- `dry_run` input exists for testing; cron sends `false`.

## Sync algorithm (`tools/upstream_sync.py`)

The script is pure Python + `git`; the workflow supplies `GH_TOKEN`.

1. Read `.github/upstream-sync.json`:
   ```json
   {"base_tag": "v1.101.0", "pending_version": null, "target_tag": null, "attempts": 0}
   ```
2. If `pending_version` is set, skip the sync and go straight to the release retry (see Retry).
3. Fetch tags from `https://github.com/hxreborn/morphe-patches` (not the stale local clone in
   `reference/`).
4. `target =` newest stable tag (`vX.Y.Z`, no `-dev`).
5. If `target == base_tag`, exit "nothing to do".
6. Build the upstream diff `base_tag..target` for the Candy path allowlist:
   - `patches/src/main/kotlin/app/morphe/patches/candycrushsaga/**`
   - `patches/src/main/kotlin/app/morphe/patches/blossomblast/**`
   - `patches/src/main/kotlin/app/morphe/patches/shared/misc/extension/CandycrushsagaExtensionPatches.kt`
   - `patches/src/main/kotlin/app/morphe/patches/shared/misc/extension/BlossomblastExtensionPatches.kt`
   - `extensions/candycrushsaga/**`, `extensions/blossomblast/**`
   - `patches/src/main/resources/{candycrushsaga,candycrushsodasaga,blossomblast}/**`
   - `patches/src/main/kotlin/app/morphe/patches/shared/compat/AppCompatibilities.kt` (handled
     separately, see step 10)
7. **Custom-file guard.** The fork-owned set is **derived at runtime**, not copied from a stale list:
   `git diff --name-only base_tag..main -- <allowlist>` gives every file where the fork differs from
   upstream. That set is the guard (today: the three Kotlin option patches, the two Java extension
   files under `extensions/candycrushsaga/src/main/java/app/hxreborn/extension/candycrushsaga/`,
   `src/modifiers.cpp`, and the two `libccsmodifiers.so`). The same list is written to
   `tools/upstream_sync.json` as an expected baseline and asserted at startup, so a missing path fails
   loudly. If the incoming diff touches any guarded file, the run stops with "manual merge required"
   and lists the files; it never 3-way-merges them.
8. Apply the remaining diff with `git apply --3way` on a clean `main`. A conflict is a stop.
9. **Shared/build guard.** If the diff touches `patches/src/main/kotlin/app/morphe/patches/shared/**`
   outside the two Candy extension-registration files, or any Gradle/dependency/build file, stop with
   "shared or build code changed; manual merge required". Applying half of a helper change would only
   fail later in the build with a less useful error. Shared-helper and patcher-API updates are
   deliberately manual.
10. Update only the three Candy entries in `AppCompatibilities.kt` from the target tag. The other 240
    compatibility entries stay exactly as they are; this file is never copied wholesale.
11. Check that each custom option still exists and is still an `intOption`:
    - `AddBoostersPatch.kt` → `quantity` with default 1000,
    - `UnlimitedLivesPatch.kt` → `hours` with default 24,
    - `AddExtraMovesPatch.kt` → `moves` with default 5.
    A missing option fails the run.
11. Write the candidate version:
    `base = target without v`, `suffix = 1` unless tags exist for `<base>-candy-crush.N`, then
    `N + 1`.
12. Write `pending_version`, `target_tag` and `attempts: 0` into `.github/upstream-sync.json`, set
    `gradle.properties`, write `.github/upstream-sync-notes.md` (upstream tag, new game versions,
    files changed, custom options preserved), and leave `base_tag` unchanged until a release succeeds.
13. If `dry_run`, run the gates and the release workflow in dry-run mode, then reset the tree without
    committing or pushing.

## Verification gates before anything reaches `main`

In order; any failure aborts before push and leaves `main` untouched:

1. `./gradlew :patches:test :testExtensions :checkExtensions`
2. `./gradlew :patches:generatePatchesList :patches:buildAndroid -Pversion=<candidate>`
3. Bundle check: asset exists and `bundle-version.txt` matches.
4. **Option check** from step 11 (also asserted by the existing tests where covered).
5. **Exact-target patch check** for each game whose target changed, using a new
   `app_updates.py --verify-targets` mode:
   - input is `{"package": "version"}` taken from the upstream compat entries;
   - it resolves sources that actually carry that exact version, downloads it, verifies package
     name, version and certificate, and runs `morphe-cli patch` with the freshly built `.mpp`;
   - every patch must apply (`patch_check.failed` empty, expected patches applied).
   The existing `readiness()` path cannot be reused: it only evaluates a store version *newer* than
   the inventory's current entry. `--verify-targets` bypasses classification and checks the
   upstream-declared build directly.
   If no source can supply that exact APK, the run stops; it does not publish unverified.
6. Only then commit the sync to `main` with the pending state and call the release workflow.

## Release and push

Refactor `.github/workflows/release.yml` to also be callable (`workflow_call`) with the same
`version`, `notes` and `dry_run` inputs; `workflow_dispatch` keeps working unchanged.

`upstream_sync.yml` then:

1. `sync` job: applies the change, runs the gates, commits and pushes to `main` (including
   `.github/upstream-sync.json` and `.github/upstream-sync-notes.md`).
2. `release` job (`needs: sync`, `if: changed`): `uses: ./.github/workflows/release.yml` with the
   candidate version and the committed notes. It builds again, regenerates metadata, writes the
   automatic report, publishes the release and updates `patches-bundle.json` — the existing release
   path, not a copy.
3. `finalize` job: on release success, sets `base_tag` to `target_tag`, clears
   `pending_version`/`target_tag`/`attempts`, removes the notes file, and commits.

## Retry and failure behaviour

- **Before push:** any gate failure → run fails, `main` unchanged, GitHub sends one failure email
  with the step that failed. No silent retry.
- **Release fails after the sync commit:** `pending_version`, `target_tag` and
  `.github/upstream-sync-notes.md` remain on `main`. The next cron run skips re-syncing and re-runs
  the release for that exact version using the committed notes. Release runs are idempotent (an
  existing asset is replaced).
- **Retry limit:** the state tracks `attempts`; after 3 failed releases the bot stops retrying and
  fails with "manual release required". It does not loop forever, and it does not skip ahead to a
  newer upstream tag while a release is pending.
- **No downgrade:** before a retry, compare `pending_version` with the published version in
  `patches-bundle.json`. If a newer `-candy-crush.N` for the same base was published manually in the
  meantime, clear the stale pending state and treat the release as complete.
- **Upstream touches a fork-owned file:** run fails with "manual merge required" and the list of
  files; no push.
- **Upstream touches shared helpers or build/dependency files:** run fails with "shared or build code
  changed; manual merge required"; no push.
- **No Candy change:** run succeeds with "nothing to do"; no email, no commit, and `base_tag` does
  **not** advance. The next run re-diffs the same range; that is cheap and keeps the state honest.
- Every run writes a summary to the Actions run; release runs also write the usual
  `reports/YYYY-MM-DD-release-<version>.md`.

## Versioning

- Base version follows the upstream tag that triggered the sync: `v1.104.0` → `1.104.0-candy-crush.1`.
- The fork suffix increments when the same base is released again.
- `base_tag` advances only after a release succeeds (in the `finalize` job).
- If two upstream tags are skipped (weekly check), the bot syncs directly to the newest and notes the
  skipped tags.
- A run that finds no Candy change does not move `base_tag`; it will see the same range next week.

## Files added or changed

| File | Change |
|---|---|
| `.github/workflows/upstream_sync.yml` | new: dispatch entry, gates, sync/release/finalize jobs |
| `tools/upstream_sync.py` | new: detection, diff apply, compat update, guards, versioning |
| `tools/upstream_sync.json` | new: allowlist and expected fork-owned baseline |
| `tools/test_upstream_sync.py` | new: unit tests for the state machine and guards |
| `.github/upstream-sync.json` | new: base tag, target tag, pending version, attempts |
| `.github/upstream-sync-notes.md` | new: generated notes for a pending release |
| `.github/scripts/app_updates.py` | add `--verify-targets` for exact-version patch checks |
| `.github/workflows/release.yml` | add `workflow_call`; behaviour unchanged for manual releases |
| `docs/UPSTREAM.md` | document the bot and the manual fallback |
| `docs/AUTOMATION.md` | document the external trigger and required PAT |
| `README.md` / `AGENTS.md` | one line pointing to the new automation |

## Implementation revisions

These supersede the matching paragraphs above; they were agreed during implementation and verified
by the tests in `tools/test_upstream_sync.py`.

1. **Build/dependency files are applied, not a stop.** Upstream bumps
   `morphe-patcher`, the patches plugin and Spotless in almost every release, so treating every
   Gradle file as a manual merge makes the bot dead on arrival. `build.gradle.kts`,
   `patches/build.gradle.kts`, `settings.gradle.kts`, `gradle/libs.versions.toml` and `spotless/`
   are applied with `git apply --3way`; the JVM tests and the full build are the gate. Shared
   helpers Candy imports remain a hard stop (step 9 otherwise stands).
2. **`AppCompatibilities.kt` is not fork-owned.** The fork deliberately keeps every non-Candy
   entry frozen at `base_tag`, so after one sync the file always differs from upstream. Only the
   three Candy blocks are rewritten; the file is excluded from the fork-owned guard or the second
   sync would block on a file the bot itself maintains.
3. **A published pending release is cleared.** If `patches-bundle.json` shows a version at or
   above `pending_version` (a manual release, or a `finalize` that never ran), `check` clears the
   pending state, advances `base_tag` and continues planning. Without this the bot would answer
   "nothing" forever.
4. **`finalize` proves the release exists.** It compares `patches-bundle.json` with the pending
   version and refuses to advance `base_tag` if the release is missing, so a skipped/failed
   release cannot silently complete the sync.
5. **Retries re-run the gates.** A retry executes the tests, build, bundle check and exact-target
   patch check again before calling Release; only the diff application is skipped. Every path that
   reaches `main` therefore passed the same gates.
6. **Binaries are first-class.** Diffs are produced with `git diff --binary`, and all five
   checked-in `.so` files are in `fork_owned_baseline`, so an upstream rebuild stops for a manual
   native rebuild instead of corrupting the apply.
7. **Run artifacts stay out of the repository.** `plan.json`, `targets.json` and the verification
   report are written under `$RUNNER_TEMP`; the sync commit uses `git add -A` and can no longer
   capture them.

## Verification of the bot itself

- Unit tests for `tools/upstream_sync.py`: target detection, allowlist, fork-owned guard, shared
  guard, compat replacement (three blocks only), version suffix, option checks, retry/downgrade state
  machine, and "nothing to do".
- A real `dry_run` on `main` against upstream `v1.101.0 → v1.104.0` runs the gates and the release
  workflow in dry-run mode, then resets the tree; it must produce candidate `1.104.0-candy-crush.1`
  and leave `main` unchanged.
- The release/retry path is covered by unit tests plus a dry run; a branch dispatch is not used
  because `release.yml` intentionally only publishes from `main`.
- The first live cron run is watched and its report read.

**Status 2026-12-14:** the dry run (`49239859964`) and the first live sync (`49241055374`) both
passed on `main`. The live run published `v1.104.0-candy-crush.1`, updated `patches-bundle.json`,
and advanced `base_tag` to `v1.104.0`; the next `check` answers "nothing". The cron-job.org timer
(job `9076226`, Sunday 03:20 IST) exists and its dispatch was proven with the real token. The
remaining gap is APK sourcing for the exact-target check: no source serves the declared builds a few
days after release and the Play path uses Aurora's anonymous token, so the check warns instead of
patching. See
`reports/2026-12-14-upstream-sync-dry-run-and-cron-setup.md`.

## Open follow-ups

- A source for exact game builds would turn the advisory exact-target check into a real gate; today
  no mirror keeps builds that fresh and the Play path is anonymous.
- Replace the shared classic `repo` PAT used by the cron job with a dedicated fine-grained PAT
  (`Actions: write`, 90-day expiry) when one exists; only the `Authorization` header changes.

## Decisions left to the builder

- Exact parsing of `AppCompatibilities.kt` (block regex vs a small Kotlin-aware scan).
- How to expose cron-job.org instructions (doc only vs a `tools/setup_cron.sh` helper).
- Report wording and the cron day/time (proposed: Monday 04:00 UTC).

## Approval needed

This design commits to full auto-release, external cron with a PAT, exact-target APK patch checks,
and stopping whenever upstream touches shared helpers, build files or any of the custom option/native
files. Approval means implementation can start.
