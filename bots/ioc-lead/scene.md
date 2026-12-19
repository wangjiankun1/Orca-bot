# ioc 场景档案：由 ioc-总管 维护

## 仓库与负责人

| 仓库 | 用途 | 技术栈 | 负责的 bot |
|---|---|---|---|
| `hlj_ioc_zhibiaoguanli_qiandaun` | 指标管理前端 | Vue 2 | ioc-前端-指标 |
| `hlj_ioc_zhuantiyingyonggoujian_qd` | 专题应用构建前端 | Vue 2、Vue CLI 4、yarn、Less | ioc-前端-专题 |
| `hlj_ioc_zhibiaoguanli_houduan` | 指标管理后端 | RuoYi-Cloud 微服务、Java 8、Spring Boot 2.2 | ioc-后端-指标 |
| `hlj_ioc_index_manager` | 索引管理后端 | Java、Maven | ioc-后端-索引 |

仓库的本地路径前缀是 `D:\myjob\heilongjiang_ioc_lingji_pro\`。

## 接口契约

每个后端仓库管理自己的接口契约，文件在各自仓库的 `docs/api-contract.md`。前端以契约文件为准，契约没写的先问，不猜。

| 提供方 | 契约文件 | 使用方 |
|---|---|---|
| ioc-后端-指标 | `hlj_ioc_zhibiaoguanli_houduan/docs/api-contract.md` | ioc-前端-专题、ioc-前端-指标、ioc-测试 |
| ioc-后端-索引 | `hlj_ioc_index_manager/docs/api-contract.md`（首次改接口时创建） | ioc-前端-指标、ioc-测试 |

契约变更流程：后端先更新契约，再在群里通知前端和测试，然后才实现。

## 群

| 群 | 用途 | Replies |
|---|---|---|
| ioc-讨论 | 方案讨论、红蓝对抗 | Only when mentioned |
| ioc-开发 | 流水线接力 | Only when mentioned |

讨论群的方案写成文件放进 `docs/handoffs/`，由所有者在开发群里 @ ioc-总管 启动实现。

## 暂未建立的角色

产品、UI、文档三个角色暂不建 bot，因为目前没有相应的素材和规范。需要时由首席 bot 按准入标准评估。
