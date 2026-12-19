# 操作手册：从零建立 bot 团队

所有者按这里的步骤在 Orca 界面里操作。每完成一项，回复首席 bot"已完成"，它会在 `docs/runbooks/setup-status.md` 里记录。

界面名称以英文为准，括号里是中文界面下可能的叫法。Orca 版本 1.4.314。

## 第 1 步：全局默认权限

目的：新建的 bot 默认跟随全局权限。原来是 Full access，改成 Manual 后漏改的新 bot 也安全。

1. 打开 **Settings**（`Ctrl+,`），进入 **Agents** 页。
2. 找到 **Agent permissions**。
3. 选择 **Manual**。

代价：你自己新开的会话也会先询问再执行。需要时在聊天输入框上方把权限切成 Full access，只对那个会话生效。已经打开的会话不受影响。

## 第 2 步：新建首席 bot

1. 在侧栏的 **Bots** 区点 **+**（**New bot or group**），选 **New bot** → **Start from scratch**。
2. 名字填 `首席`，选一张头像。
3. 在 _Who it is and what it does_ 里填：
   ```
   管理所有者的 Orca bot 团队：记录需求、设计 bot 和群、审计现有 bot 并提出整改。不参与任何业务工作。
   ```
4. 点 **Change**，确认运行位置：这台电脑、agent 选 **Claude Code**。
5. 如果对话框里有 **Link to a project**，选 `Orca-bot`。
6. 点 **Create**。
7. 打开首席 bot 的设置页，逐项确认：
   - **Permissions**：选 **Ask for approval**。
   - **Project** → **Bound project**：选 `Orca-bot`。
   - **Look around**：关闭。
   - **Memory upkeep**：保持默认。
8. 把首席 bot 在实机上的目录名回填到 `bots/registry.yaml` 的 `folder`。目录是 `C:\Users\<你>\.orca\bots\` 下新建的文件夹，名字由 Orca 决定，不一定是 `chief`。
9. 经所有者批准后运行 `python scripts/sync.py --apply --only 首席`，把 `chief/SOUL.md` 写进它的目录。

第 9 步是一次性的：此时还没有别的 bot 能代劳，所以由所有者在仓库里直接运行脚本。之后首席 bot 的 SOUL.md 只能由所有者亲手修改仓库里的文件，再经批准同步。

## 第 3 步：建多仓库项目 ioc

目的：让需要跨仓库的 bot 能看到全部 4 个仓库。

官方文档给了两种做法。先试 A，不行再用 B。

**方式 A：把一个已有的单仓库项目扩成多仓库项目**

1. 在侧栏对 `hlj_ioc_zhibiaoguanli_houduan` 项目打开 **Project Settings**。
2. 进入 **Repositories & folders**，点 **Add**。
3. 依次添加另外 3 个仓库：
   - `D:\myjob\heilongjiang_ioc_lingji_pro\hlj_ioc_zhibiaoguanli_qiandaun`
   - `D:\myjob\heilongjiang_ioc_lingji_pro\hlj_ioc_zhuantiyingyonggoujian_qd`
   - `D:\myjob\heilongjiang_ioc_lingji_pro\hlj_ioc_index_manager`
4. 如果界面上能改项目显示名，改成 `ioc`。改不了就保持原名，告诉首席 bot 实际叫什么。

这样 4 个仓库都在一个项目里，原来绑定这个项目的 `ioc-后端-指标` 不用改绑定。

**方式 B：用父目录新建一个项目**

如果方式 A 在界面上做不到：

1. 侧栏 **Add project**，选择文件夹 `D:\myjob\heilongjiang_ioc_lingji_pro`。
2. Orca 会扫描里面的 git 仓库并建成 **Multi-Repo Project**。
3. 注意：这个目录里还有 2 个大屏仓库（`hlj_ioc_daping_hd`、`hlj_ioc_daping_qd`）和 2 份 Office 文件，会被一起扫进去。扫描后如果有办法移除成员，把这两个大屏仓库移除；移除不了就告诉首席 bot，由它记录实际成员。
4. 项目名用 `ioc` 或 Orca 默认的名字，告诉首席 bot 实际叫什么。

这种方式下新项目名可能和原有的单仓库项目重名，以后在 **Bound project** 下拉框里按仓库数量区分：有 4 个成员的是多仓库项目。

## 第 4 步：确认 ioc 项目没有多余的东西

绑定项目后，bot 会加载项目的技能、环境变量和 MCP 作用域。添加仓库后看一眼：

1. **Project Settings** → **MCP servers**：应该都是 **Inherited** 或没有。
2. **Project Settings** → **Secrets & environment**：不应该有项目级的变量。有的话告诉首席 bot。

项目密钥需要你逐个授权，默认不带，这一项不用动。

## 第 5 步：整改现有的 4 个 bot

对每个现有 bot，打开它的设置页：

| 现有名字 | 改成 | Bound project |
|---|---|---|
| `visual-前端` | `ioc-前端-专题` | `hlj_ioc_zhuantiyingyonggoujian_qd`（保持不变） |
| `ioc-后端` | `ioc-后端-指标` | `hlj_ioc_zhibiaoguanli_houduan`（保持不变） |
| `ioc-测试` | `ioc-测试`（不变） | `ioc` |
| `rv-评审` | `ioc-评审` | `ioc` |

每个 bot 都要做：

1. **Permissions**：确认是 **Ask for approval**。
2. **Look around**：关闭。
3. **Bound project**：按上表设置。
4. 改名：找到 **Rename** 入口，改成上表的名字。找不到入口就保留原名，告诉首席 bot。

改完名字后，回复首席 bot。它会更新 `bots/registry.yaml` 里的对应关系，然后运行 `python scripts/sync.py` 给你看演练结果。你批准后它加 `--apply`，把新的 SOUL.md 写进这 4 个 bot。它们的记忆保持不变。

## 第 6 步：新建 3 个 bot

对下面 3 个，让首席 bot 在它的聊天里发出提议，你在卡片上点 **Create bot**：

| 名字 | 一句话职责 | Bound project |
|---|---|---|
| `ioc-总管` | 协调 ioc 开发场景：拆单、在开发群里接力、收口汇报。不写代码。 | `ioc` |
| `ioc-前端-指标` | 负责指标管理前端 hlj_ioc_zhibiaoguanli_qiandaun 的开发与自测。 | `hlj_ioc_zhibiaoguanli_qiandaun` |
| `ioc-后端-索引` | 负责索引管理后端 hlj_ioc_index_manager 的开发，并维护接口契约。 | `hlj_ioc_index_manager` |

每个 bot 创建后：

1. 在设置页确认 **Permissions** 是 **Ask for approval**，**Look around** 关闭，**Bound project** 按上表。
2. 把实机上的目录名告诉首席 bot。查看方法：`orca bot list` 不显示目录名，目录是 `C:\Users\<你>\.orca\bots\` 下新出现的文件夹。
3. 首席 bot 更新登记表，经你批准后用同步脚本写入 SOUL.md。

## 第 7 步：建两个群

见 `group-setup.md`。

## 第 8 步：验收

1. 让首席 bot 给 7 个业务 bot 各发一组只读测试题，并让它们复述自己的 Never 条目。
2. 在 `ioc-开发` 群里做一次空跑：用一个不需要改代码的小方案走一遍接力。
3. 首席 bot 运行 `python scripts/diff.py`，结果应该是"仓库与实机一致"。

## 中断后怎么继续

打开 `docs/runbooks/setup-status.md`，上面记录了已完成到哪一步。
