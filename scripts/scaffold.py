#!/usr/bin/env python
"""用场景模具为一个新场景生成初始文件。

默认只演练：打印会生成和改动哪些文件，不写入任何东西。加 --apply 才写入仓库。
只处理仓库里的文件。实机目录由 sync.py 负责同步；建 bot 和建群仍由所有者在界面上完成。

用法:
  python scripts/scaffold.py init --scene <短名> --name <场景显示名> (--group <群名> | --no-group) [--repo-root <路径前缀>] [--project <Orca 项目名>]
  python scripts/scaffold.py add --scene <短名> --role lead|product|dev|test|review|ui|ops --name <显示名> --dir <目录名> [其他选项]

init 生成场景档案 scenes/<短名>/scene.md；带 --group 时还生成群设计 groups/<短名>-team/group.yaml，并在登记表里登记群。
带 --no-group 的场景不建群，只能加运维类（ops）的 bot。
add 生成 bots/<目录名>/SOUL.md 和 meta.yaml，把 bot 加进登记表和群成员；带 --repo 时更新场景档案里的仓库表，
并把仓库表同步到总管和测试的 SOUL.md。生成的 bot 一律是 status: planned。
模板在 templates/ 下，占位符写成 {{名字}}。
"""

import argparse
import datetime
import io
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render  # noqa: E402
from sync import read_registry, read_text, soul_path  # noqa: E402

ROLE_RULE_SET = {"lead": "lead", "dev": "dev", "product": "product", "test": "readonly", "review": "readonly", "ui": "ui", "ops": "ops"}
LEADLESS_ROLES = {"ops", "ui"}  # 不需要总管、也不进群的角色
TABLE_START = "<!-- 仓库表开始 -->"
TABLE_END = "<!-- 仓库表结束 -->"
LIST_START = "<!-- 仓库清单开始 -->"
LIST_END = "<!-- 仓库清单结束 -->"
PLACEHOLDER = re.compile(r"\{\{(\w+)\}\}")
REPO_ROW = re.compile(r"^\| `([^`]+)` \| ([^|]*) \| ([^|]*) \| ([^|]*) \|\s*$")
BLANK_ROW = "（待填）"
GROUP_SECTION = (
    "| 群 | 用途 | Replies |\n|---|---|---|\n| %s | 讨论业务方案并启动实现 | Only when mentioned |\n\n"
    "业务方案在群里形成：所有者发帖提需求，相关 bot 讨论，%s 汇总并请所有者确认后拆单，接任务时建事项。"
    "所有者在群里做出的、会改变某个 bot 做法的决定，由首席在巡检时对照它的记忆和 SOUL.md，提出升格建议。"
)
NO_GROUP_SECTION = (
    "这个场景不建群。所有者直接在 bot 的聊天里交办；其他场景的总管用 `orca orchestration send --type handoff` 提请求。"
    "会产生实际改动的操作，由所有者在它的聊天里批准。"
)


def fill(text, mapping):
    """替换模板里的占位符；还有没填的占位符时报错。"""
    for key, value in mapping.items():
        text = text.replace("{{" + key + "}}", value)
    left = sorted(set(PLACEHOLDER.findall(text)))
    if left:
        raise SystemExit("模板占位符没有填: %s" % "、".join(left))
    return text


def read_template(repo, name):
    path = os.path.join(repo, "templates", name)
    if not os.path.isfile(path):
        raise SystemExit("缺少模板: %s" % path)
    return read_text(path)


def write(path, text):
    parent = os.path.dirname(path)
    if parent and not os.path.isdir(parent):
        os.makedirs(parent)
    with io.open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def scene_path(repo, scene):
    return os.path.join(repo, "scenes", scene, "scene.md")


def scene_info_text(text):
    """场景的显示名和群名。不建群的场景，群名是空串。"""
    match = re.search(r"(?m)^# (.+?) 场景档案$", text)
    group = re.search(r"(?m)^\| ([^|]+?) \| 讨论业务方案", text)
    if not match:
        raise SystemExit("场景档案的格式不对")
    return match.group(1), group.group(1) if group else ""


def scene_info(repo, scene):
    """场景的显示名和群名。场景不存在时报错。"""
    path = scene_path(repo, scene)
    if not os.path.isfile(path):
        raise SystemExit("场景 %s 还没有立项，先运行 init" % scene)
    return scene_info_text(read_text(path))


def parse_repos(text):
    """场景档案仓库表里的行：[(仓库, 用途, 技术栈, 负责的 bot)]。"""
    rows = []
    section = False
    for line in text.splitlines():
        if line.startswith("## "):
            section = line.strip() == "## 仓库与负责人"
            continue
        if section:
            match = REPO_ROW.match(line)
            if match:
                rows.append(tuple(part.strip() for part in match.groups()))
    return rows


def add_table_row(text, title, row):
    """在某一节的表格末尾加一行，并去掉这一节里的"（待填）"占位行。"""
    lines = text.splitlines(keepends=True)
    start = next((i for i, line in enumerate(lines) if line.strip() == "## " + title), None)
    if start is None:
        raise SystemExit("场景档案里没有「%s」一节" % title)
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    table_rows = [i for i in range(start, end) if lines[i].startswith("|")]
    if not table_rows:
        raise SystemExit("场景档案的「%s」一节里没有表格" % title)
    last = table_rows[-1]
    removed_before = sum(1 for i in range(start, last + 1) if BLANK_ROW in lines[i])
    kept = [line for i, line in enumerate(lines) if not (start < i < end and BLANK_ROW in line)]
    insert_at = last + 1 - removed_before
    return "".join(kept[:insert_at]) + row + "\n" + "".join(kept[insert_at:])


def scene_bots(repo, scene, entries):
    """这个场景里已经落盘的业务 bot：[(显示名, 实机目录名, 定义位置, meta 字典)]。"""
    bots = []
    for name, folder, source_dir in entries:
        if source_dir == "chief":
            continue
        meta, problem = render.read_meta(repo, source_dir)
        if not problem and meta["scene"] == scene:
            bots.append((name, folder, source_dir, meta))
    return bots


def lead_of(bots):
    for name, _, _, meta in bots:
        if meta["rule_set"] == "lead":
            return name
    return ""


def with_rules(repo, rule_set, lead, text):
    """把按角色组生成的团队规则块放进模板的生成标记之间。"""
    block = render.render_block(repo, rule_set, lead)
    if block is None:
        raise SystemExit("缺少 %s" % render.RULES_FILE)
    empty = render.START + "\n" + render.END
    if empty not in text:
        raise SystemExit("模板里没有空的规则块标记")
    return text.replace(empty, render.START + "\n" + block + render.END)


def registry_with_bot(repo, name, folder, status):
    path = os.path.join(repo, "bots", "registry.yaml")
    text = read_text(path)
    if re.search(r"(?m)^  - name: %s$" % re.escape(name), text):
        raise SystemExit("登记表里已经有 %s" % name)
    entry = "  - name: %s\n    folder: %s\n    source: bots/%s\n    status: %s\n" % (name, folder, folder, status)
    lines = text.splitlines(keepends=True)
    index = next((i for i, line in enumerate(lines) if line.startswith("groups:")), None)
    if index is None:
        return text.rstrip("\n") + "\n" + entry
    while index > 0 and lines[index - 1].strip() == "":
        index -= 1
    return "".join(lines[:index]) + entry + "".join(lines[index:])


def registry_with_group(repo, name, folder):
    path = os.path.join(repo, "bots", "registry.yaml")
    text = read_text(path)
    if re.search(r"(?m)^  - name: %s$" % re.escape(name), text):
        raise SystemExit("登记表里已经有群 %s" % name)
    entry = "  - name: %s\n    folder: %s\n" % (name, folder)
    if not re.search(r"(?m)^groups:", text):
        return text.rstrip("\n") + "\n\ngroups:\n" + entry
    return text.rstrip("\n") + "\n" + entry


def group_with_member(path, name):
    text = read_text(path)
    if re.search(r"(?m)^  - %s$" % re.escape(name), text):
        return text
    lines = text.splitlines(keepends=True)
    index = next((i for i, line in enumerate(lines) if line.startswith("members:")), None)
    if index is None:
        raise SystemExit("群设计里没有 members: %s" % path)
    end = index + 1
    while end < len(lines) and lines[end].startswith("  - "):
        end += 1
    return "".join(lines[:end]) + "  - %s\n" % name + "".join(lines[end:])


def replace_between(text, start, end, body):
    if start not in text or end not in text:
        return text
    a = text.index(start) + len(start)
    b = text.index(end)
    return text[:a] + "\n" + body + text[b:]


def repo_lists(repos):
    table = "| 仓库 | 用途 | 负责的 bot |\n|---|---|---|\n"
    table += "".join("| `%s` | %s | %s |\n" % (repo, label, bot) for repo, label, _, bot in repos) or "| （待填） | | |\n"
    if repos:
        listing = "- 场景包含 %d 个仓库：%s。\n" % (len(repos), "、".join("`%s`" % repo for repo, _, _, _ in repos))
    else:
        listing = "- 场景包含的仓库：（待填）。\n"
    return table, listing


def sync_repo_lists(repo, scene, entries, repos, new_bot=None):
    """把仓库表写进总管和测试的 SOUL.md。返回 {路径: 新内容}。

    new_bot 是这次正在加的 bot (显示名, 目录名, 规则组)；它自己的 SOUL.md 已经由模板生成，不在这里改。
    """
    table, listing = repo_lists(repos)
    bots = scene_bots(repo, scene, entries)
    if new_bot:
        bots = [bot for bot in bots if bot[2] != "bots/" + new_bot[1]]
    changes = {}
    for name, _, source_dir, meta in bots:
        path = soul_path(repo, source_dir)
        if not os.path.isfile(path):
            continue
        text = read_text(path)
        if meta["rule_set"] == "lead":
            new = replace_between(text, TABLE_START, TABLE_END, table)
        else:
            new = replace_between(text, LIST_START, LIST_END, listing)
        if new != text:
            changes[path] = new
    return changes


def meta_text(name, rule_set, scene, project):
    return (
        "# 只能在 Orca 界面里由所有者修改的设置。本文件是记录，不是配置源。\n"
        "name: %s\nagent: claude\npermission: ask            # Ask for approval，创建时的默认值，所有者可以调整\nrule_set: %s\nscene: %s\n"
        "project: %s\nlook_around: off\nmemory_upkeep: default\nstatus: planned            # 创建并验收后改为 active\n"
    ) % (name, rule_set, scene, project)


def cmd_init(repo, args, apply_changes):
    if os.path.exists(os.path.join(repo, "scenes", args.scene)) or os.path.exists(os.path.join(repo, "groups", args.scene + "-team")):
        raise SystemExit("场景 %s 已经立项过" % args.scene)
    today = datetime.date.today().isoformat()
    project_note = "在 Orca 里是项目 `%s`。" % args.project if args.project else "Orca 的项目待建，见操作清单。"
    section = NO_GROUP_SECTION if args.no_group else GROUP_SECTION % (args.group, args.scene + "-总管")
    scene = fill(read_template(repo, "scene.md"), {
        "scene_name": args.name, "scene": args.scene, "date": today, "group_section": section,
        "repo_root": args.repo_root or BLANK_ROW, "project_note": project_note,
    })
    plan = [(scene_path(repo, args.scene), scene, "生成")]
    if not args.no_group:
        group = fill(read_template(repo, "group.yaml"), {"group": args.group, "scene_name": args.name, "lead": args.scene + "-总管"})
        plan.append((os.path.join(repo, "groups", args.scene + "-team", "group.yaml"), group, "生成"))
        plan.append((os.path.join(repo, "bots", "registry.yaml"), registry_with_group(repo, args.group, args.scene + "-team"), "更新"))
    finish(repo, plan, apply_changes)


def cmd_add(repo, args, apply_changes):
    scene_name, group = scene_info(repo, args.scene)
    if not args.name.startswith(args.scene + "-"):
        raise SystemExit("显示名要以场景短名开头: %s-…" % args.scene)
    bot_dir = os.path.join(repo, "bots", args.dir)
    if os.path.exists(bot_dir):
        raise SystemExit("bots/%s 已经存在" % args.dir)
    entries = read_registry(repo)
    rule_set = ROLE_RULE_SET[args.role]
    if args.role == "lead":
        lead = args.name
    else:
        lead = lead_of(scene_bots(repo, args.scene, entries))
        if not lead and args.role not in LEADLESS_ROLES:
            raise SystemExit("场景 %s 里还没有总管，先添加总管" % args.scene)
    if not group and args.role not in LEADLESS_ROLES:
        raise SystemExit("场景 %s 没有群，只能加运维类（ops）的 bot" % args.scene)

    mapping = {"name": args.name, "scene": args.scene, "scene_name": scene_name, "group": group, "lead": lead}
    if args.role == "ops":
        if not args.repo or not args.server_info_file:
            raise SystemExit("运维类 bot 要用 --repo 指定工作仓库，用 --server-info-file 指定服务器信息文件")
        mapping.update({
            "repo": args.repo, "server_info": args.server_info_file,
            "purpose": args.purpose or "管理%s：核查测试资源，按需部署组件并做日常运维。" % scene_name,
        })
    if args.role == "dev":
        repo_name = args.repo or BLANK_ROW
        label = args.repo_label or repo_name
        mapping.update({
            "repo": repo_name, "stack": args.stack, "selftest": args.selftest,
            "purpose": args.purpose or "负责 %s `%s` 的开发与自测%s。" % (
                label, repo_name, "，并维护它仓库里的 `docs/api-contract.md`，作为接口契约" if args.owns_contract else ""),
            "contract_rule": (
                "- 任何新增或变更的接口，先更新本仓库的 `docs/api-contract.md`（路径、方法、入参、出参、错误码），再实现，"
                "然后告诉 `%s`。前端和测试在下次被派单时自己读契约，不单独通知它们。\n" % lead) if args.owns_contract else "",
            "contract_source": "契约文件在 `%s` 仓库的 `docs/api-contract.md`。" % args.contract_from if args.contract_from else "契约由提供接口的后端仓库维护。",
        })
    soul = with_rules(repo, rule_set, lead, fill(read_template(repo, os.path.join("角色原型", args.role + ".md")), mapping))

    plan = [
        (os.path.join(bot_dir, "SOUL.md"), soul, "生成"),
        (os.path.join(bot_dir, "meta.yaml"), meta_text(args.name, rule_set, args.scene, args.project or ""), "生成"),
        (os.path.join(repo, "bots", "registry.yaml"), registry_with_bot(repo, args.name, args.dir, "planned"), "更新"),
    ]
    group_path = os.path.join(repo, "groups", args.scene + "-team", "group.yaml")
    if os.path.isfile(group_path):
        plan.append((group_path, group_with_member(group_path, args.name), "更新"))

    scene_text = read_text(scene_path(repo, args.scene))
    if args.repo:
        scene_text = add_table_row(scene_text, "仓库与负责人", "| `%s` | %s | %s | %s |" % (args.repo, args.repo_label or args.repo, args.stack, args.name))
    if args.owns_contract:
        scene_text = add_table_row(scene_text, "接口契约", "| （使用方待定） | %s | `%s/docs/api-contract.md` | 首次改接口时创建 |" % (args.name, args.repo or "本仓库"))
    elif args.contract_from:
        scene_text = add_table_row(scene_text, "接口契约", "| %s | %s 的负责 bot | `%s/docs/api-contract.md` | |" % (args.name, args.contract_from, args.contract_from))
    if args.repo or args.owns_contract or args.contract_from:
        plan.append((scene_path(repo, args.scene), scene_text, "更新"))
    for path, text in sorted(sync_repo_lists(repo, args.scene, entries, parse_repos(scene_text), (args.name, args.dir, rule_set)).items()):
        plan.append((path, text, "更新"))
    finish(repo, plan, apply_changes)


def finish(repo, plan, apply_changes):
    written = set()
    for path, text, action in plan:
        if path in written:
            continue
        print("%s %s" % (action, os.path.relpath(path, repo)))
        if apply_changes:
            write(path, text)
            written.add(path)
    if not apply_changes:
        print("以上为演练结果。确认无误后加 --apply 写入仓库。")


def main(argv=None):
    parser = argparse.ArgumentParser(description="用场景模具为新场景生成初始文件")
    parser.add_argument("--repo-dir", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        help="仓库根目录；默认按脚本位置推算")
    parser.add_argument("--apply", action="store_true", help="真正写入；不加则只演练")
    commands = parser.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init", help="立项：生成场景档案，以及群设计（不建群时跳过）")
    init.add_argument("--apply", action="store_true", default=argparse.SUPPRESS, help="真正写入；不加则只演练")
    init.add_argument("--scene", required=True, help="场景短名，用作目录名和 bot 名字的前缀")
    init.add_argument("--name", required=True, help="场景显示名")
    init.add_argument("--group", help="群名；与 --no-group 二选一")
    init.add_argument("--no-group", action="store_true", help="这个场景不建群，例如只有一个运维 bot 的场景")
    init.add_argument("--repo-root", help="仓库的本地路径前缀")
    init.add_argument("--project", help="Orca 里的项目名；还没建就不填")
    add = commands.add_parser("add", help="按角色原型加一个 bot")
    add.add_argument("--apply", action="store_true", default=argparse.SUPPRESS, help="真正写入；不加则只演练")
    add.add_argument("--scene", required=True)
    add.add_argument("--role", required=True, choices=sorted(ROLE_RULE_SET))
    add.add_argument("--name", required=True, help="显示名，以场景短名开头")
    add.add_argument("--dir", required=True, help="仓库里的定义目录名")
    add.add_argument("--project", help="绑定的 Orca 项目")
    add.add_argument("--purpose", help="开发类和运维类：第一段的职责说明，不填则按默认生成")
    add.add_argument("--repo", help="开发类：负责的仓库名；运维类：放部署脚本和台账的工作仓库")
    add.add_argument("--server-info-file", help="运维类：仓库里不提交的服务器信息文件名")
    add.add_argument("--repo-label", help="开发类：仓库的用途")
    add.add_argument("--stack", default="待上岗调研后确认", help="开发类：技术栈")
    add.add_argument("--selftest", default="项目自带的构建和测试", help="开发类：自测命令")
    add.add_argument("--owns-contract", action="store_true", help="开发类：这个后端仓库维护接口契约")
    add.add_argument("--contract-from", help="开发类：依赖哪个仓库提供的契约")
    args = parser.parse_args(argv)
    if args.command == "init" and not args.no_group and not args.group:
        parser.error("init 要用 --group 指定群名，或用 --no-group 说明不建群")
    if args.command == "init":
        cmd_init(args.repo_dir, args, args.apply)
    else:
        cmd_add(args.repo_dir, args, args.apply)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
