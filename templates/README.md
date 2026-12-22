# 场景模具

新场景到来时，首席 bot 在需求入口里用这些模具，把"立项、设计、起草文件"做成可重复的步骤。四样模具对应决策 [0002](../docs/decisions/0002-chief-scope-and-observation.md) 的约定。

| 模具 | 用途 | 什么时候用 |
|---|---|---|
| [立项问卷.md](立项问卷.md) | 向所有者问清新场景的情况，并对照准入标准 | 需求入口的第 1、2 步 |
| [角色原型/](角色原型/) | 总管、开发、测试、评审、运维五种 SOUL.md 骨架 | 第 3 步，用 `scripts/scaffold.py` 生成 |
| [scene.md](scene.md)、[group.yaml](group.yaml) | 场景档案和群设计的模板 | 第 3 步，用 `scripts/scaffold.py init` 生成 |
| [数量上限.md](数量上限.md) | 每个场景建几个 bot、全团队的上限 | 立项问卷的"数量"一节 |

## 脚本怎么用

```
python scripts/scaffold.py init --scene <短名> --name <场景显示名> (--group <群名> | --no-group) [--repo-root <仓库路径前缀>] [--project <Orca 项目名>]
python scripts/scaffold.py add  --scene <短名> --role lead   --name <短名>-总管 --dir <仓库目录名> [--project <Orca 项目名>]
python scripts/scaffold.py add  --scene <短名> --role product --name <短名>-产品 --dir <仓库目录名> [--project <Orca 项目名>]
python scripts/scaffold.py add  --scene <短名> --role dev    --name <短名>-<角色> --dir <仓库目录名> --repo <仓库名> [--repo-label <用途>] [--stack <技术栈>] [--selftest <自测命令>] [--owns-contract] [--contract-from <提供契约的仓库>]
python scripts/scaffold.py add  --scene <短名> --role test   --name <短名>-测试 --dir <仓库目录名>
python scripts/scaffold.py add  --scene <短名> --role review --name <短名>-评审 --dir <仓库目录名>
python scripts/scaffold.py add  --scene <短名> --role ui     --name <短名>-设计 --dir <目录名> [--project <Orca 项目名>]
python scripts/scaffold.py add  --scene <短名> --role ops    --name <短名>-运维 --dir <仓库目录名> --repo <工作仓库名> --server-info-file <服务器信息文件名> [--project <Orca 项目名>] [--repo-label <用途>] [--purpose <职责>]
```

- 默认只演练，打印会生成和改动哪些文件；加 `--apply` 才写入仓库。
- 生成的文件都带 `status: planned`。所有者在卡片上点了 Create bot、群建好、验收通过之后，再把状态改成 `active`。实机上还没有的 planned bot，`scripts/diff.py` 报告为"已登记，尚未创建"，不算问题。
- `--dir` 是仓库里的定义目录名。实机目录名由 Orca 在建 bot 时决定，登记表里先写成和 `--dir` 相同，建完后回填。
- 先加总管，再加其他角色：产品、开发、测试、评审的 SOUL.md 里要写总管的名字。
- 产品设计（product）需要总管，规则组 `product` 在通用规则之外加两条：按需求基准出草案、定稿前只出草案；它不写业务仓库代码。
- 运维（ops）不需要总管，也不进群。用 `--no-group` 立项的场景不建群，只能加运维类（ops）或通用 UI（ui）的 bot；运维类的 bot 要用 `--repo` 指定放部署脚本和台账的工作仓库。
- 通用 UI（ui）不需要总管，也不进群，按请求为所有场景和所有者做 UI 设计、HTML 原型和走查；它没有业务仓库，规范和原型写在自己的实机目录。
- 带仓库的开发 bot 加进来之后，脚本会把仓库表同步到总管和测试的 SOUL.md，来源是场景档案里的仓库表。
- 团队规则块由 `scripts/render.py` 从 `rules/business-rules.md` 生成，不要手改。

## 生成之后

1. 首席按立项问卷补全场景档案里的接口契约表。
2. 需求入口的第 4 步：所有者审批。
3. 第 5 步：`orca bot create --offer` 逐个提议；所有者按操作清单建群、绑定项目、设权限；同步 SOUL.md。
4. 第 6 步：上岗测试和群的空跑，结果写进 `docs/acceptance/`。

现有的 ioc 场景是手工起草的，比模板多了一些针对性的内容（例如具体的技术栈和契约归属）。新场景以模板为准，ioc 的定义保持原样。
