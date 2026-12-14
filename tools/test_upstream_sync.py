#!/usr/bin/env python3
"""python3 tools/test_upstream_sync.py"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import upstream_sync as us

COMPAT = '''
internal object AppCompatibilities {
    val ACALENDAR = Compatibility(
        name = "A Calendar",
        packageName = "com.acalendar",
        targets = listOf(AppTarget(version = "1.0", versionCode = 10, minSdk = 24)),
    )

    val SAGA = Compatibility(
        name = "Candy Crush Saga",
        packageName = "com.king.candycrushsaga",
        signatures = setOf(
            "aa",
        ),
        targets = listOf(
            AppTarget(version = "1.340.0.1", versionCode = 13400010, minSdk = 24),
            AppTarget(version = "1.341.2.1", versionCode = 13412010, minSdk = 24),
        ),
    )

    val SODA = Compatibility(
        name = "Candy Crush Soda Saga",
        packageName = "com.king.candycrushsodasaga",
        targets = listOf(
            AppTarget(version = "1.331.3", versionCode = 13310030, minSdk = 24),
        ),
    )
}
'''


class CoreTests(unittest.TestCase):
    def test_latest_stable_tag_ignores_dev_and_sorts_numerically(self):
        tags = ["v1.99.0", "v1.101.0", "v1.101.0-dev.2", "v1.104.0", "v1.100.0"]
        self.assertEqual(us.latest_stable_tag(tags), "v1.104.0")

    def test_latest_stable_tag_returns_none_without_stable_tags(self):
        self.assertIsNone(us.latest_stable_tag(["v1.101.0-dev.2"]))

    def test_parse_targets_reads_every_package(self):
        targets = us.parse_targets(COMPAT)
        self.assertEqual(targets["com.king.candycrushsaga"], ["1.340.0.1", "1.341.2.1"])
        self.assertEqual(targets["com.king.candycrushsodasaga"], ["1.331.3"])
        self.assertEqual(targets["com.acalendar"], ["1.0"])

    def test_newer_targets_only_returns_new_versions_for_tracked_games(self):
        upstream = {"com.king.candycrushsaga": ["1.342.0.1"], "com.other": ["9.0"]}
        local = {"com.king.candycrushsaga": ["1.341.2.1"]}
        self.assertEqual(
            us.newer_targets(upstream, local, ["com.king.candycrushsaga"]),
            {"com.king.candycrushsaga": ["1.342.0.1"]},
        )

    def test_newer_targets_ignores_older_and_equal_versions(self):
        upstream = {"com.king.candycrushsaga": ["1.340.0.1", "1.341.2.1"]}
        local = {"com.king.candycrushsaga": ["1.341.2.1"]}
        self.assertEqual(
            us.newer_targets(upstream, local, ["com.king.candycrushsaga"]), {}
        )

    def test_next_version_starts_at_1_and_increments(self):
        self.assertEqual(us.next_version("1.104.0", []), "1.104.0-candy-crush.1")
        self.assertEqual(
            us.next_version(
                "1.104.0",
                ["v1.104.0-candy-crush.1", "v1.104.0-candy-crush.2"],
            ),
            "1.104.0-candy-crush.3",
        )

    def test_load_json_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "state.json"
            path.write_text(json.dumps({"base_tag": "v1.0.0"}), encoding="utf-8")
            self.assertEqual(us.load_json(path)["base_tag"], "v1.0.0")


def make_repo(tmp: str):
    """Fork at upstream base, plus one fork-owned file; upstream moved on to a new tag."""
    repo = Path(tmp)
    us.git(repo, "init", "-q")
    us.git(repo, "config", "user.email", "t@example.com")
    us.git(repo, "config", "user.name", "T")
    (repo / "app").mkdir()
    (repo / "app" / "safe.kt").write_text("base\n")
    (repo / "shared").mkdir()
    (repo / "shared" / "helper.kt").write_text("base\n")
    us.git(repo, "add", ".")
    us.git(repo, "commit", "-qm", "base")
    us.git(repo, "tag", "v1.0.0")

    # Upstream target commit, kept reachable through the tag.
    (repo / "app" / "safe.kt").write_text("upstream\n")
    (repo / "shared" / "helper.kt").write_text("upstream\n")
    us.git(repo, "add", ".")
    us.git(repo, "commit", "-qm", "upstream")
    us.git(repo, "tag", "v1.1.0")

    # Fork main: back to base, then add its own file.
    us.git(repo, "reset", "--hard", "-q", "v1.0.0")
    (repo / "app" / "custom.kt").write_text("fork\n")
    us.git(repo, "add", ".")
    us.git(repo, "commit", "-qm", "fork")
    return repo, "v1.0.0", "v1.1.0"


class GuardTests(unittest.TestCase):
    def test_changed_paths_are_limited_to_allowlist(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo, base, target = make_repo(tmp)
            self.assertEqual(us.changed_paths(repo, base, target, ["app"]), ["app/safe.kt"])

    def test_fork_owned_paths_are_derived_from_base(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo, base, _ = make_repo(tmp)
            self.assertEqual(us.fork_owned_paths(repo, base, ["app"]), ["app/custom.kt"])

    def test_fork_owned_paths_always_include_the_baseline(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo, base, _ = make_repo(tmp)
            owned = us.fork_owned_paths(
                repo, base, ["app"], baseline=["app/unchanged.kt"]
            )
            self.assertIn("app/custom.kt", owned)
            self.assertIn("app/unchanged.kt", owned)

    def test_fork_owned_paths_never_include_the_compat_table(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo, base, _ = make_repo(tmp)
            self.assertEqual(
                us.fork_owned_paths(repo, base, [us.COMPAT_PATH]), []
            )

    def test_shared_change_produces_a_stop_reason(self):
        config = {
            "allowlist": ["app", "shared"],
            "shared_guard": {"prefixes": ["shared/"], "exceptions": []},
        }
        reasons = us.guard_changes(["app/safe.kt", "shared/helper.kt"], [], config)
        self.assertTrue(any("shared" in r for r in reasons), reasons)

    def test_fork_owned_change_produces_a_stop_reason(self):
        config = {"allowlist": ["app"], "shared_guard": {"prefixes": [], "exceptions": []}}
        reasons = us.guard_changes(["app/custom.kt"], ["app/custom.kt"], config)
        self.assertTrue(any("fork-owned" in r for r in reasons), reasons)

    def test_build_files_are_applied_not_blocked(self):
        config = {"allowlist": ["app"], "shared_guard": {"prefixes": [], "exceptions": []}}
        reasons = us.guard_changes([], [], config, all_changed=["gradle/libs.versions.toml"])
        self.assertEqual(reasons, [])

    def test_shared_exception_is_not_a_stop_reason(self):
        config = {
            "allowlist": ["app"],
            "shared_guard": {"prefixes": ["shared/"], "exceptions": ["shared/kept.kt"]},
        }
        reasons = us.guard_changes([], [], config, all_changed=["shared/kept.kt"])
        self.assertEqual(reasons, [])

    def test_clean_change_has_no_reasons(self):
        config = {"allowlist": ["app"], "shared_guard": {"prefixes": ["shared/"], "exceptions": []}}
        self.assertEqual(us.guard_changes(["app/safe.kt"], ["app/custom.kt"], config), [])

    def test_assert_baseline_lists_missing_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "present.kt").write_text("x\n")
            us.assert_baseline(repo, ["present.kt"])
            with self.assertRaises(SystemExit) as ctx:
                us.assert_baseline(repo, ["present.kt", "missing.kt"])
            self.assertIn("missing.kt", str(ctx.exception))


class CompatTests(unittest.TestCase):
    def test_replace_compat_only_touches_the_named_blocks(self):
        upstream = COMPAT.replace("1.341.2.1", "1.342.2.4").replace("1.331.3", "1.333.1")
        result = us.replace_compat_blocks(COMPAT, upstream, ["com.king.candycrushsaga"])
        self.assertIn('AppTarget(version = "1.342.2.4"', result)
        self.assertIn('AppTarget(version = "1.331.3"', result)  # soda untouched
        self.assertIn('packageName = "com.acalendar"', result)
        self.assertIn('AppTarget(version = "1.0"', result)

    def test_replace_compat_handles_different_line_counts(self):
        upstream = COMPAT.replace(
            '        packageName = "com.king.candycrushsaga",',
            '        packageName = "com.king.candycrushsaga",\n        appIconColor = 0x123456,',
        ).replace("1.341.2.1", "1.342.2.4")
        result = us.replace_compat_blocks(
            COMPAT, upstream,
            ["com.king.candycrushsaga", "com.king.candycrushsodasaga", "com.acalendar"],
        )
        self.assertEqual(result.count("val SAGA"), 1)
        self.assertEqual(result.count("val SODA"), 1)
        self.assertEqual(result.count("val ACALENDAR"), 1)
        self.assertIn("appIconColor = 0x123456", result)
        parsed = us.parse_targets(result)
        self.assertEqual(parsed["com.king.candycrushsaga"], ["1.340.0.1", "1.342.2.4"])
        self.assertEqual(parsed["com.king.candycrushsodasaga"], ["1.331.3"])
        self.assertEqual(parsed["com.acalendar"], ["1.0"])

    def test_replace_compat_stops_when_a_block_is_missing(self):
        with self.assertRaises(SystemExit):
            us.replace_compat_blocks(COMPAT, COMPAT, ["com.example.missing"])

    def test_audit_options_reports_a_removed_option(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            config = us.load_json(Path("tools/upstream_sync.json"))
            for rel in config["custom_options"]:
                (repo / rel).parent.mkdir(parents=True, exist_ok=True)
                (repo / rel).write_text("// changed\n", encoding="utf-8")
            problems = us.audit_options(repo, config)
            self.assertEqual(len(problems), 3)

    def test_audit_options_accepts_the_real_files(self):
        config = us.load_json(Path("tools/upstream_sync.json"))
        self.assertEqual(us.audit_options(Path("."), config), [])

    def test_write_notes_includes_version_and_button(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "notes.md"
            us.write_notes(
                path,
                version="1.104.0-candy-crush.1",
                target_tag="v1.104.0",
                changed=["patches/x.kt"],
                new_versions={"com.king.candycrushsaga": ["1.342.2.4"]},
            )
            text = path.read_text(encoding="utf-8")
            self.assertIn("1.104.0-candy-crush.1", text)
            self.assertIn("v1.104.0", text)
            self.assertIn("morphe.software", text)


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
        state = {"base_tag": "v1.101.0", "pending_version": "1.104.0-candy-crush.1",
                 "target_tag": "v1.104.0", "attempts": 1}
        cleared, stale = us.state_without_stale_pending(state, "1.104.0-candy-crush.2")
        self.assertTrue(stale)
        self.assertIsNone(cleared["pending_version"])
        self.assertEqual(cleared["base_tag"], "v1.104.0")

    def test_manual_newer_release_does_not_wedge_the_next_sync(self):
        state = {"base_tag": "v1.101.0", "pending_version": "1.104.0-candy-crush.1",
                 "target_tag": "v1.104.0", "attempts": 1}
        result = us.plan(state, "1.104.0-candy-crush.2", "v1.105.0",
                         {"com.king.candycrushsaga": ["1.343.0.1"]}, [])
        self.assertEqual(result["action"], "sync")

    def test_state_without_stale_pending_keeps_an_unpublished_pending(self):
        state = {"base_tag": "v1.101.0", "pending_version": "1.104.0-candy-crush.1",
                 "target_tag": "v1.104.0", "attempts": 1}
        kept, stale = us.state_without_stale_pending(state, "1.101.0-candy-crush.1")
        self.assertFalse(stale)
        self.assertEqual(kept["pending_version"], "1.104.0-candy-crush.1")

    def test_state_after_sync_records_pending(self):
        state = {"base_tag": "v1.101.0", "pending_version": None, "target_tag": None, "attempts": 0}
        updated = us.state_after_sync(state, "v1.104.0", "1.104.0-candy-crush.1")
        self.assertEqual(updated["pending_version"], "1.104.0-candy-crush.1")
        self.assertEqual(updated["target_tag"], "v1.104.0")
        self.assertEqual(updated["base_tag"], "v1.101.0")

    def test_state_after_success_advances_base(self):
        state = {"base_tag": "v1.101.0", "pending_version": "1.104.0-candy-crush.1",
                 "target_tag": "v1.104.0", "attempts": 0}
        updated = us.state_after_success(state)
        self.assertEqual(updated["base_tag"], "v1.104.0")
        self.assertIsNone(updated["pending_version"])
        self.assertIsNone(updated["target_tag"])

    def test_state_after_attempt_increments(self):
        state = {"base_tag": "v1.101.0", "pending_version": "1.104.0-candy-crush.1", "attempts": 1}
        self.assertEqual(us.state_after_attempt(state)["attempts"], 2)


def make_cli_repo(tmp: str) -> Path:
    repo = Path(tmp)
    us.git(repo, "init", "-q")
    us.git(repo, "config", "user.email", "t@example.com")
    us.git(repo, "config", "user.name", "T")
    (repo / "app").mkdir()
    (repo / "app" / "safe.kt").write_text("base\n")
    (repo / "spotless").mkdir()
    (repo / "spotless" / "base.txt").write_text("base\n")
    compat = repo / us.COMPAT_PATH
    compat.parent.mkdir(parents=True)
    compat.write_text(COMPAT, encoding="utf-8")
    us.git(repo, "add", ".")
    us.git(repo, "commit", "-qm", "base")
    us.git(repo, "tag", "v1.0.0")

    (repo / "app" / "safe.kt").write_text("upstream\n")
    (repo / "spotless" / "extra.txt").write_text("upstream\n")
    compat.write_text(COMPAT.replace("1.341.2.1", "1.342.0.1"), encoding="utf-8")
    us.git(repo, "add", ".")
    us.git(repo, "commit", "-qm", "upstream")
    us.git(repo, "tag", "v1.1.0")

    us.git(repo, "reset", "--hard", "-q", "v1.0.0")
    (repo / ".github").mkdir()
    (repo / ".github" / "upstream-sync.json").write_text(
        json.dumps({"base_tag": "v1.0.0", "pending_version": None,
                    "target_tag": None, "attempts": 0}),
        encoding="utf-8",
    )
    (repo / "patches-bundle.json").write_text(
        json.dumps({"version": "1.0.0-candy-crush.1"}), encoding="utf-8"
    )
    (repo / "gradle.properties").write_text("version = 1.0.0-candy-crush.1\n",
                                            encoding="utf-8")
    us.git(repo, "add", ".")
    us.git(repo, "commit", "-qm", "fork state")
    return repo


CLI_CONFIG = {
    "games": {"com.king.candycrushsaga": "Candy Crush Saga"},
    "allowlist": ["app"],
    "shared_guard": {"prefixes": [], "exceptions": []},
    "fork_owned_baseline": [],
    "build_files": [],
    "custom_options": {},
}


class CliTests(unittest.TestCase):
    def test_run_check_reports_sync_with_candidate_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_cli_repo(tmp)
            state = us.load_json(repo / us.STATE_PATH)
            result = us.run_check(repo, CLI_CONFIG, state, "1.0.0-candy-crush.1")
            self.assertEqual(result["action"], "sync")
            self.assertEqual(result["version"], "1.1.0-candy-crush.1")
            self.assertEqual(result["changed_paths"], ["app/safe.kt"])
            self.assertEqual(
                result["new_versions"], {"com.king.candycrushsaga": ["1.342.0.1"]}
            )
            self.assertEqual(
                result["targets"], {"com.king.candycrushsaga": "1.342.0.1"}
            )

    def test_run_check_is_nothing_when_base_equals_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_cli_repo(tmp)
            state = us.load_json(repo / us.STATE_PATH)
            state["base_tag"] = "v1.1.0"
            result = us.run_check(repo, CLI_CONFIG, state, "1.1.0-candy-crush.1")
            self.assertEqual(result["action"], "nothing")

    def test_run_apply_updates_tree_compat_and_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_cli_repo(tmp)
            state = us.load_json(repo / us.STATE_PATH)
            result = us.run_apply(repo, CLI_CONFIG, state, "v1.1.0", "1.1.0-candy-crush.1")
            self.assertEqual((repo / "app" / "safe.kt").read_text(), "upstream\n")
            compat = (repo / us.COMPAT_PATH).read_text()
            self.assertIn('AppTarget(version = "1.342.0.1"', compat)
            new_state = us.load_json(repo / us.STATE_PATH)
            self.assertEqual(new_state["pending_version"], "1.1.0-candy-crush.1")
            self.assertEqual(new_state["base_tag"], "v1.0.0")
            self.assertTrue((repo / us.NOTES_PATH).is_file())
            self.assertIn("version = 1.1.0-candy-crush.1",
                          (repo / "gradle.properties").read_text())
            # The apply result and notes must report the versions this sync added.
            self.assertEqual(
                result["new_versions"], {"com.king.candycrushsaga": ["1.342.0.1"]}
            )
            self.assertIn(us.COMPAT_PATH, result["changed_paths"])
            self.assertIn(us.COMPAT_PATH, (repo / us.NOTES_PATH).read_text())

    def test_run_apply_does_not_mark_the_compat_table_as_fork_owned(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_cli_repo(tmp)
            state = us.load_json(repo / us.STATE_PATH)
            us.run_apply(repo, CLI_CONFIG, state, "v1.1.0", "1.1.0-candy-crush.1")
            # The fork keeps the other apps' entries at base, so the file always
            # differs from upstream; it must never block the next sync.
            self.assertNotIn(
                us.COMPAT_PATH,
                us.fork_owned_paths(repo, "v1.0.0", [us.COMPAT_PATH], baseline=[]),
            )

    def test_apply_patch_handles_binary_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            us.git(repo, "init", "-q")
            us.git(repo, "config", "user.email", "t@example.com")
            us.git(repo, "config", "user.name", "T")
            blob = repo / "blob.bin"
            blob.write_bytes(b"\x00\x01\x02base")
            us.git(repo, "add", ".")
            us.git(repo, "commit", "-qm", "base")
            us.git(repo, "tag", "v1.0.0")
            blob.write_bytes(b"\x00\x01\x02upstream")
            us.git(repo, "add", ".")
            us.git(repo, "commit", "-qm", "upstream")
            us.git(repo, "tag", "v1.1.0")
            us.git(repo, "reset", "--hard", "-q", "v1.0.0")
            us.apply_patch(repo, "v1.0.0", "v1.1.0", ["blob.bin"])
            self.assertEqual(blob.read_bytes(), b"\x00\x01\x02upstream")

    def test_run_check_clears_a_published_pending(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_cli_repo(tmp)
            us.git(repo, "tag", "v1.1.0-candy-crush.2")
            (repo / us.STATE_PATH).write_text(json.dumps({
                "base_tag": "v1.0.0", "pending_version": "1.1.0-candy-crush.1",
                "target_tag": "v1.1.0", "attempts": 1,
            }), encoding="utf-8")
            (repo / "patches-bundle.json").write_text(
                json.dumps({"version": "1.1.0-candy-crush.2"}), encoding="utf-8"
            )
            state = us.load_json(repo / us.STATE_PATH)
            result = us.run_check(repo, CLI_CONFIG, state, "1.1.0-candy-crush.2")
            self.assertEqual(result["action"], "nothing")
            new_state = us.load_json(repo / us.STATE_PATH)
            self.assertIsNone(new_state["pending_version"])
            self.assertEqual(new_state["base_tag"], "v1.1.0")

    def test_run_apply_includes_a_build_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_cli_repo(tmp)
            config = {**CLI_CONFIG, "build_files": ["spotless"]}
            state = us.load_json(repo / us.STATE_PATH)
            us.run_apply(repo, config, state, "v1.1.0", "1.1.0-candy-crush.1")
            self.assertTrue((repo / "spotless" / "extra.txt").is_file())

    def test_run_finalize_advances_base_and_clears_pending(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_cli_repo(tmp)
            (repo / us.STATE_PATH).write_text(json.dumps({
                "base_tag": "v1.0.0", "pending_version": "1.1.0-candy-crush.1",
                "target_tag": "v1.1.0", "attempts": 0,
            }), encoding="utf-8")
            (repo / "patches-bundle.json").write_text(
                json.dumps({"version": "1.1.0-candy-crush.1"}), encoding="utf-8"
            )
            us.run_finalize(repo)
            state = us.load_json(repo / us.STATE_PATH)
            self.assertEqual(state["base_tag"], "v1.1.0")
            self.assertIsNone(state["pending_version"])

    def test_run_finalize_refuses_when_no_release_was_published(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_cli_repo(tmp)
            (repo / us.STATE_PATH).write_text(json.dumps({
                "base_tag": "v1.0.0", "pending_version": "1.1.0-candy-crush.1",
                "target_tag": "v1.1.0", "attempts": 0,
            }), encoding="utf-8")
            with self.assertRaises(SystemExit) as ctx:
                us.run_finalize(repo)
            self.assertIn("not published", str(ctx.exception))
            state = us.load_json(repo / us.STATE_PATH)
            self.assertEqual(state["pending_version"], "1.1.0-candy-crush.1")
            self.assertEqual(state["base_tag"], "v1.0.0")

    def test_record_attempt_caps_at_three(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_cli_repo(tmp)
            (repo / us.STATE_PATH).write_text(json.dumps({
                "base_tag": "v1.0.0", "pending_version": "1.1.0-candy-crush.1",
                "target_tag": "v1.1.0", "attempts": 2,
            }), encoding="utf-8")
            us.run_record_attempt(repo)
            self.assertEqual(us.load_json(repo / us.STATE_PATH)["attempts"], 3)
            us.run_record_attempt(repo)
            self.assertEqual(us.load_json(repo / us.STATE_PATH)["attempts"], 3)

    def test_main_check_prints_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_cli_repo(tmp)
            config = Path(tmp) / "config.json"
            config.write_text(json.dumps(CLI_CONFIG), encoding="utf-8")
            done = subprocess.run(
                [sys.executable, str(Path("tools/upstream_sync.py")),
                 "--repo", str(repo), "--config", str(config), "check", "--json"],
                capture_output=True, text=True,
            )
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(json.loads(done.stdout)["action"], "sync")


if __name__ == "__main__":
    unittest.main()
