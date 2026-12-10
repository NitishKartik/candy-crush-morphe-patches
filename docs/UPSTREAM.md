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

## Known upstream differences

- Upstream has a `dev` branch and semantic-release. This fork has only `main` and releases through
  `.github/workflows/release.yml`.
- Upstream's `BundlePatches.kt` test helper references removed apps; keep the trimmed version.
- Payload test thresholds were lowered for the smaller bundle (`>= 5` payload patches, `> 20`
  module resources).
