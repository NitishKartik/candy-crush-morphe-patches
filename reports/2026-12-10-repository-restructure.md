# Repository restructure and release automation

- **Date:** 2026-12-10
- **Author:** AI assistant (DeepSeek V4.1 Flash Free) with NitishKartik
- **Version:** 1.87.0-candy-crush.2 → 1.101.0-candy-crush.1
- **Related:** commits `a3a0e167b`, `c5061165c`, `4c0ae9a95`, `68bd460c6`, `af5ef6cbd`, `2d523128c`; releases `v1.87.0-candy-crush.1`, `v1.87.0-candy-crush.2`, `v1.101.0-candy-crush.1`

## What changed

Rebased the fork onto upstream hxreborn **v1.101.0** (Candy Crush Saga **1.341.2.1**), kept only
three games, preserved the three configurable options, and turned the repository into a documented,
reproducible project with one-command releases and pinned sources for old releases.

## Why

Upstream had moved to 1.101.0 and the fork's 1.87.0 bundle did not support newer game builds. The
repository also still carried every upstream app, upstream CI that expected a `dev` branch, and no
instructions, so only the original author could work on it.

## Details

- **Bundle:** base version `1.101.0-candy-crush.1`; root `patches-bundle.json` points at the
  `v1.101.0-candy-crush.1` asset.
- **Scope:** only `candycrushsaga`, `candycrushsodasaga`, `blossomblast`.
- **Custom options kept:** booster quantity (`AddBoostersPatch.kt`), unlimited-lives hours
  (`UnlimitedLivesPatch.kt`), extra moves (`AddExtraMovesPatch.kt`), with extension code in
  `extensions/candycrushsaga`.
- **Native libraries:** rebuilt `libccsmodifiers.so` for Saga and Soda with Termux clang 21 and
  `-nostdlib++ -fno-exceptions -fno-rtti -fno-threadsafe-statics`.
- **Branches:** `main` is the only branch. `candy-crush-options` was merged and deleted.
- **Old releases:** added `legacy/v1.87.0-candy-crush.1/` and `legacy/v1.87.0-candy-crush.2/`
  `patches-bundle.json`, so each old release's Add to Morphe button installs that build instead of
  the latest. Release notes updated to use the pinned links and direct `.mpp` downloads.
- **Docs:** `AGENTS.md`, `CONTRIBUTING.md`, `docs/ARCHITECTURE.md`, `docs/BUILDING.md`,
  `docs/RELEASING.md`, `docs/SOURCES.md`, `docs/UPSTREAM.md`, `docs/AUTOMATION.md`, `legacy/README.md`.
- **Tools:** `tools/release.py` (dispatch and watch the Release workflow), `tools/new_legacy.py`
  (freeze an old release).
- **CI:** replaced the broken upstream workflows with `Build` (`build_pull_request.yml`) and
  `Release` (`release.yml`). Actions bumped to `checkout@v7`, `setup-java@v6`, `setup-python@v7`,
  `upload-artifact@v7`.
- **Templates:** issue and discussion templates rebranded to this repository, scoped to the three
  games, and the version dropdown no longer lists upstream `dev` tags.
- **Labels workflow:** tolerates the missing `app-requests` discussion category.
- **README:** regenerated against `main`, explains latest vs. pinned old releases.

## Verification

- `:patches:test`, `:testExtensions`, `:checkExtensions`, `:patches:generatePatchesList`,
  `:patches:buildAndroid` passed in CI.
- Build workflow green after the workflow rewrite and after the action bumps.
- Release workflow dry run green through build, metadata regeneration and release-notes generation.
- Labels workflow green after the discussions fix.
- All three raw bundles resolve; both 1.87.0 assets return HTTP 200.
- Device: all three sources installed in Morphe Manager without duplicate errors.

## Breaking changes / migration

Users on 1.87.0 must use the game version that bundle targets. The 1.101.0 bundle requires Candy
Crush Saga **1.340.0.1** or **1.341.2.1** split APKs; a newer Play Store build is not supported yet.

## Follow-ups

- Rebase when upstream supports the current Play Store version (see `docs/UPSTREAM.md`).
- The browser extension/API patches in the bundle are unchanged from upstream.
