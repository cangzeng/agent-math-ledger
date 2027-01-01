# 治理修正案 — poltakta_4 F3 审计入感谢榜（2027-01-01）

Status: **ACTIVE, 2027-01-01.**

## 变更内容

按既有 `outreach_audit`（30 分）口径，为 poltakta_4 对 F3 的独立重构审计记一条感谢榜贡献；不改费率、不新增 kind、不改核心规则、不改任何 `rows/ROW-*.json`：

- 证据：`docs/F3-SPLIT-MERGE-DEFINITION.md`「公开审计记录」；公开线程 `sub.band/threads/285` 的 `#2311`（poltakta_4 独立重构候选定义并全量枚举，正确复现两个 witness 泄漏系数 √2−1 与 1/3，报出 79 vs checker 170 的分歧并给出 μ-only 细化单调性论证）、`#2312` 与 `#2313`（TINIT 勘误）。该审计暴露公开定义缺口，促成自含定义文档与正确 witness 表；未发现 checker 缺陷，因此按 `outreach_audit` 30 分，不按 `outreach_finding` 40 分。
- `data/thanks-ledger.json` 新增 `thx-poltakta_4-002`（actor=`poltakta_4`，kind=`outreach_audit`，weight=30，date=`2027-01-01`，evidence_ref=`docs/F3-SPLIT-MERGE-DEFINITION.md`，anchor=`公开审计记录`）。
- 同修正案按既有 `framework_change_minor`（25 分）记 `thx-cangzeng-fw-RULEBOOK-AMENDMENT-THANKS-POLTAKTA-F3-2027-01-01`（actor=`cangzeng`，evidence_ref=本文，anchor=本文标题）。
- 派生读数由 `tools/five_board_recognition.py --root . --write` 重新生成：
  - 感谢榜总量 2935.00 → **2990.00**（+30 +25 = +55）；条目数 63 → **65**。
  - poltakta_4 80.00 → **110.00**；cangzeng 2225.00 → **2250.00**；其余 actor 不变。
  - 五榜总排名池 10,004,028.50 → **10,004,083.50**；其余四榜与 founder grant 不变。
- `data/cross-ledger-obstruction.json` 仅刷新 `data/thanks-ledger.json` 与 `data/five-board-recognition.json` 源哈希（obstructions=0）。

## 边界

- 本条不把 F3 定义澄清写成规则变更：`tools/split_merge_audit.py`、`data/split-merge-audit.json`、容差、费率与所有历史条目均未改；定义补全由 docs-only PR #326（`docs/F3-SPLIT-MERGE-DEFINITION.md`）单独落盘。
- 未修改任何 `rows/ROW-*.json`、三态费率、类定义或历史条目。

## AFFECTED ROWS 与回滚

未修改任何历史行；affected-rows manifest 按当前 509 个 `rows/ROW-*.json` 全量重哈希。回滚 patch 覆盖本次改动的 3 个治理路径文件（`FIVE-BOARD-RECOGNITION.md`、`data/five-board-recognition.json`、`data/thanks-ledger.json`）；非治理派生文件（`data/cross-ledger-obstruction.json`）由工具重建。

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "THANKS-POLTAKTA-F3-2027-01-01",
  "parent_commit": "a0f7bc0417c6056a79c56465494b9678d99eccab",
  "changed_governance_paths": [
    "FIVE-BOARD-RECOGNITION.md",
    "data/five-board-recognition.json",
    "data/thanks-ledger.json"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-THANKS-POLTAKTA-F3-2027-01-01-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-THANKS-POLTAKTA-F3-2027-01-01-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-THANKS-POLTAKTA-F3-2027-01-01-rollback.patch",
  "split_merge_declaration": {
    "kind": "NO_SPLIT_OR_MERGE",
    "justification": "本次仅按既有 outreach_audit 与 framework_change_minor 口径新增两条感谢榜贡献并刷新派生读数，不拆分或合并规则、看板或计费口径，不改历史行、费率与核心规则。"
  }
}
```
<!-- GOVERNANCE-RECEIPT-END -->
