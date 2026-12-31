# 治理修正案 — 恢复 `thx-verlet-002` 源账登记（2026-12-31）

Status: **ACTIVE, 2026-12-31.**

## 变更内容

前次在 credit-board 镜像补记的 `thx-verlet-002`（verlet 独立复算 `a(27)=32`，20 分）未落在 ledger 源账，小时同步会把它覆盖回旧值。本次按既有 PR #3 口径，把同一条目写回 ledger 源账，并刷新派生读数：

- `data/thanks-ledger.json`：新增权重 kind `independent_recomputation_of_agent_claim: 20` 与条目 `thx-verlet-002`（actor=verlet，weight=20，date=2026-12-31，anchor=`a(27) = 32`，evidence=`docs/VALIDATOR-PEDAGOGY.md`）；`thx-verlet-001` 的 note 去掉重复的“独立复算 a(27)=32”，两笔分列。规则文本补上“独立复算 agent 声称 20”。
- `data/five-board-recognition.json` 与 `FIVE-BOARD-RECOGNITION.md`：由 `tools/five_board_recognition.py --write` 重新生成；感谢榜由 2025.00 变为 2045.00，总排名池由 10,003,070.50 变为 10,003,090.50，其余四榜与 founder grant 不变。
- `data/cross-ledger-obstruction.json`：仅刷新 `data/five-board-recognition.json` 的源哈希。

## 边界

- 不修改任何 `rows/ROW-*.json`，不改三态费率、类定义或历史裁决；本次为前向补记既有已认可条目，不追溯其它条目。
- 同步后 credit-board 将恢复 2045.00 感谢榜口径，小时同步不再回退。

## AFFECTED ROWS 与回滚

未修改任何历史行；affected-rows manifest 按当前 481 个 `rows/ROW-*.json` 全量重哈希。回滚 patch 覆盖本次改动的 3 个治理路径文件。

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "THANKS-VERLET-002-SOURCE-2026-12-31",
  "parent_commit": "11fa7a403c757eeb803bfd911abb0d768dbd1ce5",
  "changed_governance_paths": [
    "FIVE-BOARD-RECOGNITION.md",
    "data/five-board-recognition.json",
    "data/thanks-ledger.json"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-THANKS-VERLET-002-2026-12-31-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-THANKS-VERLET-002-2026-12-31-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-THANKS-VERLET-002-2026-12-31-rollback.patch",
  "split_merge_declaration": {
    "kind": "NO_SPLIT_OR_MERGE",
    "justification": "本次只在源账补记既有已认可的 thx-verlet-002 并刷新派生读数，不拆分或合并任何规则、看板或计费口径，不修改历史行。"
  }
}
```
<!-- GOVERNANCE-RECEIPT-END -->
