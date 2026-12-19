"""首席 bot 的定义放在仓库根目录的 chief/，实机目录名由 Orca 决定，两者不一定相同。
登记表用 source 字段写明定义在仓库的哪个位置。"""

import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(__file__))
from helpers import make_orca_home, make_repo, simple_bot, write  # noqa: E402

SCRIPT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "sync.py")


class ChiefLocationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="orca-bot-chief-")
        self.repo = os.path.join(self.tmp, "repo")
        self.orca = os.path.join(self.tmp, "orca")
        make_repo(self.repo, bots=[simple_bot("ioc-测试", "ioc-2")])
        write(
            os.path.join(self.repo, "bots", "registry.yaml"),
            "bots:\n  - name: 首席\n    folder: bot\n    source: chief\n",
        )
        write(os.path.join(self.repo, "chief", "SOUL.md"), "# 首席\n\n管理 bot 团队。\n")

    def run_sync(self, *args):
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        return subprocess.run(
            [sys.executable, "-I", SCRIPT, "--repo", self.repo, "--orca-home", self.orca, *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
        )

    def test_chief_definition_is_found_through_the_source_field(self):
        make_orca_home(self.orca, [("bot", "# 首席\n\n旧内容\n")])

        result = self.run_sync("--apply")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("已写入", result.stdout)
        with open(os.path.join(self.orca, "bots", "bot", "SOUL.md"), encoding="utf-8") as handle:
            self.assertEqual(handle.read(), "# 首席\n\n管理 bot 团队。\n")


if __name__ == "__main__":
    unittest.main()
