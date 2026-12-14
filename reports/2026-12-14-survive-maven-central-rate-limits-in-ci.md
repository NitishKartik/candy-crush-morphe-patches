# Survive Maven Central rate limits in CI

- **Date:** 2026-12-14
- **Author:** DeepSeek V4.1
- **Version:** 1.104.0-candy-crush.1 (unchanged; no bundle code touched)
- **Related:** failed run `49267192137` (`3eca5ef0`, docs-only), fixed in `a23c513f`

## What changed

The Build, Release and Upstream sync workflows now run Gradle through the existing
`.github/scripts/run_gradle_tests.sh` wrapper, which retries up to three times with a 30 second gap
when a dependency download fails (`MavenArtifactFetcher`, `429`, any `5xx`). They also cache Gradle
dependencies (`gradle/actions/setup-gradle@v6`) and the Robolectric Android jars
(`~/.m2/repository/org/robolectric`). The Build workflow no longer runs for docs-only pushes, and it
runs `tools/test_ci_workflows.py` to keep all of this wired.

## Why

A docs-only commit (`3eca5ef0`, three Markdown files) turned the Build workflow red and mailed a
failure. The log showed `Could not GET .../guava-33.8.0-jre.pom ... Received status code 429 from
server: Too Many Requests` from `repo.maven.apache.org` while resolving plugins, followed by
`MavenArtifactFetcher.java:130` failures in every Robolectric test class. The rerun of the same
commit failed the same way, so it was not a one-off blip: the shared GitHub runner IP was being
rate-limited by Maven Central, and the simplified candy-only workflows called `./gradlew` directly
instead of the retry wrapper that ships with the fork. Nothing was wrong with the patch code.

## Details

- Files changed:
  - `.github/workflows/build_pull_request.yml` — `paths-ignore` for `docs/**`, `reports/**`,
    `**/*.md`; Gradle and Robolectric caches; CI-wiring check; retry wrapper.
  - `.github/workflows/release.yml` — Gradle and Robolectric caches; retry wrapper.
  - `.github/workflows/upstream_sync.yml` — Gradle and Robolectric caches; retry wrapper; CI-wiring
    check added to the unit-test step.
  - `tools/test_ci_workflows.py` — new guard (6 tests): workflows parse, every bundle build goes
    through the retry wrapper, the wrapper still handles Maven failures, caches exist, Build skips
    docs while Release/Sync never do.
- Behaviour changes:
  - A transient dependency-download failure now costs one retry, not a red run and an email.
  - Warm caches remove most Maven Central traffic from routine builds.
  - Markdown-only pushes no longer start a bundle build at all.
- Generated files regenerated: `reports/README.md` (report index).

## Verification

- `python3 tools/test_ci_workflows.py` — written first, failed with 12 assertions against the old
  wiring (raw `./gradlew`, no caches, no `paths-ignore`), then passed 6/6 after the workflow edits.
- Root cause evidence, run `49267192137` (original and rerun):
  `Received status code 429 from server: Too Many Requests` on
  `https://repo.maven.apache.org/maven2/...` and seven `MavenArtifactFetcher` class failures.
- Build workflow run `49270739937` on `a23c513f` — **success**: `Set up Gradle`, `Cache Robolectric
  runtime jars`, `Check CI wiring`, `Test and build` and `Verify the bundle` all green, and the cache
  saved in the post steps.
- The follow-up docs commit `1992afd95` created **no** Build run, which proves `paths-ignore` works.

- [x] Build workflow passed (`49270739937`)
- [ ] Release dry run passed — not needed, no release code changed
- [ ] Device test on <game> <version> — not needed, the bundle is unchanged
- [x] Not tested, reason: an actual 429 cannot be forced from here; the retry path is covered by the
      guard test and a green run with the new wiring.

## Breaking changes / migration

None. Docs-only pull requests now report no Build check; the ruleset does not require one.
