# Upstream Auto-Sync Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a cron-triggered bot that mirrors Candy Crush–related upstream changes, verifies them against the exact declared game builds, and publishes a fork release automatically.

**Architecture:** A `tools/upstream_sync.py` state machine inspects upstream tags, applies only the Candy allowlist, refuses to merge fork-owned/shared/build changes, updates the three Candy compat blocks, audits the custom patch options, and writes a pending release state. A dispatch-only workflow runs the gates, pushes the sync, and calls the existing release workflow through `workflow_call`. `cron-job.org` triggers the workflow every 7 days with a fine-grained PAT.

**Tech Stack:** Python 3.12 (stdlib only), git, GitHub Actions, `gh` CLI, existing Gradle/Android build, existing `app_updates.py` patch checker.

**Spec:** `docs/superpowers/specs/2026-12-14-upstream-auto-sync-design.md`

## Global Constraints

- Only these packages: `com.king.candycrushsaga`, `com.king.candycrushsodasaga`, `com.king.blossomblast`.
- Never re-add other apps; never copy `AppCompatibilities.kt` wholesale.
- Preserve the custom `intOption`s: booster `quantity` default `1000`, lives `hours` default `24`, moves `moves` default `5`.
- Keep the `app.hxreborn` namespace and the `-candy-crush.N` version suffix.
- Track stable upstream tags only (`vX.Y.Z`, no `-dev`).
- `base_tag` advances only after a successful release.
- No PAT is stored in the repository; cron-job.org holds the dispatch token.
- Any failure before push leaves `main` unchanged.
- Every implementation task ends with its own commit and a report when the whole feature is done.

## Review Focus

- Upstream touches a fork-owned custom option/native file: the bot must stop, list the files, and publish nothing.
- Upstream touches `shared/**` or Gradle/dependency files: stop early instead of half-applying a helper change.
- `git apply` conflict: abort with a clear message and leave the tree clean.
- Release fails after the sync commit: next run retries the exact pending version, stops after 3 attempts, and never downgrades a manually published newer suffix.
- No Candy change: no commit, no email, no state change.
- Compatibility update: the other 240 app entries must stay byte-identical.

---

### Task 1: Sync config, state and compat parsing

**Files:**
- Create: `tools/upstream_sync.json`
- Create: `tools/upstream_sync.py`
- Create: `tools/test_upstream_sync.py`

**Interfaces:**
- Produces:
  - `load_json(path: Path) -> dict`
  - `latest_stable_tag(tags: list[str]) -> str | None`
  - `parse_targets(compat_text: str) -> dict[str, list[str]]` — package name → versions, newest first as written.
  - `newer_targets(upstream: dict[str, list[str]], local: dict[str, list[str]], packages: list[str]) -> dict[str, list[str]]`
  - `next_version(base: str, existing_tags: list[str]) -> str`
- Config `tools/upstream_sync.json` holds `upstream_repo`, `games`, `allowlist`, `fork_owned_baseline`, `custom_options`.

- [ ] **Step 1: Write the failing tests**

```python
# tools/test_upstream_sync.py
import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import upstream_sync as us

COMPAT = '''
    val ACALENDAR = Compatibility(
        name = "A Calendar",
        packageName = "com.acalendar",
        targets = listOf(AppTarget(version = "1.0", versionCode = 10, minSdk = 24)),
    )

    val SAGA = Compatibility(
        name = "Candy Crush Saga",
        packageName = "com.king.candycrushsaga",
        targets = listOf(
            AppTarget(version = "1.340.0.1", versionCode = 13400010, minSdk = 24),
            AppTarget(version = "1.341.2.1", versionCode = 13412010, minSdk = 24),
        ),
    )
'''

class CoreTests(unittest.TestCase):
    def test_latest_stable_tag_ignores_dev_and_sorts_numerically(self):
        tags = ["v1.99.0", "v1.101.0", "v1.101.0-dev.2", "v1.104.0", "v1.100.0"]
        self.assertEqual(us.latest_stable_tag(tags), "v1.104.0")

    def test_parse_targets_reads_every_package(self):
        targets = us.parse_targets(COMPAT)
        self.assertEqual(targets["com.king.candycrushsaga"], ["1.340.0.1", "1.341.2.1"])
        self.assertEqual(targets["com.acalendar"], ["1.0"])

    def test_newer_targets_only_returns_new_versions_for_tracked_games(self):
        upstream = {"com.king.candycrushsaga": ["1.342.0.1"], "com.other": ["9.0"]}
        local = {"com.king.candycrushsaga": ["1.341.2.1"]}
        self.assertEqual(us.newer_targets(upstream, local, ["com.king.candycrushsaga"]),
                         {"com.king.candycrushsaga": ["1.342.0.1"]})

    def test_next_version_starts_at_1_and_increments(self):
        self.assertEqual(us.next_version("1.104.0", []), "1.104.0-candy-crush.1")
        self.assertEqual(us.next_version(
            "1.104.0",
            ["v1.104.0-candy-crush.1", "v1.104.0-candy-crush.2"]), "1.104.0-candy-crush.3")

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the tests and confirm they fail**

Run: `python3 tools/test_upstream_sync.py`
Expected: FAIL with `ModuleNotFoundError` / missing attributes.

- [ ] **Step 3: Implement the config, state helpers and parsers**

Create `tools/upstream_sync.json`:

```json
{
  "upstream_repo": "https://github.com/hxreborn/morphe-patches",
  "games": {
    "com.king.candycrushsaga": "Candy Crush Saga",
    "com.king.candycrushsodasaga": "Candy Crush Soda Saga",
    "com.king.blossomblast": "Blossom Blast Saga"
  },
  "allowlist": [
    "patches/src/main/kotlin/app/morphe/patches/candycrushsaga",
    "patches/src/main/kotlin/app/morphe/patches/blossomblast",
    "patches/src/main/kotlin/app/morphe/patches/shared/compat/AppCompatibilities.kt",
    "patches/src/main/kotlin/app/morphe/patches/shared/misc/extension/CandycrushsagaExtensionPatches.kt",
    "patches/src/main/kotlin/app/morphe/patches/shared/misc/extension/BlossomblastExtensionPatches.kt",
    "extensions/candycrushsaga",
    "extensions/blossomblast",
    "patches/src/main/resources/candycrushsaga",
    "patches/src/main/resources/candycrushsodasaga",
    "patches/src/main/resources/blossomblast"
  ],
  "fork_owned_baseline": [
    "patches/src/main/kotlin/app/morphe/patches/candycrushsaga/misc/boosters/AddBoostersPatch.kt",
    "patches/src/main/kotlin/app/morphe/patches/candycrushsaga/misc/lives/UnlimitedLivesPatch.kt",
    "patches/src/main/kotlin/app/morphe/patches/candycrushsaga/misc/moves/AddExtraMovesPatch.kt",
    "extensions/candycrushsaga/src/main/java/app/hxreborn/extension/candycrushsaga/boosters/Boosters.java",
    "extensions/candycrushsaga/src/main/java/app/hxreborn/extension/candycrushsaga/modifiers/GameModifiers.java",
    "extensions/candycrushsaga/src/modifiers.cpp",
    "patches/src/main/resources/candycrushsaga/libccsmodifiers.so",
    "patches/src/main/resources/candycrushsodasaga/libccsmodifiers.so"
  ],
  "custom_options": {
    "patches/src/main/kotlin/app/morphe/patches/candycrushsaga/misc/boosters/AddBoostersPatch.kt": ["val quantity by intOption(", "default = 1000"],
    "patches/src/main/kotlin/app/morphe/patches/candycrushsaga/misc/lives/UnlimitedLivesPatch.kt": ["val hours by intOption(", "default = 24"],
    "patches/src/main/kotlin/app/morphe/patches/candycrushsaga/misc/moves/AddExtraMovesPatch.kt": ["val moves by intOption(", "default = 5"]
  }
}
```

Implement in `tools/upstream_sync.py` with `json`, `re`, `subprocess`, `argparse`, `pathlib`. `latest_stable_tag` filters `^v\d+\.\d+\.\d+$`, sorts by `tuple(map(int, tag[1:].split(".")))`. `parse_targets` scans compatibility blocks by `packageName = "..."` and collects `AppTarget(version = "...")` until the closing `)`. `next_version` scans tags for `v<base>-candy-crush.N` and returns max+1.

- [ ] **Step 4: Run the tests and confirm they pass**

Run: `python3 tools/test_upstream_sync.py`
Expected: `OK`.

- [ ] **Step 5: Commit**

```bash
git add tools/upstream_sync.py tools/upstream_sync.json tools/test_upstream_sync.py
git commit -m "feat(sync): parse upstream tags, compat targets and versions"
```

---

### Task 2: Repo diff allowlist, fork-owned guard and shared/build guard

**Files:**
- Modify: `tools/upstream_sync.py`
- Modify: `tools/test_upstream_sync.py`

**Interfaces:**
- Produces:
  - `git(repo: Path, *args: str) -> str`
  - `changed_paths(repo: Path, base: str, target: str, allowlist: list[str]) -> list[str]`
  - `fork_owned_paths(repo: Path, base: str, allowlist: list[str]) -> list[str]`
  - `guard_changes(changed: list[str], fork_owned: list[str], config: dict) -> list[str]` — returns human-readable reasons; empty means safe.
  - `assert_baseline(repo: Path, baseline: list[str]) -> None` — raises `SystemExit` listing missing files.

- [ ] **Step 1: Write the failing tests**

Add tests that create a temporary git repo with `git init`, commit a `base` tree, branch, change files, and tag:

```python
def make_repo(tmp: str) -> tuple[Path, str, str]:
    repo = Path(tmp)
    us.git(repo, "init", "-q")
    us.git(repo, "config", "user.email", "t@example.com")
    us.git(repo, "config", "user.name", "T")
    (repo / "app").mkdir(); (repo / "app" / "safe.kt").write_text("base\n")
    (repo / "app" / "custom.kt").write_text("fork\n")
    (repo / "shared").mkdir(); (repo / "shared" / "helper.kt").write_text("base\n")
    us.git(repo, "add", "."); us.git(repo, "commit", "-qm", "base"); us.git(repo, "tag", "v1.0.0")
    (repo / "app" / "safe.kt").write_text("upstream\n")
    (repo / "shared" / "helper.kt").write_text("upstream\n")
    us.git(repo, "add", "."); us.git(repo, "commit", "-qm", "upstream"); us.git(repo, "tag", "v1.1.0")
    return repo, "v1.0.0", "v1.1.0"

class GuardTests(unittest.TestCase):
    def test_changed_paths_are_limited_to_allowlist(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo, base, target = make_repo(tmp)
            changed = us.changed_paths(repo, base, target, ["app"])
            self.assertEqual(changed, ["app/safe.kt"])

    def test_fork_owned_paths_are_derived_from_base(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo, base, _ = make_repo(tmp)
            owned = us.fork_owned_paths(repo, base, ["app"])
            self.assertEqual(owned, ["app/custom.kt"])

    def test_shared_change_produces_a_stop_reason(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo, base, target = make_repo(tmp)
            changed = us.changed_paths(repo, base, target, ["app", "shared"])
            reasons = us.guard_changes(changed, [], {"allowlist": ["app", "shared"]})
            self.assertTrue(any("shared" in r for r in reasons))

    def test_fork_owned_change_produces_a_stop_reason(self):
        reasons = us.guard_changes(["app/custom.kt"], ["app/custom.kt"], {"allowlist": ["app"]})
        self.assertTrue(any("fork-owned" in r for r in reasons))
```

- [ ] **Step 2: Run tests and confirm they fail**

Run: `python3 tools/test_upstream_sync.py`
Expected: FAIL for missing `git`, `changed_paths`, `fork_owned_paths`, `guard_changes`.

- [ ] **Step 3: Implement**

Use `git -C <repo> diff --name-only base target -- <paths...>`. `fork_owned_paths` uses `git diff --name-only base HEAD -- <allowlist>`; this is the fork vs the upstream base at HEAD (the sync script runs on `main`, which is the fork). Exclude the compat file from fork-owned (it always differs in target versions? Actually the fork's compat differs from upstream only if upstream changed targets; at base it is identical. Keep it in allowlist but skip it in `fork_owned_paths`). Shared guard: any changed path under `patches/src/main/kotlin/app/morphe/patches/shared/` that is not one of the two extension registration files, or any path matching `(^|/)(gradle|build\.gradle|settings\.gradle|libs\.versions\.toml)` → reason. `assert_baseline` checks each path exists.

- [ ] **Step 4: Run tests and confirm they pass**

Run: `python3 tools/test_upstream_sync.py`
Expected: `OK`.

- [ ] **Step 5: Commit**

```bash
git add tools/upstream_sync.py tools/test_upstream_sync.py
git commit -m "feat(sync): guard fork-owned, shared and build changes"
```

---

### Task 3: Compat block replacement, option audit and notes

**Files:**
- Modify: `tools/upstream_sync.py`
- Modify: `tools/test_upstream_sync.py`

**Interfaces:**
- Produces:
  - `replace_compat_blocks(local: str, upstream: str, packages: list[str]) -> str`
  - `audit_options(repo: Path, config: dict) -> list[str]`
  - `write_notes(path: Path, state: dict, changed: list[str], new_versions: dict, version: str) -> None`

- [ ] **Step 1: Write the failing tests**

```python
def test_replace_compat_only_touches_the_three_candy_blocks():
    local = COMPAT.replace("1.341.2.1", "1.341.2.1")
    upstream = COMPAT.replace("1.341.2.1", "1.342.0.1")
    result = us.replace_compat_blocks(local, upstream, ["com.king.candycrushsaga"])
    self.assertIn('AppTarget(version = "1.342.0.1"', result)
    self.assertIn('packageName = "com.acalendar"', result)
    self.assertIn('AppTarget(version = "1.0"', result)

def test_audit_options_reports_a_removed_option():
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        for rel in us.load_json(Path("tools/upstream_sync.json"))["custom_options"]:
            (repo / rel).parent.mkdir(parents=True, exist_ok=True)
            (repo / rel).write_text("// changed\n")
        problems = us.audit_options(repo, us.load_json(Path("tools/upstream_sync.json")))
        self.assertEqual(len(problems), 3)
```

- [ ] **Step 2: Run tests and confirm they fail**

Run: `python3 tools/test_upstream_sync.py`
Expected: FAIL for missing functions.

- [ ] **Step 3: Implement**

`replace_compat_blocks` finds each block by `packageName = "<package>",` and expands backward to the nearest `val ... = Compatibility(` and forward to the matching closing `    )` (indentation-based). Replace the local block with the upstream block. If a block is missing, raise `SystemExit`. Keep everything else as-is.

`audit_options` reads each file and requires every configured substring; returns `<path>: missing <snippet>`.

`write_notes` writes Markdown with the Add to Morphe button, upstream tag, candidate version, new game versions, changed files, and "custom options preserved".

- [ ] **Step 4: Run tests and confirm they pass**

Run: `python3 tools/test_upstream_sync.py`
Expected: `OK`.

- [ ] **Step 5: Commit**

```bash
git add tools/upstream_sync.py tools/test_upstream_sync.py
git commit -m "feat(sync): update candy compat blocks and audit options"
```

---

### Task 4: State machine (nothing / sync / retry / blocked / downgrade)

**Files:**
- Create: `.github/upstream-sync.json`
- Modify: `tools/upstream_sync.py`
- Modify: `tools/test_upstream_sync.py`

**Interfaces:**
- Produces:
  - `plan(state: dict, published_version: str, latest_tag: str, new_versions: dict, changed_paths: list[str]) -> dict`
    returning `{"action": "nothing"|"sync"|"retry"|"blocked", "version": str|None, "reason": str}`.
    `sync` is chosen when `new_versions` is non-empty **or** `changed_paths` is non-empty.
  - `state_after_sync(state, target_tag, version) -> dict`
  - `state_after_success(state) -> dict`
  - `state_after_attempt(state, max_attempts: int = 3) -> dict`

Initial `.github/upstream-sync.json`:

```json
{"base_tag": "v1.101.0", "pending_version": null, "target_tag": null, "attempts": 0}
```

- [ ] **Step 1: Write the failing tests**

```python
class StateTests(unittest.TestCase):
    def test_nothing_when_no_candy_change(self):
        state = {"base_tag": "v1.101.0", "pending_version": None, "attempts": 0}
        result = us.plan(state, "1.101.0-candy-crush.1", "v1.104.0", {}, [])
        self.assertEqual(result["action"], "nothing")

    def test_sync_when_new_versions_exist(self):
        state = {"base_tag": "v1.101.0", "pending_version": None, "attempts": 0}
        result = us.plan(state, "1.101.0-candy-crush.1", "v1.104.0",
                         {"com.king.candycrushsaga": ["1.342.0.1"]}, [])
        self.assertEqual(result["action"], "sync")

    def test_sync_when_only_candy_code_changed(self):
        state = {"base_tag": "v1.101.0", "pending_version": None, "attempts": 0}
        result = us.plan(state, "1.101.0-candy-crush.1", "v1.104.0", [],
                         ["patches/src/main/kotlin/app/morphe/patches/candycrushsaga/ads/HideAdsPatch.kt"])
        self.assertEqual(result["action"], "sync")

    def test_retry_beats_sync_while_pending(self):
        state = {"base_tag": "v1.101.0", "pending_version": "1.104.0-candy-crush.1", "attempts": 1}
        result = us.plan(state, "1.101.0-candy-crush.1", "v1.105.0", {}, [])
        self.assertEqual(result["action"], "retry")
        self.assertEqual(result["version"], "1.104.0-candy-crush.1")

    def test_blocked_after_three_attempts(self):
        state = {"base_tag": "v1.101.0", "pending_version": "1.104.0-candy-crush.1", "attempts": 3}
        self.assertEqual(us.plan(state, "1.101.0-candy-crush.1", "v1.105.0", {}, [])["action"], "blocked")

    def test_manual_newer_release_clears_pending(self):
        state = {"base_tag": "v1.101.0", "pending_version": "1.104.0-candy-crush.1", "attempts": 1}
        result = us.plan(state, "1.104.0-candy-crush.2", "v1.104.0", {}, [])
        self.assertEqual(result["action"], "nothing")
```

- [ ] **Step 2: Run tests and confirm they fail**

Run: `python3 tools/test_upstream_sync.py`
Expected: FAIL for missing `plan` and state helpers.

- [ ] **Step 3: Implement**

`plan` order: pending version present → if published base/suffix >= pending, return `nothing` with "already released"; if attempts >= 3 → `blocked`; else `retry`. No pending → if `new_versions` empty → `nothing`; else `sync`.

State helpers set/clear fields immutably and return new dicts.

- [ ] **Step 4: Run tests and confirm they pass**

Run: `python3 tools/test_upstream_sync.py`
Expected: `OK`.

- [ ] **Step 5: Commit**

```bash
git add .github/upstream-sync.json tools/upstream_sync.py tools/test_upstream_sync.py
git commit -m "feat(sync): add pending-release state machine"
```

---

### Task 5: CLI check / apply / finalize

**Files:**
- Modify: `tools/upstream_sync.py`
- Modify: `tools/test_upstream_sync.py`

**Interfaces:**
- CLI:
  - `python3 tools/upstream_sync.py check --repo <dir> --json` → prints the `plan` JSON and exit 0.
  - `python3 tools/upstream_sync.py apply --repo <dir> --target <tag> --version <version>` → applies diff, compat, state, notes, gradle version; exit 0.
  - `python3 tools/upstream_sync.py finalize --repo <dir>` → clears pending, sets base to target, removes notes.
  - `python3 tools/upstream_sync.py retry-info --repo <dir>` → prints `{"version": ..., "notes": ...}`.
- Produces `main(argv=None) -> int`.

- [ ] **Step 1: Write the failing tests**

Add a CLI smoke test that runs `subprocess.run([sys.executable, "tools/upstream_sync.py", "check", "--repo", str(repo), "--json"], ...)` on a temp repo and asserts JSON `action: "nothing"`.

- [ ] **Step 2: Run tests and confirm they fail**

Run: `python3 tools/test_upstream_sync.py`
Expected: FAIL (CLI not implemented).

- [ ] **Step 3: Implement**

Use `argparse` subcommands. `check` reads `.github/upstream-sync.json`, `patches-bundle.json` version, fetches tags with `git ls-remote --tags <upstream_repo>` (or `git fetch` in the workflow), computes `changed_paths` for the allowlist, parses `AppCompatibilities.kt` from the target tag via `git show <tag>:<path>`, and prints the plan as JSON:
```json
{"action":"sync","version":"1.104.0-candy-crush.1","target_tag":"v1.104.0",
 "changed_paths":["..."],"new_versions":{"com.king.candycrushsaga":["..."]}}
```
`apply` calls the guard functions, `git apply --3way`, `replace_compat_blocks`, `audit_options`, `next_version`, writes state/notes, and updates `gradle.properties`. `finalize` and `retry-info` implement the state transitions.

- [ ] **Step 4: Run tests and confirm they pass**

Run: `python3 tools/test_upstream_sync.py`
Expected: `OK`.

- [ ] **Step 5: Commit**

```bash
git add tools/upstream_sync.py tools/test_upstream_sync.py
git commit -m "feat(sync): add check, apply and finalize CLI"
```

---

### Task 6: Exact-target patch verification in `app_updates.py`

**Files:**
- Modify: `.github/scripts/app_updates.py`
- Modify: `.github/scripts/test_app_updates.py` (create if absent)

**Interfaces:**
- Add `--verify-targets <path>` CLI option: reads `{"com.king.candycrushsaga": "1.342.0.1", ...}` and for each package runs `verify(app, version, sources, ctx)`, requiring `package_ok`, `version_ok`, `cert_ok is not False`, `patch_check.exit == 0`, and no `failed` patches.
- Produces `verify_targets(targets: dict[str, str], apps: dict, ctx) -> list[dict]` and `main` returns 1 on any failure.

- [ ] **Step 1: Write the failing test**

Add a test that monkeypatches `query_sources` and `verify` to return a passing and a failing result, then asserts `verify_targets` returns one failure and `main`-level exit would be 1.

- [ ] **Step 2: Run test and confirm it fails**

Run: `python3 .github/scripts/test_app_updates.py`
Expected: FAIL for missing `verify_targets`.

- [ ] **Step 3: Implement**

Keep the existing readiness path untouched. In `main`, when `--verify-targets` is present, skip classification and call the new function. Reuse `load_inventory`, `checkout_tracker`, `query_sources`, `verify`, and the existing `ctx` setup. Write `verify-targets.json` and `verify-targets.md` into `--out`.

- [ ] **Step 4: Run test and confirm it passes**

Run: `python3 .github/scripts/test_app_updates.py`
Expected: `OK`.

- [ ] **Step 5: Commit**

```bash
git add .github/scripts/app_updates.py .github/scripts/test_app_updates.py
git commit -m "feat(sync): verify patches against the exact declared version"
```

---

### Task 7: Make the release workflow callable

**Files:**
- Modify: `.github/workflows/release.yml`

**Interfaces:**
- Adds `workflow_call` with the same `version`, `notes`, `dry_run` inputs.
- `workflow_dispatch` behaviour unchanged.

- [ ] **Step 1: Add `workflow_call`**

```yaml
on:
  workflow_dispatch:
    inputs: { ...existing... }
  workflow_call:
    inputs:
      version: { required: true, type: string }
      notes: { required: false, type: string, default: "" }
      dry_run: { required: false, type: boolean, default: false }
```

- [ ] **Step 2: Verify YAML and a dry run**

Run: `python3 -c "import yaml; yaml.safe_load(open('.github/workflows/release.yml'))"`
Expected: no output.
Run: `python3 tools/release.py 1.101.0-candy-crush.1 --dry-run`
Expected: the run completes with "dry run finished successfully".

- [ ] **Step 3: Commit**

```bash
git add .github/workflows/release.yml
git commit -m "ci: make the release workflow reusable"
```

---

### Task 8: The upstream sync workflow

**Files:**
- Create: `.github/workflows/upstream_sync.yml`

**Interfaces:**
- `workflow_dispatch` inputs: `dry_run` (boolean, default false).
- Jobs: `sync` (checkout, fetch, plan, gates, apply, commit/push), `release` (`needs: sync`, `if: needs.sync.outputs.changed == 'true'`, `uses: ./.github/workflows/release.yml`), `finalize` (`needs: [sync, release]`, `if: always() && needs.release.result == 'success'`).

- [ ] **Step 1: Write the workflow**

Permissions: `contents: write`, `packages: read`. Concurrency: `upstream-sync`, no cancel. Steps:
1. checkout `main` with `fetch-depth: 0`.
2. setup Java 21, Python 3.12.
3. fetch upstream tags from `https://github.com/hxreborn/morphe-patches`.
4. `python3 tools/upstream_sync.py check --json` → write `action`, `version`, `target_tag`,
   `changed_paths` and `changed` to `$GITHUB_OUTPUT`.
5. if `sync`: `apply`, then install the check tools (`pip install requests google-play-scraper`,
   `apkeep`, `htmlq`, `gh release download -R MorpheApp/morphe-cli -p '*-all.jar'`), run the gates
   (tests, build, bundle check, options, `app_updates.py --verify-targets` with the FlareSolverr
   service), then `git add`/commit/push.
6. if `retry`: use `retry-info` notes and skip to release.
7. if `nothing`/`blocked`: write a summary and stop (blocked fails).
8. upload `app-updates` artifacts and step summaries.
9. `sync` job outputs: `changed`, `version`, `target_tag`.

- [ ] **Step 2: Validate YAML**

Run: `python3 -c "import yaml; yaml.safe_load(open('.github/workflows/upstream_sync.yml'))"`
Expected: no output.

- [ ] **Step 3: Commit**

```bash
git add .github/workflows/upstream_sync.yml
git commit -m "ci: add the external-cron upstream sync workflow"
```

---

### Task 9: Documentation and cron instructions

**Files:**
- Modify: `docs/UPSTREAM.md`
- Modify: `docs/AUTOMATION.md`
- Modify: `AGENTS.md`
- Modify: `README.md`

- [ ] **Step 1: Document the bot**

Add to `docs/UPSTREAM.md`: how the bot decides, the allowlist, what makes it stop, the manual fallback (same checklist), and the state files.
Add to `docs/AUTOMATION.md`: the external cron request (URL, method, headers, body), the PAT requirements (fine-grained, this repo, Actions: write, 90-day expiry), and that no token is in the repo.
Add one line to `AGENTS.md` and `README.md` pointing at the automation.

- [ ] **Step 2: Check links and wording**

Run: `grep -n "upstream_sync\|cron-job" docs/UPSTREAM.md docs/AUTOMATION.md AGENTS.md README.md`
Expected: every file appears.

- [ ] **Step 3: Commit**

```bash
git add docs/UPSTREAM.md docs/AUTOMATION.md AGENTS.md README.md
git commit -m "docs: explain the upstream sync bot and cron setup"
```

---

### Task 10: End-to-end dry run and work report

**Files:**
- Create: `reports/YYYY-MM-DD-upstream-auto-sync.md` via `python3 tools/new_report.py`

- [ ] **Step 1: Run the full local tests**

Run: `python3 tools/test_upstream_sync.py && python3 .github/scripts/test_app_updates.py && python3 -m py_compile tools/upstream_sync.py .github/scripts/app_updates.py`
Expected: all pass.

- [ ] **Step 2: Push and run `upstream_sync.yml` with `dry_run=true`**

Run:
```bash
git push origin main
gh workflow run upstream_sync.yml -f dry_run=true
gh run watch "$(gh run list --workflow=upstream_sync.yml --limit 1 --json databaseId -q '.[0].databaseId')" --exit-status
```
Expected: success; summary shows the plan (today: catch-up to `v1.104.0`), no commit and no release.

- [ ] **Step 3: Write the report**

Record the root cause/feature, files, tests, the dry-run run id, and the known manual stops (shared/build/custom-file changes). Add the exact cron-job.org setup steps and the PAT requirements.

- [ ] **Step 4: Commit**

```bash
git add reports
git commit -m "docs: report the upstream auto-sync launch"
```

---

## Self-Review Notes

- Spec coverage: detection (Tasks 1–2), exact-target check (Task 6), guards (Task 2), compat (Task 3), options (Task 3), retry/no-downgrade (Task 4), CLI/workflow (Tasks 5, 7–8), cron docs (Task 9), dry run (Task 10).
- Type consistency: `plan` returns `action`/`version`/`reason`; workflow reads `needs.sync.outputs.version` and `target_tag`; `state_after_*` names match Task 4.
- Review Focus tests are placed in Tasks 2–5.
