#!/usr/bin/env python
"""巡检用的只读数据收集：把一个场景的运行记录拉成一份报告，供首席 bot 对照巡检判据。

只读。不写任何文件，不改任何数据库。Orca 的数据库以只读方式打开，打不开就复制一份再读，
仍不行就在报告里写"未能检查"。权限、绑定项目、Look around 这三项只能在界面上看，本脚本不查。

用法:
  python scripts/inspect.py                      最近 7 天
  python scripts/inspect.py --since-days 3       最近 3 天

数据来源:
  ~/.orca/bots/*/bot.json、MEMORY.md、memory/      bot 的名字和记忆
  Orca 数据目录里的 orchestration.db             群的设置和群记录
  Orca 数据目录里的 bot-items.sqlite             事项
  orca 命令（找得到时）                           每个 bot 最近的问答、自动化
"""

import argparse
import datetime
import glob
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sync import read_registry, read_text  # noqa: E402

ECHO = re.compile(r"^(收到|知悉|明白|好的|已记录|已记下|已知悉|了解)")
ECHO_MAX = 200
DECIDED = re.compile(r"(主人|所有者).{0,40}(设定|决定|确认|要求|指定|明确)")
MENTION = re.compile(r"^(@\S+\s*)+")
SLOW_MS = 10 * 60 * 1000


def short(text, size=60):
    text = re.sub(r"\s+", " ", (text or "").strip())
    return text if len(text) <= size else text[:size] + "…"


def open_readonly(path):
    """以只读方式打开一个 SQLite 文件；失败时复制到临时目录再打开；仍失败返回 None。"""
    uri = "file:" + path.replace("\\", "/") + "?mode=ro"
    try:
        con = sqlite3.connect(uri, uri=True)
        con.execute("select 1")
        return con
    except sqlite3.Error:
        pass
    folder = tempfile.mkdtemp(prefix="orca-bot-inspect-")
    try:
        for suffix in ("", "-wal", "-shm"):
            if os.path.isfile(path + suffix):
                shutil.copy2(path + suffix, os.path.join(folder, os.path.basename(path) + suffix))
        return sqlite3.connect(os.path.join(folder, os.path.basename(path)))
    except (OSError, sqlite3.Error):
        return None


def load_bot_names(orca_home):
    """{bot id: 显示名}，来自各实机目录的 bot.json。"""
    names = {}
    for path in glob.glob(os.path.join(orca_home, "bots", "*", "bot.json")):
        try:
            with open(path, encoding="utf-8") as handle:
                record = json.load(handle)
        except (OSError, ValueError):
            continue
        if record.get("id") and record.get("name"):
            names[record["id"]] = record["name"]
    return names


def run_orca(orca_cli, args):
    """运行一条只读的 orca 命令并返回 JSON；找不到命令或出错时返回 None。"""
    if not orca_cli:
        return None
    try:
        result = subprocess.run(
            [orca_cli] + args + ["--json"], capture_output=True, text=True, encoding="utf-8", timeout=60
        )
    except (OSError, subprocess.SubprocessError):
        return None
    try:
        return json.loads(result.stdout)
    except ValueError:
        return None


def find_orca_cli(explicit):
    if explicit:
        return explicit if os.path.isfile(explicit) or shutil.which(explicit) else None
    for candidate in (os.environ.get("ORCA_CLI_COMMAND"), shutil.which("orca")):
        if candidate:
            return candidate
    local = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "orca", "resources", "bin", "orca.exe")
    return local if os.path.isfile(local) else None


def group_facts(data_dir, since_ms, names, group_filter, detail=False):
    """群的设置和窗口内的群记录。返回 (群列表, 未能检查的原因)。"""
    path = os.path.join(data_dir, "orchestration.db")
    if not os.path.isfile(path):
        return [], "找不到 %s" % path
    con = open_readonly(path)
    if con is None:
        return [], "打不开 %s" % path
    try:
        con.row_factory = sqlite3.Row
        groups = []
        for row in con.execute("select id, record from bot_groups"):
            record = json.loads(row["record"])
            if group_filter and record.get("name") != group_filter:
                continue
            groups.append(read_group(con, record, since_ms, names, detail))
        return groups, ""
    except (sqlite3.Error, ValueError) as error:
        return [], "读取群记录失败: %s" % error
    finally:
        con.close()


def read_group(con, record, since_ms, names, detail=False):
    group = {
        "name": record.get("name"),
        "reply": (record.get("replyMode") or {}).get("kind"),
        "members": [names.get(m.get("botId"), m.get("botId")) for m in record.get("members", [])],
        "messages": 0,
        "owner_messages": 0,
        "turns": 0,
        "failed": [],
        "slow": [],
        "echoes": [],
        "notices": [],
        "told": 0,
        "everyone": 0,
        "detail": [],
    }
    for row in con.execute("select sequence, record from bot_group_messages where group_id = ?", (record.get("id"),)):
        message = json.loads(row["record"])
        if since_ms and (message.get("createdAt") or 0) < since_ms:
            continue
        group["messages"] += 1
        author = message.get("author") or {}
        text = message.get("text") or ""
        who = "所有者" if author.get("kind") == "owner" else (author.get("name") or "")
        if detail:
            group["detail"].append("[%s] %s：%s" % (row["sequence"], who, short(text, 120)))
        if author.get("kind") == "owner":
            group["owner_messages"] += 1
            if "@everyone" in text:
                group["everyone"] += 1
        if author.get("kind") == "bot" and re.search(r"\b(asked|told)\b", text):
            if re.search(r"\btold\b", text):
                group["told"] += 1
            else:
                group["notices"].append(text)
        for turn in message.get("turns") or []:
            group["turns"] += 1
            who = turn.get("botName") or names.get(turn.get("botId"), "")
            if turn.get("outcome") not in (None, "success"):
                group["failed"].append("%s：%s" % (who, turn.get("outcome")))
            if (turn.get("durationMs") or 0) > SLOW_MS:
                group["slow"].append("%s：%d 分钟" % (who, turn["durationMs"] // 60000))
            reply = MENTION.sub("", (turn.get("reply") or "").strip())
            if reply and len(reply) <= ECHO_MAX and ECHO.match(reply):
                group["echoes"].append("%s：%s" % (who, short(reply, 30)))
            if detail and turn.get("reply"):
                group["detail"].append("    → %s（%s，%d 秒）：%s" % (
                    turn.get("botName") or who, turn.get("outcome") or "无结果", (turn.get("durationMs") or 0) // 1000, short(turn.get("reply"), 160)
                ))
    return group


def item_facts(data_dir, names):
    """未关闭的事项。返回 (事项列表, 未能检查的原因)。"""
    path = os.path.join(data_dir, "bot-items.sqlite")
    if not os.path.isfile(path):
        return [], "找不到 %s" % path
    con = open_readonly(path)
    if con is None:
        return [], "打不开 %s" % path
    try:
        con.row_factory = sqlite3.Row
        items = []
        for row in con.execute("select number, title, status, owner_bot_id from items order by number"):
            if row["status"] in ("done", "closed", "cancelled", "canceled"):
                continue
            items.append("#%s %s（%s，%s）" % (row["number"], short(row["title"], 50), row["status"], names.get(row["owner_bot_id"], "")))
        return items, ""
    except sqlite3.Error as error:
        return [], "读取事项失败: %s" % error
    finally:
        con.close()


def decided_lines(repo, orca_home):
    """各业务 bot 的记忆里，所有者定过的做法。返回 [(显示名, 行)]。"""
    found = []
    for name, folder, source_dir in read_registry(repo):
        if source_dir == "chief":
            continue
        lines = []
        memory = os.path.join(orca_home, "bots", folder, "MEMORY.md")
        if os.path.isfile(memory):
            lines += read_text(memory).splitlines()
        for path in sorted(glob.glob(os.path.join(orca_home, "bots", folder, "memory", "*.md"))):
            lines += read_text(path).splitlines()
        for line in lines:
            if not line.lstrip().startswith("#") and DECIDED.search(line):
                found.append((name, short(line.strip().lstrip("-").strip(), 160)))
    return found


def chat_facts(orca_cli, names):
    """每个 bot 最近的问答。orac 命令不可用时返回 None。"""
    data = run_orca(orca_cli, ["bot", "list"])
    if not data or not data.get("ok"):
        return None
    rows = []
    for bot in data["result"].get("bots", []):
        chats = run_orca(orca_cli, ["bot", "chats", "--bot", bot["name"]])
        home = ""
        if chats and chats.get("ok"):
            for chat in chats["result"].get("chats", []):
                if chat.get("home"):
                    home = short(chat.get("lastSaid"), 70)
        rows.append((bot["name"], "暂停" if bot.get("paused") else "启用", short(bot.get("specialty"), 50), home))
    return rows


def build_report(repo, orca_home, data_dir, since_ms, group_filter, orca_cli, detail=False):
    names = load_bot_names(orca_home)
    out = ["# 巡检数据（%s）" % datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), ""]
    missing = []
    out += ["## 1. 业务 bot 与最近的问答", ""]
    chats = chat_facts(orca_cli, names)
    if chats is None:
        out.append("- 未能检查：找不到可用的 orca 命令（可用 --orca-cli 指定）")
    else:
        for name, state, specialty, home in chats:
            out.append("- %s（%s）：%s" % (name, state, home or specialty or "暂无记录"))
    out += ["", "## 2. 记忆里所有者定过的做法（对照 SOUL，判断是否需要升格）", ""]
    decided = decided_lines(repo, orca_home)
    out += ["- %s：%s" % (name, line) for name, line in decided] or ["- 没有找到这类记录"]
    out += ["", "## 3. 群", ""]
    groups, problem = group_facts(data_dir, since_ms, names, group_filter, detail)
    if problem:
        out.append("- 未能检查：%s" % problem)
    for group in groups:
        out += [
            "### %s" % group["name"],
            "- Replies：%s；成员 %d 个：%s" % (group["reply"], len(group["members"]), "、".join(group["members"])),
            "- 窗口内消息 %d 条（所有者 %d 条）；bot 回合 %d 个" % (group["messages"], group["owner_messages"], group["turns"]),
            "- 以“收到/知悉/已记下”开头的回合：%d %s" % (len(group["echoes"]), "；".join(group["echoes"][:5])),
            "- bot 之间的接力（asked %d、told %d）" % (len(group["notices"]), group["told"]),
            "- 失败的回合：%d %s" % (len(group["failed"]), "；".join(group["failed"][:5])),
            "- 超过 10 分钟的回合（含等待批准的时间）：%d %s" % (len(group["slow"]), "；".join(group["slow"][:5])),
            "- 所有者消息里的 @everyone：%d" % group["everyone"],
            "",
        ]
        if detail:
            out += ["#### 群记录原文（窗口内，最多 400 行）", ""] + group["detail"][:400] + [""]
    out += ["## 4. 未关闭的事项", ""]
    items, problem = item_facts(data_dir, names)
    out += ["- %s" % item for item in items] or ["- 没有未关闭的事项"]
    if problem:
        out.append("- 未能检查：%s" % problem)
    out += ["", "## 5. 自动化", ""]
    automations = run_orca(orca_cli, ["automations", "list"])
    if automations is None or not automations.get("ok"):
        out.append("- 未能检查：orac 命令不可用")
    else:
        rows = automations["result"].get("automations", automations["result"].get("items", []))
        out.append("- 共 %d 个：%s" % (len(rows), "、".join(short(row.get("name", ""), 30) for row in rows) or "无"))
    out += [
        "",
        "## 6. 本脚本不查的项目",
        "",
        "- 权限、绑定项目、Look around：只能在 Orca 界面上看，请所有者确认",
        "- 仓库与实机是否一致：另运行 `python scripts/diff.py`",
        "",
    ]
    return "\n".join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description="巡检用的只读数据收集")
    parser.add_argument("--repo", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    parser.add_argument("--orca-home", default=os.path.expanduser("~/.orca"))
    parser.add_argument("--data-dir", default=os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "Orca"))
    parser.add_argument("--since-days", type=float, default=7, help="只看最近几天，0 表示全部")
    parser.add_argument("--group", help="只看这一个群")
    parser.add_argument("--orca-cli", help="orca 命令的路径；不填时自动查找")
    parser.add_argument("--detail", action="store_true", help="附上窗口内每条群记录的原文，用于核对判据 1、2、6")
    args = parser.parse_args(argv)

    since_ms = 0
    if args.since_days:
        since_ms = int((datetime.datetime.now() - datetime.timedelta(days=args.since_days)).timestamp() * 1000)
    orca_cli = find_orca_cli(args.orca_cli)
    print(build_report(args.repo, args.orca_home, args.data_dir, since_ms, args.group, orca_cli, args.detail))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
