#!/usr/bin/env python3
# MISE description="Test workspace setup with local Git and mise fixtures"
# MISE tools={python = "3.15.3", jq = "1.8.2"}
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

TASKS = pathlib.Path(__file__).resolve().parents[1]


class SetupTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = pathlib.Path(temp.name).resolve()
        self.workspace = self.root / "workspace"
        helper = self.workspace / "mise-tasks" / ".lib"
        helper.mkdir(parents=True)
        shutil.copyfile(TASKS / ".lib" / "polyrepo.sh", helper / "polyrepo.sh")
        self.git("init", "--quiet", str(self.workspace))

    def git(self, *args: str) -> None:
        subprocess.run(["git", *args], cwd=self.root, capture_output=True, check=True, timeout=30)

    def setup_task(self, name: str, **env: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["bash", str(TASKS / "setup" / f"{name}.sh")],
            cwd=self.workspace,
            env={
                **os.environ,
                "MISE_CONFIG_ROOT": str(self.workspace),
                "MISE_ORIGINAL_CWD": str(self.workspace),
                "SETUP_CLONE_ATTEMPTS": "1",
                **env,
            },
            capture_output=True,
            text=True,
            timeout=30,
        )

    def test_hook_preferences_upgrade_the_legacy_default(self) -> None:
        (self.workspace / ".gitignore").write_text("poly.local.toml\n")
        preferences = self.workspace / "poly.local.toml"
        latest = '[hook_preferences]\nchannels = ["npm", "system"]\n'
        legacy = '[hook_preferences]\nchannels = ["system"]\n'
        custom = '[hook_preferences]\nchannels = ["system", "npm"]\n'
        for current, expected in (("", latest), (legacy, latest), (custom, custom)):
            with self.subTest(current=current):
                preferences.write_text(current)
                subprocess.run(
                    [sys.executable, str(TASKS / ".lib" / "hook_preferences.py"), str(self.workspace)],
                    capture_output=True,
                    check=True,
                    timeout=30,
                )
                self.assertEqual(preferences.read_text(), expected)

    def test_completed_empty_clones_survive_offline_rerun(self) -> None:
        for remote_name in ("origin", "upstream"):
            with self.subTest(remote_name=remote_name):
                source = self.root / f"{remote_name}.git"
                self.git("init", "--quiet", "--bare", "--initial-branch=main", str(source))
                (self.workspace / "repos.txt").write_text(f"{remote_name} {source}\n")
                first = self.setup_task(
                    "clone",
                    GIT_CONFIG_COUNT="1",
                    GIT_CONFIG_KEY_0="clone.defaultRemoteName",
                    GIT_CONFIG_VALUE_0=remote_name,
                )
                self.assertEqual(first.returncode, 0, first.stderr)
                source.rename(source.with_suffix(".offline"))

                second = self.setup_task("clone")

                self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
                self.assertEqual(second.stdout.split(), [remote_name, "already", "cloned"])

    def test_discovery_errors_are_reported_and_later_tasks_still_run(self) -> None:
        (self.workspace / "mise.toml").write_text('[tasks.setup]\nrun = "touch root-ran"\n')
        (self.workspace / "repos.txt").write_text("broken unused\ninherited unused\nlocal unused\n")
        for repo in ("broken", "inherited", "local"):
            (self.workspace / repo).mkdir()
        (self.workspace / "broken" / "mise.toml").write_text("[tasks.\n")
        (self.workspace / "local" / "mise.toml").write_text('[tasks.setup]\nrun = "touch local-ran"\n')

        result = self.setup_task("subrepos")

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("broken: could not list mise tasks", result.stderr.splitlines())
        self.assertIn("setup FAILED in: broken", result.stderr.splitlines())
        self.assertEqual(result.stdout.count("Running setup in local..."), 1)
        self.assertEqual(list(self.workspace.rglob("*-ran")), [self.workspace / "local" / "local-ran"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
