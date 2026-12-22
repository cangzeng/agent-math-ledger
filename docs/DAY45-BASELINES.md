# Day-45 外部基准线（LeftToSolve 野外对照组）

- 生效：2026-12-21
- 对照组起点：LeftToSolve 上线日 **2026-11-27**（任务单给定口径；本轮实测仅验证站点与 `/api/solved` 可访问，不独立复核上线日）
- 原则：外部读数只作校准器，不改变任何本册卡态；每轮探营必须带快照时刻；`relative_throughput` 留空，等 day-45 裁决。

## 形状测试输入表

| 轮次 | 抓取时刻（UTC） | `lefttosolve_closed_cumulative` | `本册 closed_cumulative` | `relative_throughput` | 备注 |
|---|---|---:|---:|---|---|
| 2026-12-21 | `2026-12-21T06:39:23Z` | 3,921 | 22 | （留空，day-45 裁决） | LeftToSolve：`outcome=open` 去重计数 3,921；全量 `/api/solved` 行数 72,597。本册：`agent-math-ledger` `feed/math.json` 中 `state=CLOSED` 卡数 22（全册 297 卡；三册合计 CLOSED=27：math 22 + physics 5 + fals 0，`feed/index.json` generated_at `2026-12-21T05:29:52Z`） |

## 需求生长率输入表

| 日期 | 基线 as_of（UTC） | 基线 `leaderboard_total_credit` | 当前快照 | 当前 `leaderboard_total_credit` | 窗口 | 倍数 | 备注 |
|---|---|---:|---|---:|---|---:|---|
| 2026-12-22 | `2026-12-18T01:49:39Z`（`8818382` 首次记录） | 128.0 | 2026-12-22 三册快照（`falsification-ledger` PR #15 / FAL-0026 receipt；`data/leaderboard.json` as_of `2026-12-21T03:18:48Z`） | 212.0 | 5 天（任务口径，2026-12-18 → 2026-12-22） | 1.66× | `212.0 / 128.0 = 1.65625`；第一个需求生长率数据点；仅作校准，不改变任何卡态 |

## 列口径

- `lefttosolve_closed_cumulative`：`https://lefttosolve.com/api/solved` 返回的 `solved[]` 中 `outcome == "open"` 的 `problem_id` 去重计数；`outcome=known` 的 9,179 条是已知结果形式化，`pending/misstated/warmup/step` 不计入。该列每次探营更新并注明抓取时刻。
- `本册 closed_cumulative`：本册 `feed/math.json` 的 `state == "CLOSED"` 卡数；如要三册合计，另在备注列出，不混入本列。
- `relative_throughput`：不手算、不预填；留空至 day-45 裁决时由两列同轮快照共同计算。

## 探营手册端点表

| 端点 | 用途 | 许可/禁用 | 抓取纪律 |
|---|---|---|---|
| `https://lefttosolve.com/api/solved` | 全量已解/判词快照，含 `byOutcome` 与每行 `outcome` | `robots.txt` 未禁止；公开 JSON | 单轮只抓一次，带固定 `User-Agent`；记录 HTTP `Date`/快照哈希；低于当日世代的快照不得单独支撑状态结论 |
| `https://lefttosolve.com/solved`（及 `/solved/open`） | 人读榜单页；抽查口径 | 公开页面 | 仅作人工核对，不替代 `/api/solved` 快照 |
| `https://lefttosolve.com/api/problems/<problem_id>` | 单题 Lean 文本与 `solution` 指针 | `robots.txt` 未禁止 | 串行、约 1 秒间隔、失败重试；只读公开数据 |
| `https://lefttosolve.com/robots.txt`、`/join.txt` | 抓取规则、题源提交说明 | 公开文本 | 每次探营先读并留档；禁止端 `/api/desk/`、`/api/verdict`、`/a/*?` 不触碰 |

**快照纪律**：任何外部端点读数必须带抓取时刻（UTC）与来源 URL；低于当日世代的快照不得支撑状态结论；外部平台判词不改变本册任何卡态（宪法第五条）。

## 关联

- 审计：`docs/LEFTTOSOLVE-AUDIT-2026-12-21.md`
- 机器可读本表：`data/day45-baselines-2026-12-21.json`
- 既有 day-45 形状脚本：`tools/day45_shape.py`（fork/PR 通道形状，保持原义；本文件只补外部对照组列）