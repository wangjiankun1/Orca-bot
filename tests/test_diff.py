"""Behavior of `python scripts/diff.py`, the weekly-inspection comparison between repository and ~/.orca/bots.

Every test runs the real script as a subprocess against throwaway folders.
"""

import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(__file__))
from helpers import make_orca_home, make_repo, simple_bot  # noqa: E402

SCRIPT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "diff.py")


class DiffTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="orca-bot-diff-")
        self.repo = os.path.join(self.tmp, "repo")
        self.orca = os.path.join(self.tmp, "orca")

    def run_diff(self):
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        return subprocess.run(
            [sys.executable, "-I", SCRIPT, "--repo", self.repo, "--orca-home", self.orca],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
        )

    def test_identical_soul_reports_ok(self):
        make_repo(self.repo, bots=[simple_bot("ioc-后端", "ioc-backend")])
        make_orca_home(self.orca, [("ioc-backend", "# ioc-后端\n\nioc-后端 的职责说明。\n\n## Never\n\n- 未经所有者批准不改动任何东西。\n")])

        result = self.run_diff()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("一致", result.stdout)

    def test_drifted_soul_is_reported_with_nonzero_exit(self):
        make_repo(self.repo, bots=[simple_bot("ioc-后端", "ioc-backend")])
        make_orca_home(self.orca, [("ioc-backend", "# ioc-后端\n\n被人改过的职责说明。\n")])

        result = self.run_diff()

        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("漂移", result.stdout)
        self.assertIn("ioc-backend", result.stdout)

    def test_bot_missing_on_machine_is_reported(self):
        make_repo(self.repo, bots=[simple_bot("ioc-后端", "ioc-backend")])
        os.makedirs(os.path.join(self.orca, "bots"))

        result = self.run_diff()

        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("实机缺失", result.stdout)

    def test_bot_only_on_machine_is_reported(self):
        make_repo(self.repo, bots=[simple_bot("ioc-后端", "ioc-backend")])
        make_orca_home(
            self.orca,
            [
                ("ioc-backend", "# ioc-后端\n\nioc-后端 的职责说明。\n\n## Never\n\n- 未经所有者批准不改动任何东西。\n"),
                ("stray", "# 流散 bot\n"),
            ],
        )

        result = self.run_diff()

        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("未登记", result.stdout)
        self.assertIn("stray", result.stdout)

    def test_group_folders_are_not_mistaken_for_bots(self):
        make_repo(self.repo, bots=[simple_bot("ioc-后端", "ioc-backend")])
        soul = "# ioc-后端\n\nioc-后端 的职责说明。\n\n## Never\n\n- 未经所有者批准不改动任何东西。\n"
        make_orca_home(self.orca, [("ioc-backend", soul)])
        os.makedirs(os.path.join(self.orca, "bots", "group-ioc"))

        result = self.run_diff()

        self.assertEqual(result.returncode, 0, result.stdout)

    def test_archived_bot_whose_folder_is_gone_is_the_expected_state(self):
        make_repo(self.repo, bots=[simple_bot("old-bot", "old", status="archived")])
        os.makedirs(os.path.join(self.orca, "bots"))

        result = self.run_diff()

        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("已归档，实机已无", result.stdout)

    def test_soul_without_a_never_section_is_reported_even_when_both_sides_match(self):
        soul = "# 有问题的 bot\n\n职责说明。\n"
        make_repo(self.repo, bots=[simple_bot("有问题的 bot", "broken", soul=soul)])
        make_orca_home(self.orca, [("broken", soul)])

        result = self.run_diff()

        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("缺少 Never 段", result.stdout)

    def test_soul_with_two_never_sections_is_reported(self):
        soul = "# 有问题的 bot\n\n职责说明。\n\n## Never\n\n- 一。\n\n## Never\n\n- 二。\n"
        make_repo(self.repo, bots=[simple_bot("有问题的 bot", "broken", soul=soul)])
        make_orca_home(self.orca, [("broken", soul)])

        result = self.run_diff()

        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("Never 段不唯一", result.stdout)


if __name__ == "__main__":
    unittest.main()
