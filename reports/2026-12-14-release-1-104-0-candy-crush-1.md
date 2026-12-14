# Release 1.104.0-candy-crush.1

- **Date:** 2026-12-14
- **Author:** GitHub Actions (automatic)
- **Version:** 1.101.0-candy-crush.1 → 1.104.0-candy-crush.1
- **Related:** [v1.104.0-candy-crush.1](https://github.com/NitishKartik/candy-crush-morphe-patches/releases/tag/v1.104.0-candy-crush.1), [workflow run](https://github.com/NitishKartik/candy-crush-morphe-patches/actions/runs/49241055374), `v1.101.0-candy-crush.1..HEAD`

## What changed

Automatic sync to upstream `v1.104.0`. Bundle `1.104.0-candy-crush.1`.

Candy Crush Saga, Candy Crush Soda Saga and Blossom Blast Saga only.

**Upstream files synced (6):**
- `build.gradle.kts`
- `gradle/libs.versions.toml`
- `patches/build.gradle.kts`
- `patches/src/main/kotlin/app/morphe/patches/candycrushsaga/ads/HideAdsPatch.kt`
- `settings.gradle.kts`
- `spotless`

The booster quantity, unlimited-lives hours and extra-moves options are preserved.

### Commits

- daf2f7d66 chore(sync): record release attempt for 1.104.0-candy-crush.1
- ecc427b9c chore(sync): 1.104.0-candy-crush.1 from v1.104.0
- 2b1f837c9 test: resolve the release repo like replies.py does
- 61f18de75 ci: install the app-updates test dependency before running tests
- 9ccf50d24 ci: scope runner temp paths to the steps that use them
- a1269c443 docs: record the automation review fixes and design revisions
- b736411b3 fix(sync): close review gaps in the automation
- b60681db3 docs: report the upstream auto-sync launch
- 346614c33 fix(sync): apply build support directories such as spotless
- 0bab05b7b fix(sync): apply the spotless support files with the build files
- 9b587b65f fix(sync): replace compat blocks bottom-up so line shifts cannot corrupt them
- 002ebb2a4 docs: explain the upstream sync bot and cron setup
- ee19e64f0 ci: add the external-cron upstream sync workflow
- cc45a35d4 feat(sync): report exact targets and record release attempts
- fdf7e2def ci: make the release workflow reusable
- fa4864284 feat(sync): verify patches against exact declared game builds
- aa169678c feat(sync): add check, apply, finalize and retry-info CLI
- 53248a2cc feat(sync): add pending-release state machine
- 9eabdd943 feat(sync): update candy compat blocks, audit options, write notes
- 583813fc6 feat(sync): guard fork-owned and candy-imported shared changes
- 26ccfc87d feat(sync): parse upstream tags, compat targets and versions
- 8cc518f70 docs: record the full workflow failure-email audit
- cd55f5847 fix(ci): stop the remaining Issues/Discussions failure emails
- 891b29532 fix(ci): make App updates manual-only and stop failure emails
- ae7068ee7 docs: record the Candy Crush Saga 1.341.2.1 device test
- 7c125c98d docs: record the successful 1.101.0 device test
- 1532c910e feat: generate a work report automatically on every release
- 35df223bd docs: add a work report log for contributors and AI agents
- 2d523128c chore: rebrand issue templates and document automation
- af5ef6cbd docs: add the upstream rebase checklist
- 68bd460c6 fix: install README metadata dependencies in the release workflow
- 4c0ae9a95 chore: document the project and add release automation
- c5061165c docs: explain pinned legacy sources
- a3a0e167b feat: add pinned bundles for legacy releases
- 41cb10617 docs: add working Morphe source buttons

## Details

Changed files:

- `M	.github/DISCUSSION_TEMPLATE/app-requests.yml`
- `M	.github/ISSUE_TEMPLATE/app_update.yml`
- `M	.github/ISSUE_TEMPLATE/bug_report.yml`
- `M	.github/ISSUE_TEMPLATE/config.yml`
- `M	.github/ISSUE_TEMPLATE/feature_request.yml`
- `M	.github/ISSUE_TEMPLATE/in_app_report.yml`
- `M	.github/ISSUE_TEMPLATE/not_working.yml`
- `M	.github/scripts/app_updates.py`
- `M	.github/scripts/generate_issue_forms.py`
- `M	.github/scripts/labels.py`
- `M	.github/scripts/test_app_updates.py`
- `A	.github/upstream-sync-notes.md`
- `A	.github/upstream-sync.json`
- `M	.github/workflows/app_updates.yml`
- `M	.github/workflows/build_pull_request.yml`
- `M	.github/workflows/issue_triage.yml`
- `M	.github/workflows/release.yml`
- `M	.github/workflows/stale.yml`
- `A	.github/workflows/upstream_sync.yml`
- `M	.gitignore`
- `A	AGENTS.md`
- `A	CONTRIBUTING.md`
- `M	PATCHES.md`
- `M	README.md`
- `M	build.gradle.kts`
- `A	docs/ARCHITECTURE.md`
- `A	docs/AUTOMATION.md`
- `A	docs/BUILDING.md`
- `A	docs/RELEASING.md`
- `A	docs/SOURCES.md`
- `A	docs/UPSTREAM.md`
- `A	docs/superpowers/plans/2026-12-14-upstream-auto-sync.md`
- `A	docs/superpowers/specs/2026-12-14-upstream-auto-sync-design.md`
- `M	gradle.properties`
- `M	gradle/libs.versions.toml`
- `A	legacy/README.md`
- `A	legacy/v1.87.0-candy-crush.1/patches-bundle.json`
- `A	legacy/v1.87.0-candy-crush.2/patches-bundle.json`
- `M	patches-list.json`
- `M	patches/build.gradle.kts`
- `M	patches/src/main/kotlin/app/morphe/patches/candycrushsaga/ads/HideAdsPatch.kt`
- `A	reports/2026-12-10-device-test-candy-crush-saga-1-341-2-1.md`
- `A	reports/2026-12-10-device-test-confirmation-for-1-101-0.md`
- `A	reports/2026-12-10-repository-restructure.md`
- `A	reports/2026-12-14-automated-upstream-candy-crush-sync-bot.md`
- `A	reports/2026-12-14-fix-app-updates-failure-emails.md`
- `A	reports/2026-12-14-review-fixes-for-the-upstream-auto-sync-bot.md`
- `A	reports/README.md`
- `A	reports/TEMPLATE.md`
- `M	settings.gradle.kts`
- `A	spotless/copyright-java.txt`
- `A	spotless/copyright-kotlin.txt`
- `A	spotless/header-exempt.txt`
- `A	tools/auto_report.py`
- `A	tools/new_legacy.py`
- `A	tools/new_report.py`
- `A	tools/release.py`
- `A	tools/test_upstream_sync.py`
- `A	tools/upstream_sync.json`
- `A	tools/upstream_sync.py`
- `M	github/ISSUE_TEMPLATE/not_working.yml`
- `M	patches-bundle.json`

## Verification

The Release workflow ran the repository checks before writing this report:

- `:patches:test`, `:testExtensions`, `:checkExtensions`
- `:patches:generatePatchesList`, `:patches:buildAndroid`
- bundle version check (`bundle-version.txt` equals `1.104.0-candy-crush.1`)

- [x] Build workflow steps passed in this run
- [x] Bundle built and verified
- [ ] Device test (not part of CI)

## Breaking changes / migration

None recorded automatically. See the release notes above.

## Follow-ups

None recorded automatically.
