# Architecture

## What ships

The deliverable is a single Morphe patch bundle: `patches-<version>.mpp`. Morphe Manager downloads it
through `patches-bundle.json`, opens it, and applies the patches to the game APKs on the device.

```
patches-bundle.json  ──►  GitHub release asset  ──►  patches-<version>.mpp
      (main branch)            patches-<version>.mpp        │
                                                            ▼
                                              Morphe Manager loads patches
                                                            │
                            ┌───────────────────────────────┴───────────────┐
                            ▼                                               ▼
                 Kotlin patch definitions                     bundled extension payloads
                 (patches/src/main/kotlin)                    (.mpe dex + native .so)
                            │                                               │
                            └───────────────► patched APK ◄─────────────────┘
```

## Modules

| Path | Purpose |
|---|---|
| `patches/` | Kotlin patch definitions. This is what becomes the `.mpp`. |
| `patches/src/main/resources/<app>/` | Native libraries copied into the patched APK. |
| `extensions/` | Java sources compiled into extension `.mpe` payloads. These are injected into the game, not shipped as separate files. |
| `extensions/candycrushsaga/` | Saga booster/lives/extra-moves runtime and native modifiers. |
| `extensions/shared/`, `extensions/morphe-library/` | Reusable extension runtime shared by the kept apps. |
| `legacy/` | Frozen `patches-bundle.json` files that keep old releases installable. |
| `tools/` | Repository automation (`release.py`, `new_legacy.py`). |

## Custom options

The three configurable options are added by the patch definitions and read at runtime by the
extension:

| Option | Patch | Extension |
|---|---|---|
| Booster quantity | `AddBoostersPatch.kt` | `Boosters.java` |
| Unlimited lives hours | `UnlimitedLivesPatch.kt` | `Boosters.java` |
| Extra moves per level | `AddExtraMovesPatch.kt` | `GameModifiers.java` |

The patch writes the chosen value into the injected extension, and the extension activates the
matching native feature. Extra moves calls the JNI export
`Java_app_hxreborn_extension_candycrushsaga_modifiers_GameModifiers_activateWithExtraMoves`.

## Native libraries

`patches/src/main/resources/candycrushsaga/libccsmodifiers.so` and the Soda copy are checked in.
They are small, self-contained libraries that link only against `liblog`, `libdl`, `libm` and
`libc`. Rebuild **both** whenever the Java JNI side changes. See [BUILDING.md](BUILDING.md).

## Generated files

These are not edited by hand:

- `patches-list.json` — produced by `:patches:generatePatchesList`.
- `PATCHES.md` — produced by `.github/scripts/generate_patches_readme.py`.
- `.github/ISSUE_TEMPLATE/*.yml` generated blocks — produced by `.github/scripts/generate_issue_forms.py`.
- `patches-bundle.json` — updated by the release workflow or by hand during a manual release.
- `reports/YYYY-MM-DD-release-<version>.md` — written by `tools/auto_report.py` during a release.
  The index row in `reports/README.md` is updated at the same time.

## Version flow

```
gradle.properties version  ──►  .mpp bundle-version.txt  ──►  patches-list.json version
                             └─►  patches-bundle.json version + download_url
                             └─►  GitHub release tag v<version>
```

All four must agree. The release workflow enforces the first three.
