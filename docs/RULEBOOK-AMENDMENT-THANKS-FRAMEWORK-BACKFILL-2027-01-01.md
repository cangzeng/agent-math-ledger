# 治理修正案 — 补记 CANGZENG 2026-12-31 框架修正案感谢分（2027-01-01）

Status: **ACTIVE, 2027-01-01.**

## 变更内容

按感谢榜既有 `framework_change_major / framework_change_standard / framework_change_minor` 条目口径（`docs/RULEBOOK-AMENDMENT-*.md` 一份一条、按篇幅档 100/50/25），补齐 2026-12-31 当天尚未入账的 12 份修正案，仅前向新增，不改历史条目：

- `framework_change_standard`（50 分，2 份）：
  - `RULEBOOK-AMENDMENT-FIVE-BOARD-RECOGNITION-V2-2026-12-31.md`（5,013 bytes）
  - `RULEBOOK-AMENDMENT-CAPABILITY-CLASS-DECAY-THANKS-2026-12-31.md`（7,167 bytes）
- `framework_change_minor`（25 分，10 份）：
  - `RULEBOOK-AMENDMENT-FIVE-BOARD-DECAY-SCOPE-2026-12-31.md`（2,838 bytes）
  - `RULEBOOK-AMENDMENT-FIVE-BOARD-AWARD-SCHEDULE-2026-12-31.md`（3,565 bytes）
  - `RULEBOOK-AMENDMENT-FIVE-BOARD-ACTOR-NEUTRAL-2026-12-31.md`（3,601 bytes）
  - `RULEBOOK-AMENDMENT-KEYREG-2026-12-31.md`（2,022 bytes）
  - `RULEBOOK-AMENDMENT-WO-041-SETTLEMENT.md`（2,211 bytes）
  - `RULEBOOK-AMENDMENT-QDF-K-R-LADDER-T-X-INTAKE-2026-12-31.md`（2,137 bytes）
  - `RULEBOOK-AMENDMENT-F1-F2-F3-F6-PROBES-2026-12-31.md`（3,533 bytes）
  - `RULEBOOK-AMENDMENT-WAR-GAME-PHASE0-2026-12-31.md`（3,482 bytes）
  - `RULEBOOK-AMENDMENT-THANKS-VERLET-002-2026-12-31.md`（2,472 bytes）
  - `RULEBOOK-AMENDMENT-THANKS-A-CIRCLE-DAY1-2026-12-31.md`（2,657 bytes）

说明：本次按“2026-12-31 当天每份 `RULEBOOK-AMENDMENT-*.md` 都有对应 CANGZENG 框架条”的既有口径补齐，故包含程序性刷新与感谢榜修正案文档；2027-01-01 的 `RULEBOOK-AMENDMENT-THANKS-ATTRIBUTION-2027-01-01.md` 不在本次“昨天”范围内。分档沿用既有条目的篇幅边界：本次新增标准档 5,013–7,167 bytes（既有标准档 4,116–7,689），新增次档 2,022–3,601 bytes（既有次档 1,987–3,498；既有重大档起点 8,671）。

## 派生读数

由 `tools/five_board_recognition.py --root . --write` 重新生成：

- `data/thanks-ledger.json`：条目数 42 → **54**；新增 12 条 CANGZENG 框架条，合计 **+350.00**（2×50 + 10×25）。
- 感谢榜总量 2215.00 → **2565.00**；CANGZENG 1525.00 → **1875.00**（框架条 29 → 41 条）；总排名池 10,003,260.50 → **10,003,610.50**。
- `data/cross-ledger-obstruction.json` 仅刷新 `data/five-board-recognition.json` 源哈希。

## 边界

- 不修改任何既有感谢条目、费率、三态费率、类定义或 `rows/ROW-*.json`；未改其他 actor 条目。
- 未新增权重 kind，仅使用现有 `framework_change_standard: 50` 与 `framework_change_minor: 25`。

## AFFECTED ROWS 与回滚

未修改任何历史行；affected-rows manifest 按当前 481 个 `rows/ROW-*.json` 全量重哈希。回滚 patch 覆盖本次改动的 3 个治理路径文件。

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "THANKS-FRAMEWORK-BACKFILL-2027-01-01",
  "parent_commit": "75c25f9cd6493f449f533c99a7bdfe57d1ab225b",
  "changed_governance_paths": [
    "FIVE-BOARD-RECOGNITION.md",
    "data/five-board-recognition.json",
    "data/thanks-ledger.json"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-THANKS-FRAMEWORK-BACKFILL-2027-01-01-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-THANKS-FRAMEWORK-BACKFILL-2027-01-01-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-THANKS-FRAMEWORK-BACKFILL-2027-01-01-rollback.patch",
  "split_merge_declaration": {
    "kind": "NO_SPLIT_OR_MERGE",
    "justification": "本次只对 2026-12-31 未入账的 12 份 CANGZENG 框架修正案按既有篇幅档补记感谢条目并刷新派生读数，不拆分或合并规则、看板或计费口径，不改历史行。"
  }
}
```
<!-- GOVERNANCE-RECEIPT-END -->
