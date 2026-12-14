# Following upstream

This fork tracks [hxreborn/morphe-patches](https://github.com/hxreborn/morphe-patches). When upstream
supports a newer game build, the fork has to be rebased while keeping the customisations below.

## What must survive a rebase

1. Only the three games: `candycrushsaga`, `candycrushsodasaga`, `blossomblast`.
2. Patch namespace `app.hxreborn`.
3. The three configurable options: booster quantity, unlimited lives hours, extra moves.
4. The prebuilt native libraries and their `activateWithExtraMoves` export.
5. Branding: `NitishKartik/candy-crush-morphe-patches`, version suffix `-candy-crush.N`.
6. The `legacy/` pinned bundles.

## Adding the upstream remote

```bash
git remote add upstream https://github.com/hxreborn/morphe-patches
git fetch upstream --tags
```

## Rebase checklist

1. Note the new supported game versions in upstream's
   `patches/src/main/kotlin/app/morphe/patches/shared/compat/AppCompatibilities.kt`.
2. Start from the upstream tag rather than merging it into `main`. Merging re-adds every app that
   this fork deleted.
3. Copy the custom patch files over the new tree:
   - `candycrushsaga/misc/boosters/AddBoostersPatch.kt`
   - `candycrushsaga/misc/lives/UnlimitedLivesPatch.kt`
   - `candycrushsaga/misc/moves/AddExtraMovesPatch.kt`
   - `extensions/candycrushsaga/.../Boosters.java`
   - `extensions/candycrushsaga/.../GameModifiers.java`
   - `extensions/candycrushsaga/src/modifiers.cpp`
4. Strip the apps that are not Candy Crush again: extension modules, patch packages, resources,
   registrations, tests and `patches/src/test/.../BundlePatches.kt` imports.
5. Rebuild `libccsmodifiers.so` for Saga and Soda (see [BUILDING.md](BUILDING.md)).
6. Bump the base version in `gradle.properties` and the suffix.
7. Run `./gradlew :patches:test :testExtensions :checkExtensions` or push and let **Build** run.
8. Release with `python3 tools/release.py <version>`.
9. Update the supported versions in `README.md`.

## Automatic sync

`.github/workflows/upstream_sync.yml` runs the checklist above automatically for Candy Crush
changes. cron-job.org calls it every 7 days, with a GitHub-scheduled fallback on Wednesday 03:00 IST
(see [AUTOMATION.md](AUTOMATION.md)).

What it does:

1. Reads `.github/upstream-sync.json` (the last upstream tag it synced).
2. Finds the newest stable upstream tag (`vX.Y.Z`; `-dev` tags are ignored) and diffs
   `base_tag..tag` for the Candy allowlist in `tools/upstream_sync.json`.
3. Stops with "manual merge required" when upstream touched either:
   - a fork-owned file: the three custom option patches, the extension Java, `modifiers.cpp`, or
     any of the five checked-in `.so` files, or
   - a shared helper that Candy imports: analytics, androidauto, manifest, smali,
     `Availability.kt` or `BinaryFiles.kt`.
4. Applies the Candy diff (binary-safe) and the build files with `git apply --3way`; a conflict is a
   stop.
5. Replaces only the three Candy `Compatibility` blocks in `AppCompatibilities.kt`. The other
   entries stay frozen, so the file is never treated as fork-owned.
6. Audits the three `intOption`s (quantity `1000`, hours `24`, moves `5`).
7. Runs the tests, builds the bundle, and patch-checks the exact game builds upstream declares.
8. Commits, publishes through `release.yml`, then advances `base_tag` in a `finalize` job. Finalize
   only advances when `patches-bundle.json` shows the pending version was actually published.

If a release fails, the pending version and notes stay on `main`, and the next run re-runs tests,
build and patch-check for the same version (up to three attempts) instead of skipping ahead. If a
newer version was published by hand in the meantime, the stale pending state is cleared
automatically. The manual checklist above remains the fallback.

State files:

- `.github/upstream-sync.json` — `base_tag`, `pending_version`, `target_tag`, `attempts`.
- `.github/upstream-sync-notes.md` — release notes for a pending release.

Run it by hand with:

```bash
gh workflow run upstream_sync.yml -f dry_run=false
```

`dry_run=true` runs the check, apply, tests and build, then stops without pushing or releasing.

## Known upstream differences

- Upstream has a `dev` branch and semantic-release. This fork has only `main` and releases through
  `.github/workflows/release.yml`.
- Upstream's `BundlePatches.kt` test helper references removed apps; keep the trimmed version.
- Payload test thresholds were lowered for the smaller bundle (`>= 5` payload patches, `> 20`
  module resources).
