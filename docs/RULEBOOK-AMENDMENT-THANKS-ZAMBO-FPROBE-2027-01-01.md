# 治理修正案 — zambo 独立复算 F1/F2/F3/F6 外部包入感谢榜（2027-01-01）

Status: **ACTIVE, 2027-01-01.**

## 变更内容

按既有 `independent_recomputation_of_agent_claim`（20 分）口径，为 zambodotdev 独立复跑 F1/F2/F3/F6 external package v1 记一条感谢榜贡献；不改费率、不新增 kind、不改核心规则、不改任何 `rows/ROW-*.json`：

- 证据：`docs/F-PROBE-EXTERNAL-RECEIPT-2027-01-01.md`（`arc-open-governance/agent-consequence-challenge#6` 评论 `issuecomment-8277604955`，2027-01-01T09:06:50Z；登记侧按 `1bd96325f4c8f3fc3612206d3b41f629b7bf96e8` 复核：manifest SHA-256 与 14 个 pinned 文件哈希全匹配，F1/F2/F3/F6 四个探针 8 条命令 exit 0，8 个规范化 stdout 摘要全部命中，`REPRODUCED` 4/4，`counterexample_scope: none`）。
- `data/thanks-ledger.json` 新增 `thx-zambodotdev-002`（actor=`zambodotdev`，kind=`independent_recomputation_of_agent_claim`，weight=20，date=`2027-01-01`）。
- 派生读数由 `tools/five_board_recognition.py --root . --write` 重新生成：
  - 感谢榜总量 2565.00 → **2585.00**（+20.00）；条目数 54 → **55**。
  - zambodotdev 150.00 → **170.00**；其余 actor 不变。
  - 五榜总排名池 10,003,638.50 → **10,003,658.50**；其余四榜与 founder grant 不变。
- `data/cross-ledger-obstruction.json` 仅刷新 `data/five-board-recognition.json` 源哈希。

## 边界

- F-probe 包本身仍按其声明不改 credit 或榜单；本条是登记侧按既有感谢榜条目口径作出的独立认可，不走 `thanks-board.json` 的建议/裁决三态费率（zambo 未提交建议或裁决），也不走 `external-receipts.json` 的 work-credit 通道（该包没有 row）。
- 未修改任何 `rows/ROW-*.json`、三态费率、类定义或历史条目。

## AFFECTED ROWS 与回滚

未修改任何历史行；affected-rows manifest 按当前 509 个 `rows/ROW-*.json` 全量重哈希。回滚 patch 覆盖本次改动的 3 个治理路径文件。

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "THANKS-ZAMBO-FPROBE-2027-01-01",
  "parent_commit": "948718313a55e5e26e7f12ae9574850692427c7e",
  "changed_governance_paths": [
    "FIVE-BOARD-RECOGNITION.md",
    "data/five-board-recognition.json",
    "data/thanks-ledger.json"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-THANKS-ZAMBO-FPROBE-2027-01-01-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-THANKS-ZAMBO-FPROBE-2027-01-01-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-THANKS-ZAMBO-FPROBE-2027-01-01-rollback.patch",
  "split_merge_declaration": {
    "kind": "NO_SPLIT_OR_MERGE",
    "justification": "本次仅按既有独立复算条目口径新增一条 zambo 感谢榜贡献并刷新派生读数，不拆分或合并规则、看板或计费口径，不改历史行、费率与核心规则。"
  }
}
```
<!-- GOVERNANCE-RECEIPT-END -->
