"""Behavior of `python scripts/inspect.py`, the read-only data collection for an inspection."""

import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(__file__))
from helpers import make_orca_home, make_repo, simple_bot  # noqa: E402

SCRIPT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "inspect.py")
NOW = 1800000000000


def make_data_dir(root):
    os.makedirs(root)
    con = sqlite3.connect(os.path.join(root, "orchestration.db"))
    con.execute("create table bot_groups (id text primary key, record text)")
    con.execute("create table bot_group_messages (sequence integer primary key, group_id text, record text)")
    group = {"id": "g1", "name": "ioc-协同", "replyMode": {"kind": "mentions"}, "members": [{"botId": "b1"}, {"botId": "b2"}]}
    con.execute("insert into bot_groups values ('g1', ?)", (json.dumps(group),))
    messages = [
        {"id": "m1", "author": {"kind": "owner"}, "text": "@ioc-总管 开始", "createdAt": NOW, "turns": []},
        {"id": "m2", "author": {"kind": "bot", "id": "b1", "name": "ioc-总管"}, "text": "ioc-总管 told ioc-测试", "createdAt": NOW,
         "turns": [{"botName": "ioc-测试", "outcome": "success", "durationMs": 1000, "reply": "知悉。我已记录。"}]},
        {"id": "m3", "author": {"kind": "owner"}, "text": "@everyone 看一下", "createdAt": NOW,
         "turns": [{"botName": "ioc-总管", "outcome": "failed", "durationMs": 1200000, "reply": "太长了，无法完成。"}]},
        {"id": "old", "author": {"kind": "owner"}, "text": "很久以前", "createdAt": 1, "turns": []},
    ]
    for seq, message in enumerate(messages):
        con.execute("insert into bot_group_messages values (?, 'g1', ?)", (seq, json.dumps(message)))
    con.commit()
    con.close()
    items = sqlite3.connect(os.path.join(root, "bot-items.sqlite"))
    items.execute("create table items (number integer, title text, status text, owner_bot_id text)")
    items.execute("insert into items values (6, '行按钮改为共享', 'done', 'b1')")
    items.execute("insert into items values (7, '补索引契约', 'in_progress', 'b2')")
    items.commit()
    items.close()


def digest(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


class InspectTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="orca-bot-inspect-")
        self.repo = os.path.join(self.tmp, "repo")
        self.orca = os.path.join(self.tmp, "orca")
        self.data = os.path.join(self.tmp, "data")
        make_repo(self.repo, bots=[simple_bot("ioc-测试", "qa", meta="name: ioc-测试\nstatus: active\n")])
        make_orca_home(self.orca, [("qa", "# ioc-测试\n")])
        with open(os.path.join(self.orca, "bots", "qa", "bot.json"), "w", encoding="utf-8") as handle:
            json.dump({"id": "b2", "name": "ioc-测试"}, handle)
        with open(os.path.join(self.orca, "bots", "qa", "MEMORY.md"), "w", encoding="utf-8") as handle:
            handle.write("- 2026-12-18 主人设定：只读评审，按 P0/P1/P2 分级。\n")
        make_data_dir(self.data)

    def run_inspect(self):
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        return subprocess.run(
            [sys.executable, "-I", SCRIPT, "--repo", self.repo, "--orca-home", self.orca, "--data-dir", self.data,
             "--orca-cli", os.path.join(self.tmp, "no-orca")],
            capture_output=True, text=True, encoding="utf-8", env=env,
        )

    def test_report_lists_group_signals_items_and_memory(self):
        result = self.run_inspect()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Replies：mentions", result.stdout)
        self.assertIn("以“收到/知悉/已记下”开头的回合：1", result.stdout)
        self.assertIn("bot 之间的接力（asked 0、told 1）", result.stdout)
        self.assertIn("@everyone：1", result.stdout)
        self.assertIn("失败的回合：1", result.stdout)
        self.assertIn("超过 10 分钟的回合（含等待批准的时间）：1", result.stdout)
        self.assertIn("窗口内消息 3 条", result.stdout)  # the message dated 1 is outside the 7-day window
        self.assertIn("#7 补索引契约", result.stdout)
        self.assertNotIn("#6", result.stdout)
        self.assertIn("ioc-测试：2026-12-18 主人设定", result.stdout)
        self.assertIn("未能检查：找不到可用的 orca 命令", result.stdout)

    def test_it_reads_without_changing_the_database(self):
        path = os.path.join(self.data, "orchestration.db")
        before = digest(path)

        self.run_inspect()

        self.assertEqual(before, digest(path))
        self.assertEqual(sorted(os.listdir(self.data)), ["bot-items.sqlite", "orchestration.db"])

    def test_detail_lists_the_messages_and_turn_replies(self):
        result = subprocess.run(
            [sys.executable, "-I", SCRIPT, "--repo", self.repo, "--orca-home", self.orca, "--data-dir", self.data,
             "--orca-cli", os.path.join(self.tmp, "no-orca"), "--detail"],
            capture_output=True, text=True, encoding="utf-8",
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("[0] 所有者：@ioc-总管 开始", result.stdout)
        self.assertIn("→ ioc-测试（success，1 秒）：知悉。我已记录。", result.stdout)
        self.assertNotIn("很久以前", result.stdout.split("## 3. 群")[1].split("## 4.")[0])

    def test_missing_database_is_reported_not_hidden(self):
        empty = os.path.join(self.tmp, "empty")
        os.makedirs(empty)

        result = subprocess.run(
            [sys.executable, "-I", SCRIPT, "--repo", self.repo, "--orca-home", self.orca, "--data-dir", empty,
             "--orca-cli", os.path.join(self.tmp, "no-orca")],
            capture_output=True, text=True, encoding="utf-8",
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.count("未能检查：找不到"), 3)
