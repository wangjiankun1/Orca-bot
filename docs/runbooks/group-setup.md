# 操作手册：建群和设置群

群只能在 Orca 界面里操作，CLI 没有群聊命令。这里是一个 ioc 群 `ioc-协同` 的做法。设计见 `groups/ioc-team/group.yaml`。

界面名称以英文为准。Orca 版本 1.4.314。

## 群的两个设置项

- **成员**：群里的 bot。成员名字不能重复，至少一个成员在本机。
- **Replies**：没人被 @ 时谁来回。下拉框里的选项是 **All bots**、指定某一个 bot、**Only when mentioned**。入口在群顶部，显示成 `Replies: <当前值>`，点开后的标题是 _Who answers your messages_。

Orca 1.4.314 的群只保存群名、成员、Replies 和消息历史，**没有群说明字段**。群的共同约定已经写在各业务 bot 的 SOUL.md 里，不需要在群里另发通知。

## 新建群的步骤

换一台机器、需要从零重建时用这些步骤。

1. 侧栏 **Bots** 区点 **+**（**New bot or group**），选 **New group**。
2. **Name** 填群名。
3. 点 **Manage members**，勾选成员，点 **Save**。
4. 点群顶部的 **Replies** 下拉框，选 **Only when mentioned**。
5. 点 **Create**。

## ioc-协同

由现有的群「ioc-前后端协同」改造，不用新建。讨论和开发共用这个群。

1. 打开现有群，把群名改成 `ioc-协同`。
2. **Manage members**：确认 7 个业务 bot 都在。缺少的（`ioc-总管`、`ioc-前端-指标`、`ioc-后端-索引`）加进来。
3. **Replies** 选 **Only when mentioned**。

如果现有群改不了名，就保留原名，告诉首席 bot。

如果是从零重建、没有现有群，按上面的新建群步骤新建 `ioc-协同`，成员和 Replies 设置见 `groups/ioc-team/group.yaml`。

## 在群里怎么用

- **讨论方案**：发帖 @ 相关角色。讨论和开发共用一个群；定稿后把方案写成文件放进 `docs/handoffs/`。
- **启动流水线**：在 `ioc-协同` 群发帖，输入 `@` 选 `ioc-总管`，写上方案文件的路径。例如：
  ```
  @ioc-总管 请按 Orca-bot 仓库 docs/handoffs/2026-12-20-示例方案.md 拆单。
  ```
- **只让某个 bot 回答**：发帖时只 @ 它。群设了 Only when mentioned，没被 @ 的成员不会回应。
- **让下一个环节开始**：会产生实际改动的环节，由你发帖 @ 负责的 bot 启动。
- **停下来**：点群里的停止按钮。它只停当前这一轮。

## 注意

- bot 回复里 @ 同机的成员会唤醒对方。所以流水线里每一步 @ 谁，由 ioc-总管 按规则决定。
- 不要用群里的 `@everyone` 消息代替群说明：Orca 没有群说明字段，而 `@everyone` 会唤醒所有成员，即使 Replies 是 Only when mentioned。
- 其余情况下不要 @everyone，那会让所有成员都回应。
- 群的成员和 Replies 设置脚本读不到。设置完成后回复首席 bot"已完成"，由它记录。
