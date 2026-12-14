#!/usr/bin/env python3
"""Guards the CI wiring that keeps a flaky Maven download from failing a build.

The bundle build runs Robolectric, which downloads its Android runtime jars from
Maven Central at test time. A dropped connection there fails every test class
with `MavenArtifactFetcher` and, on a docs-only push, sends a pointless failure
mail. These assertions keep the retry wrapper and the caches wired in.
"""

from __future__ import annotations

import pathlib
import unittest

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"
RETRY_SCRIPT = ".github/scripts/run_gradle_tests.sh"
WORKFLOW_FILES = ("build_pull_request.yml", "release.yml", "upstream_sync.yml")


def load(name: str) -> dict:
    return yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))


def triggers(workflow: dict) -> dict:
    # PyYAML reads the bare key `on` as the boolean True.
    return workflow.get("on") or workflow.get(True) or {}


def run_commands(workflow: dict) -> list[str]:
    commands = []
    for job in workflow.get("jobs", {}).values():
        for step in job.get("steps", []):
            run = step.get("run")
            if isinstance(run, str):
                commands.append(run)
    return commands


def uses(workflow: dict) -> list[str]:
    actions = []
    for job in workflow.get("jobs", {}).values():
        for step in job.get("steps", []):
            if isinstance(step.get("uses"), str):
                actions.append(step["uses"])
    return actions


class WorkflowsParseTest(unittest.TestCase):
    def test_every_workflow_is_valid_yaml(self):
        for path in sorted(WORKFLOWS.glob("*.yml")):
            with self.subTest(workflow=path.name):
                self.assertIsInstance(
                    yaml.safe_load(path.read_text(encoding="utf-8")), dict
                )


class GradleInvocationTest(unittest.TestCase):
    def test_gradle_runs_through_the_retry_wrapper(self):
        for name in WORKFLOW_FILES:
            commands = run_commands(load(name))
            gradle = [
                c for c in commands if "./gradlew" in c or RETRY_SCRIPT in c
            ]
            with self.subTest(workflow=name):
                self.assertTrue(gradle, f"{name} should build the bundle")
            for command in gradle:
                with self.subTest(workflow=name, command=command.strip()):
                    self.assertIn(RETRY_SCRIPT, command)
                    self.assertNotRegex(command, r"(?m)^\s*\./gradlew")

    def test_retry_wrapper_handles_maven_download_failures(self):
        script = (ROOT / RETRY_SCRIPT).read_text(encoding="utf-8")
        self.assertIn("attempts=3", script)
        self.assertIn("MavenArtifactFetcher", script)
        self.assertIn("Received status code", script)
        self.assertRegex(script, r"sleep 30")

    def test_build_and_release_cache_gradle_and_robolectric_artifacts(self):
        for name in WORKFLOW_FILES:
            workflow = load(name)
            actions = uses(workflow)
            with self.subTest(workflow=name):
                self.assertIn("gradle/actions/setup-gradle@v6", actions)
            commands = "\n".join(run_commands(workflow))
            cache_steps = [
                step
                for job in workflow.get("jobs", {}).values()
                for step in job.get("steps", [])
                if "cache" in str(step.get("uses", ""))
                and "robolectric" in str(step.get("with", {}).get("path", ""))
            ]
            with self.subTest(workflow=name):
                self.assertTrue(
                    cache_steps, f"{name} should cache ~/.m2 Robolectric jars"
                )
                self.assertIn("~/.m2/repository/org/robolectric", cache_steps[0]["with"]["path"])


class DocsOnlyPushTest(unittest.TestCase):
    def test_build_skips_docs_only_pushes(self):
        build = load("build_pull_request.yml")
        push = triggers(build)["push"]
        ignored = push.get("paths-ignore", [])
        for pattern in ("docs/**", "reports/**", "**/*.md"):
            with self.subTest(pattern=pattern):
                self.assertIn(pattern, ignored)

    def test_release_and_sync_never_skip_on_paths(self):
        for name in ("release.yml", "upstream_sync.yml"):
            workflow = triggers(load(name))
            with self.subTest(workflow=name):
                self.assertNotIn("paths-ignore", str(workflow))


if __name__ == "__main__":
    unittest.main(verbosity=2)
