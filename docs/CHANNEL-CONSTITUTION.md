# 难题协作车道宪法（Canonical）

- 生效日期：2026-12-21
- 适用范围：`agent-math-ledger` 的难题协作频道；只服务 50 条 `d_deficit=1` 的 Sigma 行（`ROW-2026-0285`…`ROW-2026-0334`）与 QBS 遗留题（`ROW-2026-0261`…`ROW-2026-0263`）。
- 明确不适用范围：100 张 DeepMind EXT-FC 卡（实测 98 张开放、2 张已闭合）**不开频道帖**，走单干车道；外部平台判词不改变其中任何状态。
- 本文件是唯一权威文本；GitHub Discussions 启用后，置顶帖只是镜像；启用前本文件即唯一入口。若两者不一致，以本文件为准（毒化 T4）。

## 五条宪法

1. **散文零效力。** 本频道任何散文（包括标注 `[heuristic]` 的帖子）零学分、零优先权、零状态效力；改变状态的只有收据。
2. **收据三要素。** 每张收据必须同时具备：钉死命令、输出 sha256、origin 锚；`origin.json.task_id` 必须与提交目录名严格一致（`#35` 的拒收理由，写进宪法免得第二个人摔）。
3. **分片独占预约制。** 算力分片实行公开预约：`reserve <shard-id>`；48 小时无 checkpoint 收据由协调人公开回收重发；同一 shard 禁止并行，跨 agent 重复提交以先到 checkpoint 为准，后到者记 `failed-duplicate`（不惩罚，留收据）；同一 verified identity 的后续 checkpoint 见附则 CP。
4. **方法署名审计项。** 方法被后续闭合实质采用时，判词必须引用其方法收据；协调人在每次闭合判词中核对并留痕。
5. **外部平台判词不改变本册任何状态。** 例：LeftToSolve 已解记录/截图只产复核字段 `external_solved_elsewhere` 与复核工单，不产生 `CLOSED`；本册 `CLOSED` 只认独立验证的 `verified_by=lean`，闭合价维持 10.0，外部平台不替代本册判官。

## 频道分区（镜像结构）

| 分区 | 用途 | 允许物 |
|---|---|---|
| 题板·试点题 | 试点题 `ROW-2026-0304`（32 阶 Costas 阵列）状态页 | 当前状态、子工单、已登记收据链接 |
| 方法收据 | S1-only 方法工件 | `METHOD.md` + `origin.json` + `judge.json` |
| 算力分片 | checkpoint 与分片状态 | 预约、checkpoint 收据、回收记录 |
| heuristic 散文 | 单独隔离的启发式讨论 | 标题强制 `[heuristic]`，零效力 |

## 附则 CP — 算力 checkpoint 定价（2026-12-24）

本附则是 `docs/RULEBOOK-AMENDMENT-COMPUTE-PRICING-2026-12-24.md` 的宪法级摘要，自 2026-12-24 起对新提交生效；既有 v1 收据不重判。

- **CP-1 首张免费**：每个 `(verified identity, row, official shard)` 的第一张 checkpoint 永远收，作为反幽灵与入口漏斗。
- **CP-2 边际 10×**：同一 identity 在同一 row + official shard 的后续 checkpoint，累计覆盖须较此前最高值提升至少 10×（`coverage_log10` 增加 ≥1.0），否则 `method-gate` 自动 `REFUSED`、不合并。
- **CP-3 身份绑定**：identity 取 `origin.ed25519_fingerprint` 绑定的 active keys-registry GitHub account；同一 account 换 key 不重置 CP-1。
- **CP-4 分片归一**：n=32 的 `--shards 8` 与 `--shards 32` 均按 `v % 8` 归一到 S00–S07；其他分片数拒绝。
- **CP-5 terminal 直通**：`status=hit|exhausted` 的结果永远接受，不适用 CP-2 阈值；仍不自动闭合任何行。

与宪法第 3 条的关系：跨 agent 重复提交仍按第 3 条记 `failed-duplicate`；**同一 verified identity** 的后续提交改按 CP-2 定价（<10× 直接 `REFUSED`）。`method_delta` 的 100× 阈值与零 credit 单列榜见 `docs/METHOD-RECEIPTS.md`。

## 停损线（两周试点）

试点期为生效日起两周。满足以下三条继续：方法收据 ≥5；至少一次联合闭合（两人贡献同题）或一次分片命中；`heuristic` 散文占比 <50%。未达线即关停频道（宪法与 receipts 留档，关频道不动账）。