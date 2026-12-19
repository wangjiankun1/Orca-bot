"""Behavior of `python scripts/sync.py`, which copies SOUL.md files from the repository to ~/.orca/bots.

Every test runs the real script as a subprocess against throwaway folders.
"""

import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(__file__))
from helpers import make_orca_home, make_repo, simple_bot  # noqa: E402

SCRIPT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "sync.py")


class SyncTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="orca-bot-sync-")
        self.repo = os.path.join(self.tmp, "repo")
        self.orca = os.path.join(self.tmp, "orca")

    def run_sync(self, *args):
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        return subprocess.run(
            [sys.executable, "-I", SCRIPT, "--repo", self.repo, "--orca-home", self.orca, *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
        )

    def soul_of(self, folder):
        with open(os.path.join(self.orca, "bots", folder, "SOUL.md"), encoding="utf-8") as handle:
            return handle.read()

    def test_dry_run_by_default_reports_would_write_without_touching_disk(self):
        make_repo(self.repo, bots=[simple_bot("ioc-后端", "ioc-backend")])
        make_orca_home(self.orca, [("ioc-backend", "# 旧内容\n")])

        result = self.run_sync()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("演练", result.stdout)
        self.assertIn("ioc-backend", result.stdout)
        self.assertEqual(self.soul_of("ioc-backend"), "# 旧内容\n")

    def test_apply_writes_matching_soul(self):
        make_repo(self.repo, bots=[simple_bot("ioc-后端", "ioc-backend")])
        make_orca_home(self.orca, [("ioc-backend", "# 旧内容\n")])

        result = self.run_sync("--apply")

        self.assertEqual(result.returncode, 0, result.stderr)
        with open(os.path.join(self.repo, "bots", "ioc-backend", "SOUL.md"), encoding="utf-8") as handle:
            self.assertEqual(self.soul_of("ioc-backend"), handle.read())

    def test_apply_never_touches_orca_managed_files(self):
        make_repo(self.repo, bots=[simple_bot("ioc-后端", "ioc-backend")])
        make_orca_home(self.orca, [("ioc-backend", "# 旧内容\n")])
        before = os.listdir(os.path.join(self.orca, "bots", "ioc-backend"))

        self.run_sync("--apply")

        after = os.listdir(os.path.join(self.orca, "bots", "ioc-backend"))
        self.assertEqual(sorted(before), sorted(after))
        with open(os.path.join(self.orca, "bots", "ioc-backend", "AGENTS.md"), encoding="utf-8") as handle:
            self.assertEqual(handle.read(), "# generated\n\nOrca writes this file.\n")

    def test_missing_orca_folder_is_reported_and_skipped(self):
        make_repo(self.repo, bots=[simple_bot("ioc-后端", "ioc-backend")])
        os.makedirs(os.path.join(self.orca, "bots"))

        result = self.run_sync("--apply")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("实机不存在", result.stdout)

    def test_identical_files_are_not_rewritten(self):
        make_repo(self.repo, bots=[simple_bot("ioc-后端", "ioc-backend")])
        with open(os.path.join(self.repo, "bots", "ioc-backend", "SOUL.md"), encoding="utf-8") as handle:
            current = handle.read()
        make_orca_home(self.orca, [("ioc-backend", current)])

        result = self.run_sync("--apply")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("一致", result.stdout)
        self.assertNotIn("已写入", result.stdout)

    def test_only_the_named_bot_is_synced(self):
        make_repo(
            self.repo,
            bots=[simple_bot("a-一", "a", soul="# a-一\n\n新版本一\n"), simple_bot("b-二", "b", soul="# b-二\n\n新版本二\n")],
        )
        make_orca_home(self.orca, [("a", "# a-一\n\n旧\n"), ("b", "# b-二\n\n旧\n")])

        result = self.run_sync("--apply", "--only", "b-二")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.soul_of("b"), "# b-二\n\n新版本二\n")
        self.assertEqual(self.soul_of("a"), "# a-一\n\n旧\n")

    def test_unknown_bot_name_in_only_is_rejected_before_anything_is_written(self):
        make_repo(self.repo, bots=[simple_bot("a-一", "a")])
        make_orca_home(self.orca, [("a", "# a-一\n\n旧\n")])

        result = self.run_sync("--apply", "--only", "不存在的bot")

        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("登记表里没有这些 bot: 不存在的bot", result.stderr)
        self.assertEqual(self.soul_of("a"), "# a-一\n\n旧\n")

    def test_missing_registry_exits_with_error(self):
        os.makedirs(self.repo)

        result = self.run_sync("--apply")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("找不到登记表", result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
