#!/usr/bin/env python3
"""python3 tools/test_upstream_sync.py"""

import json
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


if __name__ == "__main__":
    unittest.main()
