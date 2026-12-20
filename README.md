# Orca-bot

规划、记录、整改和构建 Orca 的 bot 与群聊的项目空间。这里是一个首席 bot 的家，也是整个 bot 团队的唯一真相源：换一台机器，照着这个仓库就能把团队重建出来。用词以根目录的 `CONTEXT.md` 为准。

## 里面有什么

```
CONTEXT.md              词汇表
chief/                  首席 bot 的定义
  SOUL.md                 它的职责、工作方式和红线
  meta.yaml               只能在界面里设置的项的记录
bots/
  registry.yaml           显示名与实机目录的对应表
  ioc-lead/               ioc-总管，场景的协调者
  visual/                 ioc-前端-专题（实机目录名是 visual）
  ioc-fe-zhibiao/         ioc-前端-指标
  ioc/                    ioc-后端-指标（实机目录名是 ioc）
  ioc-be-index/           ioc-后端-索引
  ioc-2/                  ioc-测试（实机目录名是 ioc-2）
  rv/                     ioc-评审（实机目录名是 rv）
groups/                  每个群的设计
  ioc-team/group.yaml     ioc-协同 群（讨论和开发共用）
scenes/                  每个场景的档案，由首席维护
  ioc/scene.md            仓库与负责人、按接口记的契约归属、现状
templates/               场景模具：新场景立项和起草时用
  立项问卷.md              向所有者问清新场景的情况，并对照准入标准
  角色原型/               总管、开发、测试、评审的 SOUL 骨架
  scene.md、group.yaml    场景档案和群设计的模板
  数量上限.md              每个场景建几个 bot、全团队的上限
rules/
  team-rules.md           团队规则的说明，给首席看
  business-rules.md       业务 bot 团队规则的唯一来源
scripts/
  sync.py                 把 SOUL.md 同步到 Orca 的 bot 目录，默认只演练
  render.py               把 business-rules.md 生成到各业务 bot 的 SOUL.md，默认只演练
  diff.py                 比对仓库与实机、规则块与单一来源，供巡检用
  inspect.py              巡检用的只读数据收集
  scaffold.py             用场景模具为新场景生成初始文件，默认只演练
tests/                   脚本的测试
docs/
  decisions/              为什么这样设计
  runbooks/               所有者和首席要做的操作，逐步写明
  research/               调研记录
  acceptance/             验收记录
```

## 首席 bot 做什么

首席是你的 bot 团队设计师：设计、建造、审计和整改 bot 与群。它不参与任何场景的业务，只有两个入口，都由你发起：

- **有新需求**（新场景、新 bot、新群、修改设计）：告诉首席。它记录需求，对照准入标准给出建议，设计好后请你审批。审批之前它不创建任何东西。
- **巡检**：每周一次，或你觉得不对时说一句"巡检某个场景"。首席运行 `python scripts/inspect.py`，对照 `docs/runbooks/inspection.md` 的 8 条判据给出整改清单，你批准哪项就改哪项。

有新场景时，首席按 `templates/立项问卷.md` 向你问清情况，用 `python scripts/scaffold.py` 生成场景档案、群设计和各角色的 SOUL.md，再请你审批。

业务 bot 不主动联系首席，也不读这个仓库。它们发现设计有问题时，只告诉你。

## 业务场景怎么运转

以 ioc 场景为例：在 `ioc-协同` 群里发帖提需求，相关 bot 讨论，`ioc-总管` 汇总成方案请你确认后再拆单。会产生实际改动的环节由你发帖启动。业务方案不写进这个仓库，任务记录在 Orca 的事项里。详见 `docs/runbooks/group-setup.md`。

## 同步 bot 定义

改了 `bots/*/SOUL.md` 之后：

```
python scripts/sync.py            # 演练：只报告会改哪些文件
python scripts/sync.py --apply    # 写入，需要所有者事先批准
```

脚本只写 `SOUL.md`。Orca 维护的 `AGENTS.md`、`CLAUDE.md`、`bot.json` 和 bot 的记忆不会被碰。

改业务 bot 的团队规则：改 `rules/business-rules.md`，运行 `python scripts/render.py --apply` 生成到各 SOUL.md，再按上面的步骤同步。

## 运行测试

```
python -I -m unittest discover -s tests
```

只需要 Python 3，没有第三方依赖。

## 几个约定

- **仓库是真相源**。不直接编辑 `~/.orca/bots/` 下的文件。
- **所有改动先经所有者批准**。同步脚本默认只演练；建 bot 需要所有者点确认；群、权限、绑定项目只能所有者在界面里设置，或由所有者授权后代为操作。
- **bot 的命名**是 `<场景>-<角色>`。实机上的目录名由 Orca 在建 bot 时决定，可能和显示名不同；显示名、实机目录名、仓库定义位置三者的对应关系记在 `bots/registry.yaml`。
- **记忆不进 git**。它是运行时的状态。
- **群里的约定写在各业务 bot 的 SOUL.md 里**。Orca 的群没有群说明字段。

## 进一步阅读

- 用词：`CONTEXT.md`
- 为什么这样设计：`docs/decisions/0001-architecture.md`、`docs/decisions/0002-chief-scope-and-observation.md`
- 什么时候该建 bot 或群：`docs/decisions/admission-criteria.md`
- Orca 的 bot 和群聊机制、社区实践：`docs/research/2026-12-19-orca-bot-practices.md`
