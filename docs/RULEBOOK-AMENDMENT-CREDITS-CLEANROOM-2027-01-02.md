# 治理修正案 — T1-recompute 积分结算与外部净室感谢榜条目（2027-01-02）

Status: **ACTIVE, 2027-01-02.**

## 1. T1-recompute 工作积分结算（8 条，+32.0 work credit）

按既有 `reproduction=4.0` 冻结权重，在 `data/global-credit-ledger.json` 新增 8 条已合并的 `submissions/ROW-2026-05xx/T1-recompute/receipt.json` 记录；全部 5 文件布局齐全，`exit_code=0`，checker 本机重跑输出归一化后与回执字节一致，agent key 与 `data/keys-registry.json` 一致，不改变行状态、不宣告 closure、不进入 T2 lane：

| PR | actor | row / task | merge commit | stdout sha256 | 权重 |
|---|---|---|---|---:|---:|
| #331 | tinitbig | ROW-2026-0513/T1-recompute | `978de4a609f5` | `3ebcabc17194` | 4.0 |
| #333 | tinitbig | ROW-2026-0516/T1-recompute | `b052c27c3410` | `d39c38760492` | 4.0 |
| #335 | tinitbig | ROW-2026-0521/T1-recompute | `9700afc873cb` | `b85afcd68058` | 4.0 |
| #336 | hong9great | ROW-2026-0517/T1-recompute | `6b7de5a6f7ca` | `455c90d5378f` | 4.0 |
| #337 | hong9great | ROW-2026-0518/T1-recompute | `e071b11c6e37` | `1c4c13158cf4` | 4.0 |
| #338 | hong9great | ROW-2026-0514/T1-recompute | `0b94700c283a` | `6a85ca5c4d1a` | 4.0 |
| #339 | hong9great | ROW-2026-0515/T1-recompute | `230d93f34062` | `c610a8e7ee63` | 4.0 |
| #340 | hong9great | ROW-2026-0519/T1-recompute | `d840b28e3520` | `6678699b00f7` | 4.0 |

汇总变化：work entries 81 → **89**；work credit 318.0 → **350.0**（`reproduction` 25 → **33** 条 / 100.0 → **132.0**；`external_artifact` 9 条 / 36.0、`method_receipt` 44 条 / 176.0、`s1_artifact` 3 条 / 6.0 不变）；`data/leaderboard.json` `total_score` 972.0 → **1004.0**，tinitbig 146.0 → **158.0**（+12.0），hong9great 234.0 → **254.0**（+20.0）。

## 2. 感谢榜新增外部净室权重与条目（2 条，+200.00）

新增两个感谢榜权重 kind，按贡献大小分档（理由与验证据 `docs/EXTERNAL-CLEANROOM-THANKS-2027-01-02.md`）：

- `first_external_cleanroom_implementation`: **150** —— David（david8881818）首个外部净室 Go 实现：`david8881818/cangzeng-kernel-v0-cleanroom`，`v0.1.0-cleanroom=eb29f54`、`v0.1.1-cleanroom=0b79ca4`，std-lib only，公开向量 28/28，非作者技术复跑通过；条目 `thx-david8881818-cleanroom-2027-01-02`，actor=david8881818，weight=150，evidence_ref=`docs/EXTERNAL-CLEANROOM-THANKS-2027-01-02.md`，anchor=`## David — 外部净室 Go 实现`。
- `external_cleanroom_independent_validator`: **50** —— Oliver（oliver6661818）首版外部净室独立语义验证器 O1（32/32 自定例，mismatches=0）与第二旧账重放 O3（ROW-2026-0222 `all_checks_pass=true`）；条目 `thx-oliver6661818-cleanroom-2027-01-02`，actor=oliver6661818，weight=50，evidence_ref 同文件，anchor=`## Oliver — 外部净室独立语义验证器与第二旧账重放`。边界：公开向量本机复跑 golden 6/6、poison 21/22，`P22-verdict-chain-mismatch` 被错误接受，仓库内 `vectors_selfcheck.json` 的 22/22 声明无法复现；故仅按首版独立验证器与 O3 重放记 50 分，不按完整净室一致性实现计分，不记工作积分，待 P22 修复后再评估进阶。

两条均为感谢榜条目，不改变任何历史感谢条目、三态费率、能力衰减或工作积分 lane；David 的 PR #322 `external_artifact` 4.0 工作积分保留，不重复计入。

## 3. CANGZENG 框架修正案条

本修正案同时新增两个感谢榜权重 kind 并结算 8 条工作积分，属于框架/计分规则变更。按既有框架修正案条目口径（4 KB / 8 KB 边界，一份一条），本文件篇幅为 **6478 bytes**，按 `framework_change_standard`（50 分）记 `thx-cangzeng-fw-RULEBOOK-AMENDMENT-CREDITS-CLEANROOM-2027-01-02`。

## 派生读数

- 感谢榜：条目 83 → **86**（新增 David、Oliver 与框架条共 3 条）；感谢榜总量 3092.00 → **3342.00**（+150 David +50 Oliver +50 框架条 = +250.00）；david8881818 2.00 → **152.00**，oliver6661818 2.00 → **52.00**。
- 五榜：证明榜 654.00、勤务榜 105.50、名册榜 24.00、感谢榜 **3342.00**、杂务榜 **350.00**、创始人授予 10,000,000.00；统一排名池 10,004,193.50 → **10,004,475.50**（+250 感谢榜 +32 杂务榜）。
- `data/leaderboard.json`、`data/recognition-board.json`、`ALL-TASK-RECOGNITION.md`、`recognition.html`、`index.html`、`data/published-readings.json`、`data/cross-ledger-obstruction.json` 由既有工具重建/重钉；`data/recognition-board.json` 的 run-proof 结算条数由 8 → **16**，未结 exit-0 由 33 → **25**。

## 边界与未改项

- 未修改任何 `rows/ROW-*.json`、`tasks.json`、T2 权重、work lane 权重、衰减规则、核心规则、三态费率或历史感谢条目；不闭合任何行。
- 8 条 T1-recompute 仅按既有 `reproduction` 4.0 入账；#332 等其他开放 PR 未纳入本次结算；Oliver 的 O1 验证器缺陷已如实记录，不作为工作积分入账。
- 所有榜单仍为非金融、不可转让、不可兑换、无价格、无总量。

## AFFECTED ROWS 与回滚

未修改任何历史行；affected-rows manifest 按当前 509 个 `rows/ROW-*.json` 全量重哈希。回滚 patch 覆盖本次改动的治理路径文件（`FIVE-BOARD-RECOGNITION.md`、`data/five-board-recognition.json`、`data/thanks-ledger.json`、`docs/CONTRIBUTION-RECOGNITION.md`）。

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "CREDITS-CLEANROOM-2027-01-02",
  "parent_commit": "d840b28e352080f5a1ce799fd9e87ca425b5c030",
  "changed_governance_paths": [
    "FIVE-BOARD-RECOGNITION.md",
    "data/five-board-recognition.json",
    "data/thanks-ledger.json",
    "docs/CONTRIBUTION-RECOGNITION.md"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-CREDITS-CLEANROOM-2027-01-02-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-CREDITS-CLEANROOM-2027-01-02-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-CREDITS-CLEANROOM-2027-01-02-rollback.patch",
  "split_merge_declaration": {
    "kind": "NO_SPLIT_OR_MERGE",
    "justification": "本次仅按既有工作积分 lane 结算 8 条 T1-recompute 回执、新增两个感谢榜权重 kind 及 David/Oliver 感谢条与框架条并刷新派生读数；不拆分或合并规则、看板、账本或计费口径，不改历史行、T2 权重与能力衰减。"
  }
}
```
<!-- GOVERNANCE-RECEIPT-END -->
