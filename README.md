# Orca-bot

规划、记录、整改和构建 Orca 的 bot 与群聊的项目空间。这里是一个首席 bot 的家，也是整个 bot 团队的唯一真相源：换一台机器，照着这个仓库就能把团队重建出来。

## 里面有什么

```
chief/                  首席 bot 的定义
  SOUL.md                 它的职责、工作流程和红线
  meta.yaml               只能在界面里设置的项的记录
bots/
  registry.yaml           显示名与实机目录的对应表
  ioc-lead/               ioc 场景总管，另有 scene.md 记录场景档案
  visual/                 ioc-前端-专题（实机目录名是 visual）
  ioc-fe-zhibiao/         ioc-前端-指标
  ioc/                    ioc-后端-指标（实机目录名是 ioc）
  ioc-be-index/           ioc-后端-索引
  ioc-2/                  ioc-测试（实机目录名是 ioc-2）
  rv/                     ioc-评审（实机目录名是 rv）
groups/                  每个群的设计
  ioc-team/group.yaml     ioc-协同 群（讨论和开发共用）
rules/team-rules.md      所有 bot 共用的规则
scripts/
  sync.py                 把 SOUL.md 同步到 Orca 的 bot 目录，默认只演练
  diff.py                 比对仓库与实机，供每周巡检用
tests/                   两个脚本的测试
docs/
  decisions/              为什么这样设计
  runbooks/               所有者要做的操作，逐步写明
  research/               调研记录
  handoffs/               方案记录，由所有者在群里启动实现
  acceptance/             验收记录
```

## 怎么开始

按 `docs/runbooks/setup.md` 一步步做。进度记录在 `docs/runbooks/setup-status.md`。

日常使用：

- **有新需求**：告诉首席 bot。它记录需求，对照准入标准给出建议，设计好方案后请你审批。
- **讨论或挑错**：在 `ioc-协同` 群里 @ 相关角色。
- **要实现一个方案**：在 `ioc-协同` 群发帖 `@ioc-总管`，附上 `docs/handoffs/` 里的方案路径。讨论和开发共用这个群。
- **每周巡检**：让首席 bot 按 `docs/runbooks/inspection.md` 执行。

## 同步 bot 定义

改了 `bots/*/SOUL.md` 之后：

```
python scripts/sync.py            # 演练：只报告会改哪些文件
python scripts/sync.py --apply    # 写入，需要所有者事先批准
```

脚本只写 `SOUL.md`。Orca 维护的 `AGENTS.md`、`CLAUDE.md`、`bot.json` 和 bot 的记忆不会被碰。

## 运行测试

```
python -I -m unittest discover -s tests
```

只需要 Python 3，没有第三方依赖。

## 几个约定

- **仓库是真相源**。不直接编辑 `~/.orca/bots/` 下的文件。
- **所有改动先经所有者批准**。同步脚本默认只演练；建 bot 需要所有者点确认；群和权限只能所有者在界面里设置。
- **bot 的命名**是 `<场景>-<角色>`。实机上的目录名由 Orca 在建 bot 时决定，可能和显示名不同；显示名、实机目录名、仓库定义位置三者的对应关系记在 `bots/registry.yaml`。
- **记忆不进 git**。它是运行时的状态。

## 进一步阅读

- 为什么这样设计：`docs/decisions/0001-architecture.md`
- 什么时候该建 bot 或群：`docs/decisions/admission-criteria.md`
- Orca 的 bot 和群聊机制、社区实践：`docs/research/2026-12-19-orca-bot-practices.md`
