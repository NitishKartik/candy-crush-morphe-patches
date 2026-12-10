# Building

## Requirements

| Task | Needs |
|---|---|
| JVM tests (`:patches:test`, `:testExtensions`, `:checkExtensions`) | Java 21 |
| Full bundle (`:patches:buildAndroid`) | Java 21, Android SDK, GitHub token with `read:packages` |
| Release | `gh` CLI authenticated (build happens in GitHub Actions) |

The GitHub Packages dependency is why `GITHUB_TOKEN` is required:

```bash
export GITHUB_TOKEN=ghp_...
```

## Local commands

```bash
# Fast verification, no Android SDK required
./gradlew :patches:test :testExtensions :checkExtensions

# Build the bundle
./gradlew :patches:generatePatchesList :patches:buildAndroid -Pversion=1.101.0-candy-crush.1

# Output
ls patches/build/libs/patches-*.mpp
```

Useful tasks:

| Task | What it does |
|---|---|
| `:patches:test` | Patch unit tests and payload checks |
| `:testExtensions` | Compiles and tests the extension sources |
| `:checkExtensions` | Checkstyle on the extensions |
| `:patches:generatePatchesList` | Regenerates `patches-list.json` |
| `:patches:buildAndroid` | Builds the `.mpp` bundle |

## CI

`.github/workflows/build_pull_request.yml` (named **Build**) runs on every push/PR to `main` and can
be started manually with an optional version override. It runs the same test and build commands and
uploads the `.mpp` plus `patches-list.json` as an artifact.

This is the recommended path on a phone or any machine without an Android SDK.

## Rebuilding the native library

The checked-in `libccsmodifiers.so` files are built from
`extensions/candycrushsaga/src/modifiers.cpp`. A minimal Termux/clang build that avoids the
`libc++_shared.so` dependency:

```bash
clang++ -shared -fPIC -O2 -std=c++17 \
  -nostdlib++ -fno-exceptions -fno-rtti -fno-threadsafe-statics \
  --target=aarch64-linux-android24 \
  -o libccsmodifiers.so modifiers.cpp -llog -ldl -lm
```

Copy the result into both resource folders:

```
patches/src/main/resources/candycrushsaga/libccsmodifiers.so
patches/src/main/resources/candycrushsodasaga/libccsmodifiers.so
```

Verify the required export:

```bash
nm -D --defined-only libccsmodifiers.so | grep activateWithExtraMoves
```

## Troubleshooting

- **`Could not resolve ... read:packages`** — set `GITHUB_TOKEN`.
- **Tests pass but the bundle crashes in game** — the `.so` is stale relative to the Java side.
- **`BUILD FAILED` on `checkAndroidApi`** — the patch uses an API newer than the declared minSdk.
