#!/usr/bin/env python
"""每周巡检用：比对仓库与 Orca 的 bot 目录，报告不一致的地方。

只读，不写入任何文件。发现问题时退出码为 1，全部一致时为 0。

用法:
  python scripts/diff.py

检查四类差异:
  漂移       仓库和实机都有这个 bot，但 SOUL.md 内容不同
  实机缺失   仓库登记了，实机的 ~/.orca/bots/ 下没有对应目录
  尚未创建   登记表里 status 是 planned、实机还没有这个 bot；不算问题
  未登记     实机上有带 SOUL.md 的目录，仓库登记表里没有（群聊目录没有 SOUL.md，不计）
  规则块     业务 bot 的 SOUL.md 里生成的团队规则，与 rules/business-rules.md 不一致

权限模式、绑定项目、Look around 这几项不在 bot 目录里，本脚本不检查，见 docs/runbooks/inspection.md。
"""

import io
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sync import read_registry, read_text, same_text, soul_path  # noqa: E402
from render import block_problem  # noqa: E402


def find_unregistered(repo, orca_home, registered):
    """实机上有 SOUL.md、但登记表里没有的目录。群聊目录是空的或没有 SOUL.md，跳过。"""
    bots_dir = os.path.join(orca_home, "bots")
    if not os.path.isdir(bots_dir):
        return []
    names = set()
    for entry in os.listdir(bots_dir):
        if entry in registered:
            continue
        if os.path.isfile(os.path.join(bots_dir, entry, "SOUL.md")):
            names.add(entry)
    return sorted(names)


def meta_status(meta_text):
    """从 meta.yaml 里读 status，例如 planned、active、archived。没有这一行时返回空串。"""
    for line in meta_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("status:"):
            return stripped.split(":", 1)[1].split("#", 1)[0].strip().strip("\"'")
    return ""


def never_section_problem(text):
    """SOUL.md 必须恰好有一个 ## Never 段，里面至少有一条红线。返回问题描述，没有问题返回空串。"""
    count = sum(1 for line in text.splitlines() if line.strip() == "## Never")
    if count == 0:
        return "缺少 Never 段"
    if count > 1:
        return "Never 段不唯一"
    body = text.split("## Never", 1)[1]
    following = re.split(r"^## ", body, maxsplit=1, flags=re.MULTILINE)[0]
    if not any(line.strip().startswith("- ") for line in following.splitlines()):
        return "Never 段里没有红线"
    return ""


def inspect(repo, orca_home):
    """返回 (行列表, 问题数)。"""
    rows = []
    problems = 0
    entries = read_registry(repo)
    registered = {folder for _, folder, _ in entries}
    for name, folder, source_dir in entries:
        source = soul_path(repo, source_dir)
        meta_path = os.path.join(repo, source_dir, "meta.yaml")
        target_dir = os.path.join(orca_home, "bots", folder)
        target = os.path.join(target_dir, "SOUL.md")
        on_machine = os.path.isfile(target)
        status = meta_status(read_text(meta_path)) if os.path.isfile(meta_path) else ""
        archived = status == "archived"
        if archived and not on_machine:
            rows.append("%s (%s): 已归档，实机已无" % (name, folder))
        elif status == "planned" and not on_machine:
            rows.append("%s (%s): 已登记，尚未创建" % (name, folder))
        elif archived and on_machine:
            if os.path.isfile(source) and same_text(read_text(source), read_text(target)):
                rows.append("%s (%s): 已归档，但实机仍在" % (name, folder))
            else:
                rows.append("%s (%s): 已归档，但实机仍在，且 SOUL.md 与仓库不同" % (name, folder))
            problems += 1
        elif not on_machine:
            rows.append("%s (%s): 实机缺失" % (name, folder))
            problems += 1
        elif not os.path.isfile(source):
            rows.append("%s (%s): 仓库缺少 SOUL.md" % (name, folder))
            problems += 1
        elif not same_text(read_text(source), read_text(target)):
            rows.append("%s (%s): 漂移，SOUL.md 与仓库不同" % (name, folder))
            problems += 1
        else:
            issue = never_section_problem(read_text(source))
            if not issue:
                issue = block_problem(repo, source_dir, read_text(source), entries)
            if issue:
                rows.append("%s (%s): 一致，但 SOUL.md %s" % (name, folder, issue))
                problems += 1
            else:
                rows.append("%s (%s): 一致" % (name, folder))
    for folder in find_unregistered(repo, orca_home, registered):
        rows.append("(%s): 未登记，实机有这个 bot 但仓库登记表里没有" % folder)
        problems += 1
    return rows, problems


def main(argv=None):
    import argparse

    parser = argparse.ArgumentParser(description="比对仓库与 Orca 的 bot 目录")
    parser.add_argument("--repo", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    parser.add_argument("--orca-home", default=os.path.expanduser("~/.orca"))
    args = parser.parse_args(argv)
    rows, problems = inspect(args.repo, args.orca_home)
    for row in rows:
        print(row)
    if problems:
        print("发现 %d 个问题。" % problems)
        return 1
    print("仓库与实机一致。")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
