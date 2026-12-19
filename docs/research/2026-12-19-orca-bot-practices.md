# 调研：Orca 多 bot 与群聊的社区实践

核实日期：2026-12-19。引用的社区文章发布于 2026-12-07 至 12-11，作者对照的 Orca 版本是 v1.4.292 左右，之后版本可能有变化。

来源标注：**【官方】** 官方文档明确写的；**【源码】** 官方仓库代码所示，不是文档承诺；**【社区】** 第三方文章或仓库；**【推断】** 我们的判断。

## 四篇 Orca 实践文章的共同做法

四篇都采用"单一入口的总管"，但都是靠约定实现的。没有一篇用到了 Orca 内置的层级功能，也没有一篇写了 Orca 群聊的实操，bot 之间的协作都走 orchestration。

| 议题 | WaytoAGI | 好文集 | 白牙实验室 | ferstar |
|---|---|---|---|---|
| 规模 | 1 总管 + 8 业务 bot | 三层：总控、专员、临时 worker | 两台机器约 12 个 | 主 bot + worker + 专职 bot |
| 总管跑什么模型 | Claude | Antigravity | 未明说 | Gemini |
| 人是否只跟总管说话 | 否，可直达各 bot | 是 | 总管兜底，也可直达 | 只跟主 bot |
| 复审强度 | 两到三轮，打回再复审 | 模板级 | 红蓝各一句 | 同一提交下实测，循环上限 2 次 |

### 共识

- **总管不写代码、不跑高频巡检**，只拆单、派活、收口。一个作者的实测：总管的周额度在 100 分钟里保持 46% 不变，而跑巡检的业务 bot 的 5 小时额度涨了 23%。
- **写与审分开，尽量跨厂商**。审的一方只读，人最终拍板。理由是同一个模型复查自己的产出时容易一路放行。
- **bot 是常驻岗位，不是想象中的部门**。三篇都提到"一次建十几个空壳 bot，一周后全部闲置"。建议先建 1 到 3 个真实岗位。
- **红线写在 SOUL.md 的 `## Never` 段**：对外发布、删数据、花钱、合并主干必须人工确认；巡检类 bot 只读。
- **定时任务配 `--precheck`**：没变化时直接退出，不消耗额度。**建完 bot 就关 Look around**，它会消耗额度，还会把在做的事推成带"开始"按钮的建议，容易重复派活。
- **bot 之间传话用 `orca orchestration send --type handoff|question`**。改条目状态或写评论不会唤醒对方。

### 一篇里的两个真实事故

- 业务 bot 只在自己的聊天里报告了异常，没有人看到，第二天才出问题。整改后要求：发现故障必须同时 handoff 给总管。
- 一个 bot 擅自"恢复"了所有者关掉的设置。整改后写进红线：不确定的状态先问，不替所有者做决定。

这两条都写进了 `rules/team-rules.md`。

### 各文章 CLI 写法不一致

三篇文章里定时任务和派单命令的参数各不相同，社区文章的命令不宜直接照抄。本仓库的命令以本机 `orca <命令> --help` 的输出为准。

## 群聊机制

官方文档对群聊写得很少，以下主要来自源码，可能与已安装的版本有出入。

- 帖子里 `@某个成员` 就是向它提问，`@everyone` 叫全体。
- 没人被 @ 时，按房间的 **Replies** 设置决定谁回应：全体、指定一个 bot、仅被 @ 时回应。
- bot 回复里的 `@` 会唤醒同一台电脑上的成员，挂在同一个帖子下。链的起点必须是人发的帖子。
- 没有主持人或 leader 角色。可用的控制只有 Replies 设置、暂停单个 bot、停止按钮。
- 群记录只有群名、成员、Replies 和消息历史，没有群说明或群级共享上下文字段（1.4.314 实测；issue #73015 在 1.4.313 提出同一缺口）。群的共同约定只能写进各 bot 的 SOUL.md。
- 旧版本有一条人类发言最多 6 次交接的上限（issue #46922），之后房间暂停等人回话。当前版本是否仍有这个上限没有查到。

**结论**：群适合所有者主持的多角色讨论和流水线，不适合无人值守的自动接力。流水线群应把 Replies 设为 Only when mentioned。

## Orca 能做什么、不能做什么

| 想做的事 | Orca 1.4.314 的支持 |
|---|---|
| 提议新 bot | `orca bot create --offer`，所有者点确认才创建 |
| 直接创建 bot | 不支持 |
| 建群、改群、读群设置 | 不支持，只能在界面里操作 |
| 改 bot 的权限、绑定项目 | 只能在界面里由所有者改 |
| 重命名 bot | 界面上有 Rename 入口，没有命令 |
| 导出、克隆 bot | 不支持（issue #45994、#56013） |
| bot 之间派活 | `orca orchestration send --to bot:<名字> --type handoff\|question` |
| 首席 bot 管辖其他 bot | 没有这一层。issue #48867 官方回复"在研究" |
| bot 定义放进 git | 部分支持：`SOUL.md`、`skills/` 可以，但没有部署命令 |

worker 读不到派出它的 bot 的 SOUL.md 和技能，只拿到所在仓库的 `CLAUDE.md`、`AGENTS.md` 和技能（issue #49924 的实测）。所以团队规则要同时进 bot 的 SOUL.md 和业务仓库。

## DS-Bot

[Fei-Craft/DS-Bot](https://github.com/Fei-Craft/DS-Bot) 是建在 DeepSeek Harness 上的独立产品，不是 Orca 的插件。它的默认主 bot「Chief」能直接创建 bot、建群、派活、叫停，这些靠的是宿主代码里的工具，Orca 的 CLI 没有对应能力。

值得借鉴的是它的规则设计：

- **标签不等于权限**。角色标签只是说明，管理权单独授予，并在工具层强制。
- **呼叫与返回**。bot 之间只在有具体任务时派活，禁止"收到""谢谢"这类寒暄，避免形成回声链。
- **团队情况现查**。每次用 `list_bots` 查当前有谁，不靠记忆。
- **群目标的结构**。目标、验收方法、约束、分阶段，每阶段通过必须附证据，审查交给没做这份工作的成员。
- **新 bot 带 brief**。创建时写明它为什么存在。
- **活文档**。每份设计文档固定写"为什么、已定的行为、不做什么、已知限制、变更"。

它对"判断是否需要建一套 bot 和群"只有一句判据，对"审计并整改现有 bot"没有实现。这两部分是本仓库自己设计的，见 `docs/decisions/admission-criteria.md`。

## 通用多智能体设计的启示

来自两篇不针对 Orca 的文章：

- **编排模式各有适用场景**。主管加 worker 适合清晰的多步任务，缺点是主管是瓶颈；辩论模式适合高风险的一次性决策，成本是 N 倍；自由对话模式"只适合演示，不要用于生产"。
- **系统性失败方式**：互相重复上下文、没有步数上限导致无限委派、没有共享草稿导致重复劳动、向同伴谎报完成。
- **有效的护栏**：每个 bot 和全系统有硬性步数预算；交接内容有固定结构；每次工具调用和消息都留痕。
- **群聊路由**：优先用确定性规则决定谁发言，让模型自由选人只能作兜底并且要有轮次上限。经验阈值是超过 15 轮基本是死循环。
- **一个带 3 到 5 个工具的单 bot 能做的事，就不要用多个 bot。**

## 值得参考的开源实现

| 仓库 | 可借鉴之处 |
|---|---|
| [eljamez/bleeps-and-bloops](https://github.com/eljamez/bleeps-and-bloops) | SOUL 进仓库，带一致性校验脚本。原则是"闸门是脚本，不是提示词" |
| [stratisd-labs/orca-software-factory](https://github.com/stratisd-labs/orca-software-factory) | 四个 bot 的提示词和模型选择，"待粘贴清单"式部署，有 Windows 指南 |
| [syndicate-joe/orca-team](https://github.com/syndicate-joe/orca-team) | 从配置渲染，脚本直写 SOUL.md，`VERIFY.md` 记录文档与实机不符之处 |
| [JxQg/orca-bots](https://github.com/JxQg/orca-bots) | chief 加临时 worker 加 reviewer，跨模型评审，三道人工确认门 |
| [iranolly/orca-bot-rules](https://github.com/iranolly/orca-bot-rules) | 把公共规则同步进多个 bot 的 SOUL.md，先预览再写入，可撤销 |

## 局限

- 群聊机制来自 main 分支源码，已安装的 1.4.314 可能不同。
- Context7 和部分网页抓取工具在调研时不可用，官方文档的核对通过读取官方仓库里对应版本的文档源码完成。
- 没有实际运行过任何一个社区仓库里的脚本。

## 来源

- 官方文档：[Bots](https://orca.dev/docs/bots)、[Bot security](https://orca.dev/docs/bots/security)、[Orchestration](https://orca.dev/docs/cli/orchestration)、[Multi-repo projects](https://orca.dev/docs/model/multi-repo-projects)、[Settings](https://orca.dev/docs/settings)
- 社区文章：[WaytoAGI](https://www.waytoagi.com/en/kb/ai-coding/orca-multi-agent-team-guide)、[好文集](https://haowenji.com/articles/x-2129930926910242817)、[白牙实验室](https://baiyalab.com/notes/orca-bot-army-setup)、[ferstar](https://blog.ferstar.org/posts/goodbye-sessions-hello-bots)
- 通用设计：[四种编排模式](https://ossaihub.com/learn/expert/e-04-multi-agent-orchestration)、[群聊路由设计](https://thread-transfer.com/blog/2026-06-17-multi-agent-group-chat-routing-design)
- 官方仓库 issue：[#48867](https://github.com/stablyai/orca/issues/48867)（协调 bot）、[#46922](https://github.com/stablyai/orca/issues/46922)（群聊交接上限）、[#49924](https://github.com/stablyai/orca/issues/49924)（worker 读不到 SOUL.md）、[#45994](https://github.com/stablyai/orca/issues/45994)（导出 bot）、[#73015](https://github.com/stablyai/orca/issues/73015)（群没有群说明字段）
