# AGENTS.md

Instructions for AI agents and maintainers working on this repository. Read this first.

## What this repository is

A fork of [hxreborn's Morphe patches](https://github.com/hxreborn/morphe-patches) that keeps
**only three games** and adds three configurable patch options:

| Game | Package |
|---|---|
| Candy Crush Saga | `com.king.candycrushsaga` |
| Candy Crush Soda Saga | `com.king.candycrushsodasaga` |
| Blossom Blast Saga | `com.king.blossomblast` |

Bundles are published as `.mpp` files and consumed by Morphe Manager from
`patches-bundle.json` on the `main` branch.

## Golden rules

1. **Only `main` exists.** Morphe reads `https://raw.githubusercontent.com/<owner>/<repo>/main/patches-bundle.json`.
   Do not create long-lived side branches; releases are built from `main`.
2. **Never hand-edit generated files.** `patches-list.json`, `PATCHES.md`, the generated blocks in
   `.github/ISSUE_TEMPLATE/*.yml` and `patches-bundle.json` are produced by scripts or CI.
3. **Three versions must agree:** `gradle.properties` (`version = ...`), `patches-list.json`
   (`version`), and `patches-bundle.json` (`version` and `download_url`).
4. **Keep the pack namespace `app.hxreborn`.** The prebuilt native `.so` files export
   `Java_app_hxreborn_*` symbols; renaming it breaks patching at runtime.
5. **Native libraries are checked in.** `patches/src/main/resources/<app>/libccsmodifiers.so` must be
   rebuilt when the corresponding Java/JNI code changes. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).
6. **Do not add other apps.** This fork is intentionally scoped to the three games above.
7. **Ask before deleting** user content, releases, tags, or workflows.
8. **Write a work report.** Releases get one automatically from the Release workflow. For any other
   task, add `reports/YYYY-MM-DD-<slug>.md` with `python3 tools/new_report.py "<title>"`, list the
   files changed and the verification you ran, and commit it with the change. Never rewrite old
   reports.

## Upstream sync

`.github/workflows/upstream_sync.yml` (started by cron-job.org every 7 days, with a GitHub-scheduled
fallback on Wednesday 03:00 IST) mirrors Candy Crush changes from upstream and releases
automatically. It refuses to merge fork-owned files or the shared helpers Candy imports, and it
never publishes when tests, the build or the exact-target patch check fail. Read
[docs/UPSTREAM.md](docs/UPSTREAM.md) before changing the custom option patches or the extension
files, because those are guarded, and [docs/RUNBOOK.md](docs/RUNBOOK.md) when a run fails.

## Layout

```
patches/                     Kotlin patch definitions + bundled native libs
  src/main/kotlin/app/morphe/patches/
    candycrushsaga/          Saga patches (ads, lives, boosters, moves, tracking)
    candycrushsodasaga/      Soda patch entries
    blossomblast/            Blossom patch entries
    shared/                  shared patches and compatibility tables
    all/ util/               generic helpers
  src/main/resources/        .so files and bundled dex/mpe payloads
extensions/                  Java source compiled to .mpe payloads (not shipped directly)
legacy/<version>/            pinned patches-bundle.json for old releases
reports/                     one work report per task/session (this is the project's memory)
tools/release.py             trigger the Release workflow and watch it
tools/new_legacy.py          create a pinned legacy bundle
.github/workflows/           CI (build + release; see docs/AUTOMATION.md)
docs/                        architecture, building, releasing, sources, upstream rebases
```

## Commands

```bash
# Tests only (no Android SDK needed for the JVM tests)
./gradlew :patches:test :testExtensions :checkExtensions

# Build the bundle (needs Java 21 + Android SDK + GITHUB_TOKEN with read:packages)
./gradlew :patches:generatePatchesList :patches:buildAndroid -Pversion=<version>

# One-command release (builds on GitHub Actions)
python3 tools/release.py <version> --notes-file notes.md

# Pin an old release so its Add to Morphe button keeps working
python3 tools/new_legacy.py <version>
python3 tools/pin_old_releases.py

# Start a work report after finishing a task
python3 tools/new_report.py "<short title>" --author "<name or AI model>"
```

## Work reports

Every task ends with a report in [`reports/`](reports/):

```bash
python3 tools/new_report.py "Fix Soda crash on 1.332.6" --author "<you or the AI model>"
```

Record what changed, why, the files touched, and the verification you actually ran. Reports are
append-only; to correct one, write a new report and link back. Before starting a task, read the
newest reports to see recent changes and follow-ups.

The Release workflow writes its own dated report from the release notes, commit range and changed
files, so do not write a manual one for a release. `tools/auto_report.py --dry-run` previews it.

## Release in one line

```bash
python3 tools/release.py 1.101.0-candy-crush.2 --notes-file /tmp/notes.md
```

The `Release` workflow tests, builds, regenerates `patches-list.json`, `PATCHES.md` and the issue
forms, publishes the GitHub release, updates `patches-bundle.json`, and commits everything to `main`.
Use `--dry-run` to build without publishing. See [docs/RELEASING.md](docs/RELEASING.md).

## Sources and pinned old releases

- A repository source always resolves to `main/patches-bundle.json`, so the normal Add to Morphe
  button always installs the **latest** release.
- Old releases point at `legacy/<version>/patches-bundle.json`, which is frozen and never updates.
- Deep link format: `https://morphe.software/add-source?github=<owner>/<repo>`
  (optionally `&name=` and `&app=`). A pinned link uses `.../tree/main/legacy/<version>`.

Details and the exact resolution rules are in [docs/SOURCES.md](docs/SOURCES.md).

## Environment notes

- A phone/Termux checkout usually has **no Android SDK and no Gradle toolchain**. In that case:
  build and release through GitHub Actions (`tools/release.py`), never locally.
- `gh` must be authenticated. GitHub Packages access needs a token with `read:packages`.
- The bundle asset name must be `patches-<version>.mpp`; the release tag must be `v<version>`.
- GitHub's raw CDN caches for ~5 minutes. After changing `patches-bundle.json`, wait before
  debugging a "stale" source.

## Common failures

| Symptom | Cause / fix |
|---|---|
| Morphe shows an old version after re-adding | `main/patches-bundle.json` was not updated; check it, then wait out the 5-minute raw cache |
| Add to Morphe installs the latest instead of the old release | Old release used a repo-level link; use a `legacy/<version>` pinned link |
| Manager says "already exists" | The same metadata endpoint is already added; delete the old source first |
| Build workflow fails fetching `origin/dev` | This fork has no `dev` branch; only `main` exists |
| Patching crashes in the game | Native `.so` is stale; rebuild it for both Saga and Soda |

When upstream releases a new version, follow [docs/UPSTREAM.md](docs/UPSTREAM.md) instead of merging
upstream into `main`; a merge re-adds every app this fork removed.
