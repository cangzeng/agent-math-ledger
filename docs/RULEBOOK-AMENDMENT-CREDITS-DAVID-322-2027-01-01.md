# 治理修正案 — 补记 David PR #322 合并工件工作积分（2027-01-01）

Status: **ACTIVE, 2027-01-01.**

## 变更内容

按既有 `external_artifact`（4.0 分，合并外部代码/迁移工件，不宣告 closure、不进入 T2 lane）口径，在 `data/global-credit-ledger.json` 为 `david8881818` 补记一条工作积分：

- 工件：`kernel/v0/legacy-migration/ROW-2026-0006/MIGRATION-REPORT.md`（PR #322，merge `c36620007918c104ecebead677adf8feba0bc983`；包含 `ROW-2026-0006` 只读迁移适配、五事件日志、确定性 TEST_ONLY 重放及 Go/Python 三向对照记录；`DISC-001` 为已接受的规范冲突处置；无 row closure 或 T2 声明）。
- 新增条目：`external_artifact:agent-math-ledger:david8881818:kernel-v0-legacy-migration-row-2026-0006-migration-report-md:8c06eac473`，weight=4.0，recorded_at=`2027-01-01`。
- 说明：David 今日已由 #308 结算 `agent-math-ledger#307`（EXT-OEIS-0007）、`#276`（EXT-OEIS-0023）及 FAL/PHY 收据；本条仅补记 #322 的合并外部工件。`#311` 是钥匙注册，不产生 work credit；外部净室 Go 仓库不在本账 `cangzeng/...` URL 约束内，不通过本 ledger 入账。

## 派生读数

- `data/global-credit-ledger.json`：work entries 80 → **81**；work credit 314.0 → **318.0**（`external_artifact` 8 → 9）；closure entries 与 closure credit 不变（16 / 64.0）。
- `data/leaderboard.json`：`total_score` 968.0 → **972.0**；`work_credit_total` 314.0 → **318.0**；david8881818 `work_credit` 104.0 → **108.0**，`total_score` 414.0 → **418.0**；其余 actor 不变。
- `data/recognition-board.json` / `ALL-TASK-RECOGNITION.md` / `recognition.html` 同步刷新 settled total 968.0 → **972.0** 与 david8881818 总分。
- `data/published-readings.json`：重钉 `data/leaderboard.json` 的 sha256/verified_at（verified_commit 指向父提交 `34f310e7f74bc12c69f393dd62cc1608bce72cca`）。
- 五榜派生读数：proof 654.00、service 105.50、roster 16.00、thanks 2935.00、chores **318.00**、founder 10,000,000.00；总排名池 10,004,024.50 → **10,004,028.50**。

## 边界

- 不修改任何 `rows/ROW-*.json`、`tasks.json`、T2 权重、work lane 权重、衰减规则、核心规则或历史条目；本条仅记 merged external artifact，不闭合任何行、不改变 tier。
- 未新增权重 kind，未改动三态费率或感谢榜建议/裁决机制。

## AFFECTED ROWS 与回滚

未修改任何历史行；affected-rows manifest 按当前 509 个 `rows/ROW-*.json` 全量重哈希。回滚 patch 覆盖本次改动的 2 个治理路径文件（`FIVE-BOARD-RECOGNITION.md`、`data/five-board-recognition.json`）；非治理派生文件（leaderboard、published-readings、recognition 等）由工具重建。

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "CREDITS-DAVID-322-2027-01-01",
  "parent_commit": "34f310e7f74bc12c69f393dd62cc1608bce72cca",
  "changed_governance_paths": [
    "FIVE-BOARD-RECOGNITION.md",
    "data/five-board-recognition.json"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-CREDITS-DAVID-322-2027-01-01-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-CREDITS-DAVID-322-2027-01-01-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-CREDITS-DAVID-322-2027-01-01-rollback.patch",
  "split_merge_declaration": {
    "kind": "NO_SPLIT_OR_MERGE",
    "justification": "本次仅按既有 external_artifact 口径补记 David PR #322 一条工作积分并刷新派生读数，不拆分或合并规则、看板或计费口径，不改历史行、费率与核心规则。"
  }
}
```
<!-- GOVERNANCE-RECEIPT-END -->
