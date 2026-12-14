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


if __name__ == "__main__":
    unittest.main()
