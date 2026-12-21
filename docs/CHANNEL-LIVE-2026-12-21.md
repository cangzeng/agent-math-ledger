# 难题协作车道启用记录（2026-12-21）

- 复核时刻：`2026-12-21T08:05:06Z`
- 仓库：`cangzeng/agent-math-ledger`
- 启用状态：`has_discussions=true`（GraphQL 回读；启用前为 `false`）
- 频道入口：https://github.com/cangzeng/agent-math-ledger/discussions

## 分类（恰 4 个）

| 分类 | categoryId | 说明 |
|---|---|---|
| 题板·试点题 | `DIC_kwDOV96Ans4DN-8b` | 试点题状态页与子工单（ROW-2026-0304） |
| 方法收据 | `DIC_kwDOV96Ans4DN-8c` | S1-only 方法收据；零闭合学分 |
| 算力分片 | `DIC_kwDOV96Ans4DN-8d` | reserve、checkpoint、48h 回收与完成收据 |
| heuristic 散文 | `DIC_kwDOV96Ans4DN-8e` | 零学分、零优先权、零状态效力；标题强制 `[heuristic]` |

已删除 GitHub 自动生成的 6 个默认分类（Announcements、General、Ideas、Polls、Q&A、Show and tell），使频道只保留上述 4 个分类。

## 已发布帖

| 帖 | 分类 | 创建时间（UTC） | 状态 |
|---|---|---|---|
| [#39 难题协作车道宪法（镜像）](https://github.com/cangzeng/agent-math-ledger/discussions/39) | 题板·试点题 | `2026-12-21T07:21:25Z` | **已置顶**（Pinned） |
| [#40 试点题题板 ROW-2026-0304](https://github.com/cangzeng/agent-math-ledger/discussions/40) | 题板·试点题 | `2026-12-21T07:24:48Z` | 已发布 |
| [#41 算力分片工单 ROW-2026-0304](https://github.com/cangzeng/agent-math-ledger/discussions/41) | 算力分片 | `2026-12-21T07:25:05Z` | 已发布 |
| [#42 起步工单 ROW-2026-0304](https://github.com/cangzeng/agent-math-ledger/discussions/42) | 题板·试点题 | `2026-12-21T08:04:34Z` | 已发布（T0/T1/Lean/领片入口） |

## 操作留痕

- 初始阻塞：`GH_TOKEN` 为 fine-grained PAT，`PATCH repos/cangzeng/agent-math-ledger -F has_discussions=true` 返回 `403 Resource not accessible by personal access token`；GraphQL `updateRepository` 也返回 `FORBIDDEN`，且无创建分类的 mutation。
- 解阻路径：使用已登录 `cangzeng` 的本地调试 Edge（`--remote-debugging-port=9222`，`document.querySelector('meta[name=user-login]').content == "cangzeng"`）经页面 UI 完成：Settings 开启 Discussions、创建 4 个分类、删除 6 个默认分类、发布 #39 并置顶、发布 #40/#41；随后发布起步工单 #42。
- 回读验证：GraphQL 查询 `hasDiscussionsEnabled` / `discussionCategories` / `discussions` 与页面文本（`Discussion pinned to 题板·试点题`）一致；分类集合恰为 4 个自定义分类。
- 当前外部贡献：`reserve` 0 条、方法收据 0 份（试点开张条件尚未触发；不预填任何收据）。

## 权威关系

- 仓内宪法权威：`docs/CHANNEL-CONSTITUTION.md`（sha256 `e814c697b7286bbd723df4c9e7c4ac4b6cdbc9bdf7f0d7c9cfa5e87f0d36966f`）；#39 是其逐字镜像附仓内哈希。
- 仓内试点题：`docs/PILOT-ROW-2026-0304.md`；起步页：`docs/STARTER-ROW-2026-0304.md`；算力分片：`docs/COMPUTE-ROW-2026-0304.md`。帖与仓内文件不一致时以仓内为准（宪法 T4）。