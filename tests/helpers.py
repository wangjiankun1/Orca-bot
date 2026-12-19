"""Shared helpers for the test suite: build throwaway repo folders and fake Orca bot folders."""

import os
import textwrap


def write(path, text):
    parent = os.path.dirname(path)
    if parent and not os.path.isdir(parent):
        os.makedirs(parent)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(textwrap.dedent(text).lstrip("\n"))


def make_repo(root, bots=(), groups=()):
    """Create a minimal Orca-bot style repository under root."""
    write(os.path.join(root, "rules", "team-rules.md"), "# 团队规则\n\n- 所有 bot 共用的规则。\n")
    write(os.path.join(root, "bots", "registry.yaml"), registry_text(bots, groups))
    for bot in bots:
        folder = os.path.join(root, "bots", bot["slug"])
        write(os.path.join(folder, "SOUL.md"), bot["soul"])
        write(os.path.join(folder, "meta.yaml"), bot["meta"])
    for group in groups:
        write(os.path.join(root, "groups", group["slug"], "group.yaml"), group["yaml"])
    return root


def registry_text(bots, groups):
    """登记表用完整写法：name 是显示名，folder 是实机目录名，source 是仓库里的定义位置。"""
    lines = ["bots:"]
    for bot in bots:
        lines.append("  - name: %s" % bot["name"])
        lines.append("    folder: %s" % bot.get("machine", bot["slug"]))
        lines.append("    source: bots/%s" % bot["slug"])
    if groups:
        lines.append("groups:")
        for group in groups:
            lines.append("  - name: %s" % group["name"])
            lines.append("    folder: %s" % group["slug"])
    return "\n".join(lines) + "\n"


def simple_bot(name, slug, soul=None, meta=None, status="active", machine=None):
    """slug 是仓库里的定义目录；machine 是实机目录名，省略时与 slug 相同。"""
    soul = soul or ("# %s\n\n%s 的职责说明。\n\n## Never\n\n- 未经所有者批准不改动任何东西。\n" % (name, name))
    meta = meta or ("name: %s\nagent: claude\npermission: ask\nproject: null\nstatus: %s\n" % (name, status))
    bot = {"name": name, "slug": slug, "soul": soul, "meta": meta}
    if machine:
        bot["machine"] = machine
    return bot


def simple_group(name, slug, members, reply="mentions", purpose="示例群"):
    yaml = (
        "name: %s\npurpose: >-\n  %s\nreply_mode: %s\nmembers:\n" % (name, purpose, reply)
        + "".join("  - %s\n" % member for member in members)
    )
    return {"name": name, "slug": slug, "yaml": yaml}


def make_orca_home(root, bots):
    """Create a fake ~/.orca/bots with one folder per bot. bots: list of (folder, soul_text)."""
    for folder, soul in bots:
        write(os.path.join(root, "bots", folder, "SOUL.md"), soul)
        write(os.path.join(root, "bots", folder, "AGENTS.md"), "# generated\n\nOrca writes this file.\n")
    return root
