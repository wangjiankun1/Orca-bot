#!/usr/bin/env python
"""把 rules/business-rules.md（业务 bot 团队规则的单一来源）生成到各业务 bot 的 SOUL.md。

默认只演练：报告哪些 SOUL.md 的规则块会变，不写入任何东西。加 --apply 才写入仓库里的 SOUL.md。
只改仓库里两个生成标记之间的内容；实机目录由 sync.py 负责同步。

用法:
  python scripts/render.py                      演练，报告差异
  python scripts/render.py --apply              写入仓库里的 SOUL.md
  python scripts/render.py --apply --only 名字  只生成一个 bot

每个业务 bot 的 meta.yaml 里写 rule_set（lead、dev、product、readonly、ops 或 ui，决定它取哪些带标记的行）和 scene（所在场景）。
规则里的 {{lead}} 会替换成同一场景里总管的显示名；所用规则里不含 {{lead}} 的角色组，在没有总管的场景里也能生成。
"""

import argparse
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sync import read_registry, read_text, same_text, soul_path  # noqa: E402

RULES_FILE = os.path.join("rules", "business-rules.md")
HEADING = "## 团队规则"
START = "<!-- 团队规则：由 scripts/render.py 从 rules/business-rules.md 生成，不要手改。 -->"
END = "<!-- 团队规则结束 -->"
VALID_SETS = ("lead", "dev", "product", "readonly", "ops", "ui")


def parse_rules(text):
    """返回 [(标签列表, 规则正文)]。只认以 [标签] 开头的行。"""
    rules = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line.startswith("["):
            continue
        close = line.find("]")
        if close < 0:
            continue
        rules.append((line[1:close].split(), line[close + 1:].strip()))
    return rules


def applies(tags, rule_set):
    """标签是 all、某个角色组、!角色组（排除）或 all!角色组（除它之外都适用）。"""
    matched = False
    for tag in tags:
        if tag.startswith("!"):
            if rule_set == tag[1:]:
                return False
        elif "!" in tag:
            base, excluded = tag.split("!", 1)
            if rule_set == excluded:
                return False
            if base == "all" or rule_set == base:
                matched = True
        elif tag == "all" or tag == rule_set:
            matched = True
    return matched


def render_block(repo, rule_set, lead=""):
    """按角色组渲染出的规则块，每行一条，末尾带换行。缺少规则文件时返回 None。"""
    path = os.path.join(repo, RULES_FILE)
    if not os.path.isfile(path):
        return None
    lines = [text for tags, text in parse_rules(read_text(path)) if applies(tags, rule_set)]
    lines = [line.replace("{{lead}}", lead) for line in lines]
    return "\n".join("- " + line for line in lines) + "\n"


def read_meta(repo, source_dir):
    """从 meta.yaml 读 rule_set 和 scene。返回 ({rule_set, scene}, 问题描述)。"""
    meta_path = os.path.join(repo, source_dir, "meta.yaml")
    if not os.path.isfile(meta_path):
        return None, "缺少 meta.yaml"
    values = {}
    for line in read_text(meta_path).splitlines():
        stripped = line.strip()
        for key in ("rule_set", "scene"):
            if stripped.startswith(key + ":"):
                values[key] = stripped.split(":", 1)[1].split("#", 1)[0].strip().strip("\"'")
    if "rule_set" not in values:
        return None, "meta.yaml 缺少 rule_set"
    if values["rule_set"] not in VALID_SETS:
        return None, "rule_set 不是 %s 之一" % "、".join(VALID_SETS)
    if "scene" not in values:
        return None, "meta.yaml 缺少 scene"
    return values, ""


def lead_name(repo, scene, entries):
    """同一场景里 rule_set 是 lead 的 bot 的显示名；找不到返回空串。entries 是登记表的三元组。"""
    for name, _, source_dir in entries:
        if source_dir == "chief":
            continue
        meta, problem = read_meta(repo, source_dir)
        if not problem and meta["scene"] == scene and meta["rule_set"] == "lead":
            return name
    return ""


def needs_lead(repo, rule_set):
    """这个角色组适用的规则里是否用到 {{lead}}。用到的角色组在没有总管的场景里不能生成。"""
    path = os.path.join(repo, RULES_FILE)
    if not os.path.isfile(path):
        return True
    return any("{{lead}}" in text for tags, text in parse_rules(read_text(path)) if applies(tags, rule_set))


def expected_block(repo, source_dir, entries):
    """这个 bot 应有的规则块。返回 (规则块, 问题描述)。"""
    meta, problem = read_meta(repo, source_dir)
    if problem:
        return None, problem
    lead = lead_name(repo, meta["scene"], entries)
    if not lead and needs_lead(repo, meta["rule_set"]):
        return None, "场景 %s 里没有总管" % meta["scene"]
    block = render_block(repo, meta["rule_set"], lead)
    if block is None:
        return None, "缺少 %s" % RULES_FILE
    return block, ""


def current_bounds(soul_text):
    """返回 (生成标记的起止位置, 问题描述)。

    没有「## 团队规则」标题时返回 (None, "")：这个 bot 没有规则块，跳过。
    有标题却没有两个生成标记，或标记顺序不对，返回问题描述。
    """
    if not any(line.strip() == HEADING for line in soul_text.splitlines()):
        return None, ""
    if START not in soul_text or END not in soul_text:
        return None, "有「%s」但没有生成标记" % HEADING
    start = soul_text.index(START) + len(START)
    end = soul_text.index(END)
    if end <= start:
        return None, "生成标记的顺序不对"
    return (start, end), ""


def block_problem(repo, source_dir, soul_text, entries):
    """供 diff.py 使用：规则块与单一来源不一致时返回问题描述，否则返回空串。"""
    bounds, problem = current_bounds(soul_text)
    if bounds is None:
        return problem
    expected, problem = expected_block(repo, source_dir, entries)
    if problem:
        return problem
    if not same_text(soul_text[bounds[0]:bounds[1]], "\n" + expected):
        return "规则块与 %s 不一致" % RULES_FILE
    return ""


def write_text(path, text):
    """以原文件的行尾风格写入。"""
    newline = "\r\n" if "\r\n" in read_text(path) else "\n"
    with io.open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text.replace("\r\n", "\n").replace("\n", newline))


def plan(repo, entries, only):
    """算出每个业务 bot 的状态。entries 的每项是 (显示名, 实机目录名, 仓库定义位置)。"""
    rows = []
    for name, _, source_dir in entries:
        if source_dir == "chief" or (only and name not in only):
            continue
        soul = soul_path(repo, source_dir)
        if not os.path.isfile(soul):
            rows.append((name, source_dir, None, "仓库缺少 SOUL.md"))
            continue
        text = read_text(soul)
        bounds, problem = current_bounds(text)
        expected, expected_problem = expected_block(repo, source_dir, entries)
        if problem:
            rows.append((name, source_dir, None, problem))
        elif expected_problem:
            rows.append((name, source_dir, None, expected_problem))
        elif bounds is None:
            rows.append((name, source_dir, None, "SOUL.md 没有「%s」一段" % HEADING))
        elif same_text(text[bounds[0]:bounds[1]], "\n" + expected):
            rows.append((name, source_dir, None, "一致"))
        else:
            new_text = text[:bounds[0]] + "\n" + expected + text[bounds[1]:]
            rows.append((name, source_dir, (soul, new_text), "待生成"))
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description="把业务 bot 的团队规则生成到各 SOUL.md")
    parser.add_argument("--repo", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    parser.add_argument("--apply", action="store_true", help="真正写入；不加则只演练")
    parser.add_argument("--only", action="append", default=[], help="只生成指定显示名的 bot，可重复")
    args = parser.parse_args(argv)

    entries = read_registry(args.repo)
    rows = plan(args.repo, entries, set(args.only))
    unknown = sorted(set(args.only) - {name for name, _, _ in entries})
    if unknown:
        print("登记表里没有这些 bot: %s" % "、".join(unknown), file=sys.stderr)
        return 2

    failed = False
    for name, source_dir, change, state in rows:
        if state == "待生成":
            if change and args.apply:
                try:
                    write_text(change[0], change[1])
                except OSError as error:
                    print("%s (%s): 生成失败: %s" % (name, source_dir, error))
                    failed = True
                else:
                    print("%s (%s): 已生成" % (name, source_dir))
            else:
                print("%s (%s): 待生成（演练，未改动）" % (name, source_dir))
        elif state == "一致":
            print("%s (%s): 一致" % (name, source_dir))
        else:
            print("%s (%s): %s" % (name, source_dir, state))
            failed = True

    if not args.apply and any(state == "待生成" for _, _, _, state in rows):
        print("以上为演练结果。确认无误后加 --apply 写入仓库，再经所有者批准同步到实机。")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
