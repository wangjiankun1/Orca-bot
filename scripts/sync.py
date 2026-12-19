#!/usr/bin/env python
"""把本仓库里的 SOUL.md 同步到 Orca 的 bot 目录。

默认只演练：报告哪些文件会被改写，不写入任何东西。加 --apply 才真正写入。
只写 SOUL.md。Orca 维护的 AGENTS.md、CLAUDE.md、bot.json 以及 bot 的记忆永远不碰。

用法:
  python scripts/sync.py                      演练，报告差异
  python scripts/sync.py --apply              写入（需所有者事先批准）
  python scripts/sync.py --apply --only 名字  只同步一个 bot

登记表是 bots/registry.yaml。每个 bot 有三项：
  name    显示名，Orca 里 bot 的名字
  folder  实机目录名，~/.orca/bots/ 下的文件夹，由 Orca 在建 bot 时决定
  source  定义在仓库里的位置，相对仓库根目录；省略时等于 bots/<folder>
"""

import argparse
import io
import os
import sys


def read_registry(repo):
    """返回 [(显示名, 实机目录名, 仓库定义位置)]。

    只认 registry.yaml 里 bots: 段的三个字段：
      name    显示名，Orca 里 bot 的名字
      folder  实机目录名，~/.orca/bots/ 下的文件夹
      source  定义在仓库里的位置，相对仓库根目录，例如 bots/ioc 或 chief。
              可省略，省略时等于 bots/<folder>
    """
    path = os.path.join(repo, "bots", "registry.yaml")
    if not os.path.isfile(path):
        raise SystemExit("找不到登记表: %s" % path)
    entries = []
    fields = {}
    in_bots = False

    def flush():
        if "name" in fields and "folder" in fields:
            entries.append((fields["name"], fields["folder"], fields.get("source") or "bots/" + fields["folder"]))

    for raw in io.open(path, encoding="utf-8").read().splitlines():
        line = raw.rstrip()
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if not line.startswith(" "):
            flush()
            fields = {}
            in_bots = stripped == "bots:"
            continue
        if not in_bots:
            continue
        if stripped.startswith("- name:"):
            flush()
            fields = {"name": stripped.split(":", 1)[1].strip()}
        elif ":" in stripped and "name" in fields:
            key, value = stripped.split(":", 1)
            fields[key.strip()] = value.strip()
    flush()
    if not entries:
        raise SystemExit("登记表里没有 bot: %s" % path)
    return entries


def read_text(path):
    with io.open(path, encoding="utf-8") as handle:
        return handle.read()


def soul_path(repo, source):
    """仓库里一个 bot 的 SOUL.md。source 是相对仓库根目录的位置，例如 bots/ioc 或 chief。"""
    return os.path.join(repo, source, "SOUL.md")


def same_text(a, b):
    """比较时忽略行尾差异，仓库里是 LF，Windows 上的 bot 目录里可能是 CRLF。"""
    return a.replace("\r\n", "\n") == b.replace("\r\n", "\n")


def plan(repo, orca_home, entries, only):
    """算出每个 bot 的状态。entries 的每项是 (显示名, 实机目录名, 仓库定义位置)。"""
    plan_rows = []
    for name, folder, source_dir in entries:
        source = soul_path(repo, source_dir)
        target = os.path.join(orca_home, "bots", folder, "SOUL.md")
        if only and name not in only:
            continue
        if not os.path.isfile(source):
            plan_rows.append((name, folder, source_dir, "仓库缺少 SOUL.md"))
        elif not os.path.isdir(os.path.dirname(target)):
            plan_rows.append((name, folder, source_dir, "实机不存在"))
        elif not os.path.isfile(target) or not same_text(read_text(source), read_text(target)):
            plan_rows.append((name, folder, source_dir, "待写入"))
        else:
            plan_rows.append((name, folder, source_dir, "一致"))
    return plan_rows


def write_soul(source, target):
    """以 LF 写入，保留实机上原有的行尾风格。"""
    newline = "\r\n" if "\r\n" in read_text(target) else "\n"
    text = read_text(source).replace("\r\n", "\n").replace("\n", newline)
    with io.open(target, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def main(argv=None):
    parser = argparse.ArgumentParser(description="把仓库里的 SOUL.md 同步到 Orca 的 bot 目录")
    parser.add_argument("--repo", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    parser.add_argument("--orca-home", default=os.path.expanduser("~/.orca"))
    parser.add_argument("--apply", action="store_true", help="真正写入；不加则只演练")
    parser.add_argument("--only", action="append", default=[], help="只同步指定显示名的 bot，可重复")
    args = parser.parse_args(argv)

    entries = read_registry(args.repo)
    rows = plan(args.repo, args.orca_home, entries, set(args.only))

    unknown = sorted(set(args.only) - {name for name, _, _ in entries})
    if unknown:
        print("登记表里没有这些 bot: %s" % "、".join(unknown), file=sys.stderr)
        return 2

    apply_changes = args.apply
    failed = False
    for name, folder, source_dir, state in rows:
        if state == "待写入":
            if apply_changes:
                try:
                    write_soul(
                        soul_path(args.repo, source_dir),
                        os.path.join(args.orca_home, "bots", folder, "SOUL.md"),
                    )
                except OSError as error:
                    print("%s (%s): 写入失败: %s" % (name, folder, error))
                    failed = True
                else:
                    print("%s (%s): 已写入" % (name, folder))
            else:
                print("%s (%s): 待写入（演练，未改动）" % (name, folder))
        else:
            print("%s (%s): %s" % (name, folder, state))

    if not apply_changes and any(state == "待写入" for _, _, _, state in rows):
        print("以上为演练结果。确认无误并经所有者批准后，加 --apply 写入。")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
