"""Behavior of `python scripts/scaffold.py`, which generates a new scenario from the templates."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(__file__))
from helpers import make_orca_home, make_repo, write  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")
SCAFFOLD = os.path.join(SCRIPTS, "scaffold.py")
RULES = "[all] 所有人都要遵守。\n[all!lead !ui] 出了问题交给 {{lead}}。\n[ui] 原型只写自己的目录。\n"
FOLDERS = ["demo-lead", "demo-pd", "demo-be", "demo-fe", "demo-qa", "demo-rv"]
CHIEF_SOUL = "# 首席\n\n管理所有者的 bot 团队。\n\n## Never\n\n- 不改自己的红线。\n"


def run(script, *args):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.run([sys.executable, "-I", script] + list(args), capture_output=True, text=True, encoding="utf-8", env=env)


def read(repo, rel):
    with open(os.path.join(repo, rel), encoding="utf-8") as handle:
        return handle.read()


class ScaffoldTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="orca-bot-scaffold-")
        self.repo = os.path.join(self.tmp, "repo")
        make_repo(self.repo)
        write(os.path.join(self.repo, "bots", "registry.yaml"), "bots:\n  - name: 首席\n    folder: bot\n    source: chief\n")
        write(os.path.join(self.repo, "chief", "SOUL.md"), CHIEF_SOUL)
        write(os.path.join(self.repo, "rules", "business-rules.md"), RULES)
        shutil.copytree(os.path.join(ROOT, "templates"), os.path.join(self.repo, "templates"))
        self.orca = os.path.join(self.tmp, "orca")
        make_orca_home(self.orca, [("bot", CHIEF_SOUL)])

    def scaffold(self, *args):
        return run(SCAFFOLD, "--repo-dir", self.repo, *args)

    def init(self):
        return self.scaffold("init", "--scene", "demo", "--name", "示例", "--group", "示例-协同", "--apply")

    def add(self, role, name, folder, *extra):
        return self.scaffold("add", "--scene", "demo", "--role", role, "--name", name, "--dir", folder, *extra, "--apply")

    def build(self):
        results = [
            self.init(),
            self.add("lead", "demo-总管", "demo-lead"),
            self.add("product", "demo-产品", "demo-pd"),
            self.add("dev", "demo-后端", "demo-be", "--repo", "svc-api", "--repo-label", "接口服务", "--owns-contract"),
            self.add("dev", "demo-前端", "demo-fe", "--repo", "web-app", "--contract-from", "svc-api"),
            self.add("test", "demo-测试", "demo-qa"),
            self.add("review", "demo-评审", "demo-rv"),
        ]
        for result in results:
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_dry_run_writes_nothing(self):
        result = self.scaffold("init", "--scene", "demo", "--name", "示例", "--group", "示例-协同")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("以上为演练结果", result.stdout)
        self.assertFalse(os.path.exists(os.path.join(self.repo, "scenes")))

    def test_a_whole_scenario_is_generated_and_stays_consistent(self):
        self.build()

        backend = read(self.repo, "bots/demo-be/SOUL.md")
        self.assertIn("负责 接口服务 `svc-api` 的开发与自测，并维护它仓库里的 `docs/api-contract.md`", backend)
        self.assertIn("先更新本仓库的 `docs/api-contract.md`", backend)
        self.assertIn("出了问题交给 demo-总管", backend)
        self.assertIn("契约文件在 `svc-api` 仓库的 `docs/api-contract.md`", read(self.repo, "bots/demo-fe/SOUL.md"))
        self.assertIn("| `web-app` | web-app | demo-前端 |", read(self.repo, "bots/demo-lead/SOUL.md"))
        self.assertIn("- 场景包含 2 个仓库：`svc-api`、`web-app`。", read(self.repo, "bots/demo-qa/SOUL.md"))
        self.assertIn("rule_set: readonly\nscene: demo\n", read(self.repo, "bots/demo-rv/meta.yaml"))
        self.assertIn("rule_set: product\nscene: demo\n", read(self.repo, "bots/demo-pd/meta.yaml"))
        self.assertIn("  - demo-产品\n", read(self.repo, "groups/demo-team/group.yaml"))
        self.assertIn("name: demo-评审\n    folder: demo-rv\n    source: bots/demo-rv\n    status: planned", read(self.repo, "bots/registry.yaml"))
        self.assertIn("  - demo-评审\n", read(self.repo, "groups/demo-team/group.yaml"))
        scene = read(self.repo, "scenes/demo/scene.md")
        self.assertIn("| `svc-api` | 接口服务 | 待上岗调研后确认 | demo-后端 |", scene)
        self.assertIn("| demo-前端 | svc-api 的负责 bot | `svc-api/docs/api-contract.md` | |", scene)
        self.assertNotIn("（待填）", scene)

        make_orca_home(self.orca, [(folder, read(self.repo, "bots/" + folder + "/SOUL.md")) for folder in FOLDERS])
        rendered = run(os.path.join(SCRIPTS, "render.py"), "--repo", self.repo)
        diff = run(os.path.join(SCRIPTS, "diff.py"), "--repo", self.repo, "--orca-home", self.orca)
        self.assertEqual(rendered.stdout.count("一致"), 6, rendered.stdout)
        self.assertEqual(diff.returncode, 0, diff.stdout)

    def test_a_general_ui_bot_needs_no_lead_and_no_group(self):
        init = self.scaffold("init", "--scene", "uxdemo", "--name", "界面", "--no-group", "--apply")
        self.assertEqual(init.returncode, 0, init.stderr)
        added = self.scaffold("add", "--scene", "uxdemo", "--role", "ui", "--name", "uxdemo-设计", "--dir", "uxdemo-ui", "--apply")
        self.assertEqual(added.returncode, 0, added.stderr)

        soul = read(self.repo, "bots/uxdemo-ui/SOUL.md")
        self.assertIn("通用 UI 设计", soul)
        self.assertIn("uxdemo-设计", soul)
        self.assertIn("原型只写自己的目录", soul)
        self.assertIn("rule_set: ui\nscene: uxdemo\n", read(self.repo, "bots/uxdemo-ui/meta.yaml"))
        self.assertIn("这个场景不建群", read(self.repo, "scenes/uxdemo/scene.md"))
        self.assertFalse(os.path.exists(os.path.join(self.repo, "groups", "uxdemo-team")))

        make_orca_home(self.orca, [("uxdemo-ui", soul)])
        rendered = run(os.path.join(SCRIPTS, "render.py"), "--repo", self.repo)
        diff = run(os.path.join(SCRIPTS, "diff.py"), "--repo", self.repo, "--orca-home", self.orca)
        self.assertEqual(rendered.stdout.count("一致"), 1, rendered.stdout)
        self.assertEqual(diff.returncode, 0, diff.stdout)

    def test_a_bot_cannot_be_added_before_its_lead(self):
        self.init()

        result = self.add("dev", "demo-后端", "demo-be")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("先添加总管", result.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.repo, "bots", "demo-be")))

    def test_names_and_existing_files_are_protected(self):
        self.build()

        bad_name = self.add("dev", "other-后端", "demo-other")
        existing = self.add("dev", "demo-后端二", "demo-be")
        again = self.init()

        self.assertIn("以场景短名开头", bad_name.stderr)
        self.assertIn("已经存在", existing.stderr)
        self.assertIn("已经立项过", again.stderr)

    def test_a_missing_template_placeholder_is_an_error(self):
        write(os.path.join(self.repo, "templates", "scene.md"), "# {{scene_name}} 场景档案\n\n{{nothing}}\n")

        result = self.scaffold("init", "--scene", "demo", "--name", "示例", "--group", "示例-协同")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("没有填: nothing", result.stderr)
