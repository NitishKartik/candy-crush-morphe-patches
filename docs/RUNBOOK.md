# Runbook

What to do when the automation misbehaves. Everything here runs on a machine with `gh`
authenticated; the phone works.

## Where to look first

1. **Actions → Upstream sync** — the run summary prints the plan JSON (`action`, `version`,
   `target_tag`, `changed_paths`) and the exact-target report.
2. **`gh run list --workflow=upstream_sync.yml --limit 5`** — timeline across runs.
3. **`.github/upstream-sync.json` on `main`** — the state machine:

| State | Meaning | Next run does |
|---|---|---|
| `pending_version: null` | Clean | Plans from `base_tag` |
| `pending_version: X, attempts: 1-3` | A release was promised but not published | Re-runs every gate, then releases X again |
| `pending_version: X, attempts: 3` | Gave up | Stays put and stops; a person must act |

## Failure: "manual merge required"

Upstream touched a fork-owned file (the custom option patches, extension Java, `modifiers.cpp`, a
`.so`) or a shared helper Candy imports. The bot is designed to stop here.

1. Read the `changed_paths` list in the plan step.
2. Port the upstream change by hand, following [UPSTREAM.md](UPSTREAM.md).
3. Run `./gradlew :patches:test :testExtensions :checkExtensions` or push and let **Build** run.
4. Release manually: `python3 tools/release.py <version> --notes-file notes.md`.
5. Run `python3 tools/pin_old_releases.py`, commit `legacy/`, push.
6. Update `.github/upstream-sync.json` `base_tag` to the tag you synced, or let the next scheduled
   run notice the published bundle and advance it itself.

## Failure: tests, build or bundle check

The run stops before `main`. Nothing was published, `base_tag` did not move.

1. Reproduce locally if possible: `python3 tools/test_upstream_sync.py`,
   `python3 .github/scripts/test_app_updates.py`, `python3 tools/test_pin_old_releases.py`.
2. Fix the code and push to `main`.
3. Re-dispatch: `gh workflow run upstream_sync.yml -f dry_run=true`, then without `dry_run`.

## Failure: exact-target patch check

It reports `N targets, N failed` as **warnings** when no source serves the exact build. That does not
fail the run by design (`--verify-targets` exits 0 in that case); it only fails when a build the bot
declared new cannot be fetched or patched. Exact builds that are a few days old are often missing
from every mirror, and the Play path uses Aurora's anonymous token, so there is no credential to
add. Treat the report as advisory and rely on the on-device test notes in `reports/`.

## Failure: dependency download (429 or 5xx)

Maven Central throttles the shared IPs GitHub's runners use. The build runs through
`.github/scripts/run_gradle_tests.sh`, which retries three times with a 30 second gap when it sees
`MavenArtifactFetcher`, `Received status code 429` or another `5xx`, and Gradle and Robolectric jars
are cached between runs.

If a run still dies at `Could not GET ... Received status code 429`:

1. Re-run the failed jobs (`gh run rerun <run-id> --failed`); a new runner usually gets a new IP.
2. If it keeps failing, check <https://status.maven.org> and wait for the throttling to pass.
3. Nothing in the repository needs changing for this; it is not a patch bug. Markdown-only pushes
   no longer start a build at all for this reason.

## Failure: release job (after the sync commit)

`pending_version` is set and `attempts` is 1. The next scheduled run retries all gates and the
release automatically.

- Attempts 1-2: wait for the next run; check the release job log first.
- Attempt 3 reached: fix the cause, then release by hand (`tools/release.py`) or reset the state:
  set `pending_version`/`target_tag` to `null` and `attempts` to `0`, commit, and let the next run
  plan again.
- A release that already exists with that version is detected: `check` clears the stale pending and
  advances `base_tag`.

## Failure: finalize job

The release exists but `base_tag` did not move. The next run sees a published version at or above
`pending_version`, clears pending, advances `base_tag` and plans the next sync. No action needed
unless it repeats, which means `patches-bundle.json` and the release disagree — compare them.

## Failure: cron-job.org

The timer only dispatches; a failure e-mail means the dispatch returned non-2xx.

1. Open <https://console.cron-job.org/jobs>, job **9076226**.
2. Run it manually and read the response. `401` = the PAT expired or was revoked.
3. Rotate: GitHub → Settings → Developer settings → Personal access tokens → generate a new token,
   then edit the job's `Authorization: Bearer ...` header. Nothing else changes.
4. GitHub's own fallback schedule (Wednesday 03:00 IST) keeps syncing while the timer is broken.

## Bad release published

1. Revert the sync commit and the release metadata commit together:
   `git revert --no-edit <release-metadata-commit> <sync-commit>`, fix, push.
2. Delete the release and tag (`gh release delete v<version> --yes --cleanup-tag`).
3. Reset `.github/upstream-sync.json` to the last good `base_tag`, `attempts: 0`.
4. Re-run the sync after the fix; it releases the same version again (the suffix counter is per
   upstream tag, so use `.1` again only if the tag was deleted).

## Bad release notes or a missing pinned button

- Notes: `gh release edit v<version> --notes-file notes.md`.
- Pinned button: `python3 tools/pin_old_releases.py`, commit `legacy/`, push. Pinning is idempotent.

## Health checklist (monthly)

- `gh run list --workflow=upstream_sync.yml --limit 10` has no red runs.
- `.github/upstream-sync.json` is `base_tag`-only (no pending).
- <https://console.cron-job.org/jobs> shows job 9076226 enabled with a `204` history.
- The cron token is the dedicated fine-grained `candy-sync-cron-90d` one (90-day expiry, so replace
  it by about 2027-03-14, a week ahead to be safe) and any previous token has been deleted. Rotate
  with `tools/setup_cron.py`, confirm a `204` dispatch, then remove the old token in GitHub settings.
- Every release has a `.mpp` and a `.mpp.sha256` asset and an Add to Morphe button.
