"""Behavior of `python scripts/render.py`, which generates the team-rules block of each business bot's SOUL.md."""

import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(__file__))
from helpers import make_orca_home, make_repo, simple_bot, write  # noqa: E402

SCRIPTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts")
RENDER = os.path.join(SCRIPTS, "render.py")
DIFF = os.path.join(SCRIPTS, "diff.py")

RULES = (
    "# 规则\n\n"
    "[all] 所有人都要遵守。\n"
    "[all!readonly] 写代码的才要遵守。\n"
    "[lead] 只有总管要遵守。\n"
    "[all!lead] 出了问题交给 {{lead}}。\n"
)


def soul_with_block(name, block):
    return (
        "# %s\n\n%s 的职责说明。\n\n## 团队规则\n\n以下规则对所有 bot 生效。\n\n"
        "<!-- 团队规则：由 scripts/render.py 从 rules/business-rules.md 生成，不要手改。 -->\n"
        "%s<!-- 团队规则结束 -->\n\n## Never\n\n- 未经所有者批准不改动任何东西。\n" % (name, name, block)
    )


def bot(name, slug, rule_set, block="- 旧的规则。\n", scene="demo"):
    meta = "name: %s\nagent: claude\npermission: ask\nrule_set: %s\nscene: %s\nstatus: active\n" % (name, rule_set, scene)
    return simple_bot(name, slug, soul=soul_with_block(name, block), meta=meta)


def lead_bot(name="demo-总管"):
    return bot(name, "lead", "lead")


def run(script, *args):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.run(
        [sys.executable, "-I", script] + list(args), capture_output=True, text=True, encoding="utf-8", env=env
    )


def read_repo_file(repo, slug):
    with open(os.path.join(repo, "bots", slug, "SOUL.md"), encoding="utf-8") as handle:
        return handle.read()


def generated_block(soul):
    return soul.split("不要手改。 -->\n")[1].split("<!-- 团队规则结束 -->")[0]


class RenderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="orca-bot-render-")
        self.repo = os.path.join(self.tmp, "repo")
        self.orca = os.path.join(self.tmp, "orca")

    def make(self, bots):
        make_repo(self.repo, bots=bots)
        write(os.path.join(self.repo, "rules", "business-rules.md"), RULES)

    def test_dry_run_reports_pending_without_writing(self):
        self.make([lead_bot(), bot("demo-开发", "dev", "dev")])

        result = run(RENDER, "--repo", self.repo)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("待生成（演练，未改动）", result.stdout)
        self.assertIn("- 旧的规则。", read_repo_file(self.repo, "dev"))

    def test_apply_generates_the_lines_that_match_the_rule_set_and_resolve_the_lead(self):
        lead = bot("demo-总管", "lead", "lead")
        dev = bot("demo-开发", "dev", "dev")
        readonly = bot("demo-测试", "qa", "readonly")
        self.make([lead, dev, readonly])

        result = run(RENDER, "--repo", self.repo, "--apply")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            generated_block(read_repo_file(self.repo, "lead")),
            "- 所有人都要遵守。\n- 写代码的才要遵守。\n- 只有总管要遵守。\n",
        )
        self.assertEqual(
            generated_block(read_repo_file(self.repo, "dev")),
            "- 所有人都要遵守。\n- 写代码的才要遵守。\n- 出了问题交给 demo-总管。\n",
        )
        self.assertEqual(
            generated_block(read_repo_file(self.repo, "qa")),
            "- 所有人都要遵守。\n- 出了问题交给 demo-总管。\n",
        )
        self.assertIn("## Never", read_repo_file(self.repo, "qa"))

    def test_second_run_is_consistent_and_diff_passes(self):
        self.make([lead_bot(), bot("demo-开发", "dev", "dev")])
        run(RENDER, "--repo", self.repo, "--apply")
        make_orca_home(self.orca, [("lead", read_repo_file(self.repo, "lead")), ("dev", read_repo_file(self.repo, "dev"))])

        again = run(RENDER, "--repo", self.repo)
        diff = run(DIFF, "--repo", self.repo, "--orca-home", self.orca)

        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertEqual(again.stdout.count("一致"), 2)
        self.assertEqual(diff.returncode, 0, diff.stdout)

    def test_diff_reports_a_block_that_differs_from_the_single_source(self):
        self.make([lead_bot(), bot("demo-开发", "dev", "dev", block="- 被人手改过的规则。\n")])
        make_orca_home(self.orca, [("lead", read_repo_file(self.repo, "lead")), ("dev", read_repo_file(self.repo, "dev"))])

        result = run(DIFF, "--repo", self.repo, "--orca-home", self.orca)

        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("规则块", result.stdout)

    def test_heading_without_markers_is_a_problem(self):
        soul = "# demo-开发\n\n## 团队规则\n\n- 手写的规则。\n\n## Never\n\n- 未经所有者批准不改动任何东西。\n"
        self.make([lead_bot(), simple_bot("demo-开发", "dev", soul=soul, meta="name: demo-开发\nrule_set: dev\nscene: demo\n")])

        result = run(RENDER, "--repo", self.repo)

        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("没有生成标记", result.stdout)

    def test_missing_rule_set_is_reported(self):
        soul = soul_with_block("demo-开发", "- 旧的规则。\n")
        self.make([simple_bot("demo-开发", "dev", soul=soul, meta="name: demo-开发\n")])

        result = run(RENDER, "--repo", self.repo)

        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("缺少 rule_set", result.stdout)

    def test_a_scene_without_a_lead_is_reported(self):
        self.make([bot("demo-开发", "dev", "dev")])

        result = run(RENDER, "--repo", self.repo)

        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("没有总管", result.stdout)
