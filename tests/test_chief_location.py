"""首席 bot 的定义放在仓库根目录的 chief/，而不是 bots/ 下。同步脚本要能找到它。"""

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
        write(os.path.join(self.repo, "bots", "registry.yaml"), "bots:\n  - name: 首席\n    folder: chief\n")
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

    def test_chief_soul_is_found_in_the_repo_root_chief_folder(self):
        make_orca_home(self.orca, [("chief", "# 首席\n\n旧内容\n")])

        result = self.run_sync()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("待写入", result.stdout)
        self.assertNotIn("仓库缺少 SOUL.md", result.stdout)


if __name__ == "__main__":
    unittest.main()
