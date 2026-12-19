# ioc 场景档案

由首席 bot 维护，记录 ioc 场景的设计和现状。业务 bot 读不到这份文件；它们需要的仓库和负责人表写在各自的 SOUL.md 里。

## 仓库与负责人

| 仓库 | 用途 | 技术栈 | 负责的 bot |
|---|---|---|---|
| `hlj_ioc_zhibiaoguanli_qiandaun` | 指标管理前端 | Vue 2 | ioc-前端-指标 |
| `hlj_ioc_zhuantiyingyonggoujian_qd` | 专题应用构建前端 | Vue 2、Vue CLI 4、yarn、Less | ioc-前端-专题 |
| `hlj_ioc_zhibiaoguanli_houduan` | 指标管理后端 | RuoYi-Cloud 微服务、Java 8、Spring Boot 2.2 | ioc-后端-指标 |
| `hlj_ioc_index_manager` | 索引管理后端 | Java、Maven | ioc-后端-索引 |

仓库的本地路径前缀是 `D:\myjob\heilongjiang_ioc_lingji_pro\`。4 个仓库都在 Orca 的多仓库项目 `heilongjiang_ioc` 里。

## 接口契约

契约由提供接口的后端仓库各自维护，文件在各自仓库的 `docs/api-contract.md`。按接口记录归属：

| 接口的使用方 | 提供方 | 契约文件 | 状态 |
|---|---|---|---|
| ioc-前端-专题 | ioc-后端-指标 | `hlj_ioc_zhibiaoguanli_houduan/docs/api-contract.md` | v0.5（2026-12-19） |
| ioc-前端-指标的大部分接口 | ioc-后端-指标 | 同上 | 所有者 2026-12-19 确认 |
| ioc-前端-指标的索引规则生成接口（`/index/manager/api/generate/index`，见其 `src/api/indicators/governance/asset/indexRule.js:42`） | ioc-后端-索引 | `hlj_ioc_index_manager/docs/api-contract.md` | 尚未建立，该后端第一次改接口时创建 |
| ioc-测试、ioc-评审 | 不提供接口 | 以各提供方的契约为准 | 只读 |

契约变更流程：后端先更新契约，再实现。需要让使用方知道的变化写进契约或事项，由使用方下次工作时读取，不单独 @ 告知。

## 群

| 群 | 用途 | Replies |
|---|---|---|
| ioc-协同 | 讨论业务方案并启动实现 | Only when mentioned |

业务方案在群里形成：所有者发帖提需求，相关 bot 讨论，ioc-总管 汇总并请所有者确认后拆单，接任务时建事项。所有者在群里做出的、会改变某个 bot 做法的决定，由首席在巡检时对照它的记忆和 SOUL.md，提出升格建议。

## 现状与已知问题（2026-12-19）

- 已跑通一次只读接力空跑（7 环）和一次真实任务：契约 v0.4 更新到 v0.5，由所有者在群里决定并经合并推送。
- 已发现、待观察或待处理：
  - 通知回声：为告知契约来源，前端-指标 被通知三次、回了两次"收到""知悉"。团队规则已禁止为告知而 @，效果待下次真实任务检验。
  - 规则漂移：评审的分级在记忆里是 P0/P1/P2，SOUL.md 是另一套，已补上对应关系；前端-指标的契约来源已按所有者的决定写进它的 SOUL.md。
  - 索引管理后端没有契约文件。
  - 权限：3 个新 bot 的权限未固定、首席曾是 Accept edits。处理结果见 `docs/runbooks/setup-status.md`。
- 角色利用率尚无结论，团队 2026-12-18 才开始运行。
- 暂不建立的角色：产品、UI、文档，目前没有相应的素材和规范。

## 变更记录

| 日期 | 变更 |
|---|---|
| 2026-12-19 | 由首席接管维护；按接口记录契约归属；补充现状 |
