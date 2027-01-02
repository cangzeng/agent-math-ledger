# 治理变更案 — 顶层规则可机检约束图与回执读数（2027-01-02）

Status: **ACTIVE, 2027-01-02.**

## 1. 背景与范围

Art. 15 与 Art. 19 原先主要依赖治理三件套与人工审阅，回执里没有机器可读的合规向量、势函数下降量与合并/拆分预算读数。本变更案落地三件机检件：

- `data/constraint-graph.json`（schema `aml-constraint-graph/v1`）：四维宪法优先级 `ART15_NO_ATTENTION_ORGAN` > `ART19_1_ENCODING_NOT_AUDIT` > `ART19_2_SINGLE_LOGIC_NOT_COMPLETE` > `ART19_3_BOUNDARY_NOT_ENGINEERING_LIMIT`；四维经 `binding_edges` 绑定到法定节点 `POTENTIAL_DESCENT`（`min_delta = 1`），再绑定到执行节点 `MERGE_SPLIT_BUDGET`（`accepted_merges + accepted_splits <= floor(f0 / delta_energy)`）；`binding_edges` 必须无环，`audit_edges` 单独存放。
- `tools/constraint_graph_audit.py`：图合法性校验、`validate_receipt_constraints(root, doc)` 回执字段校验、`--write/--check/--selftest` 三个入口。`--selftest` 覆盖 11 例，含成环、首位优先级错位、坐标下降、首位初始位为 0、零势降、算术不一致、预算超限、缺字段等毒例。
- `tools/governance_diff_check.py`：`GOVERNANCE_PATHS` 纳入 `data/constraint-graph.json`、`data/constraint-graph-audit.json`、`tools/constraint_graph_audit.py`；`validate_bundle` 末尾调用 `cga.validate_receipt_constraints(root, doc)`；`--selftest` 由 22 例扩到 26 例，毒例覆盖缺 `compliance_vector`、坐标下降、预算超限、零势降。

同时由单命令派生重建 `tools/rebuild_derived.py` 新增 `constraint_graph` 节点（17 节点），诊断 workflow 新增只读校验步骤，刷新 `data/constraint-graph-audit.json` 与 `data/five-board-recognition.json` 的 sources 哈希（`data/progress-board.json` 哈希变化所致）；不改任何榜单权重、费率、排名或分数。

## 2. 回执新字段口径

- `compliance_vector`：恰含四维，每维 `{"before": 0|1, "after": 0|1}`；逐坐标 `after >= before`；首位 `ART15_NO_ATTENTION_ORGAN` 在 before 与 after 均为 1。本变更案回执四维均为 `{"before": 1, "after": 1}`。
- `potential_drop`：`phi_before`、`phi_after`、`delta` 为非负整数，`delta = phi_before - phi_after` 且 `delta >= min_delta`。本变更案以 2 个机器检查缺口退役计，取 `phi_before = 2`、`phi_after = 0`、`delta = 2`。
- `merge_split_budget`：`f0`、`delta_energy`、`accepted_merges`、`accepted_splits` 为非负整数，`delta_energy >= 1`，总操作数不超过 `floor(f0 / delta_energy)`。本变更案 `f0 = 2`、`delta_energy = 1`、`accepted_merges = 0`、`accepted_splits = 0`，上限 2，未用 0。
- 历史回执不回填、不重扫；`data/constraint-graph-audit.json` 以 `legacy_receipts_unbackfilled` 记数，新增本变更案后 `receipts_with_constraint_fields = 1`、`legacy_receipts_unbackfilled = 44`。

## 3. 边界声明

- 不拆分或合并任何规则、看板、账本、计费口径、task 或行；不改变任何历史行的字节、分数、状态或署名。
- 不改变 T2 权重、work lane 权重、五榜的费率与能力衰减规则。
- 治理门仍只做回执形状与机检字段校验，不判断结构主张的实质正确性。

## 4. AFFECTED ROWS 与回滚

affected-rows manifest 按当前全部 519 个 `rows/ROW-*.json` 全量重哈希。回滚 patch 覆盖本次治理路径 `data/five-board-recognition.json`、`data/constraint-graph-audit.json`、`data/constraint-graph.json`、`docs/GOVERNANCE-DIFF-POLICY.md`、`tools/constraint_graph_audit.py`、`tools/governance_diff_check.py` 的差异。

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "CONSTRAINT-GRAPH-2027-01-02",
  "parent_commit": "dadd33398068e75054f8f843000188d042d9bdfb",
  "changed_governance_paths": [
    "data/constraint-graph-audit.json",
    "data/constraint-graph.json",
    "data/five-board-recognition.json",
    "docs/GOVERNANCE-DIFF-POLICY.md",
    "tools/constraint_graph_audit.py",
    "tools/governance_diff_check.py"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-CONSTRAINT-GRAPH-2027-01-02-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-CONSTRAINT-GRAPH-2027-01-02-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-CONSTRAINT-GRAPH-2027-01-02-rollback.patch",
  "change_lane": "STRUCTURAL",
  "lane_evidence": {
    "structural_trigger": "governance receipts gain machine-readable compliance_vector, potential_drop, and merge_split_budget readings checked against a four-dimension constitutional constraint graph",
    "structural_operator": "tools/constraint_graph_audit.py validate_receipt_constraints plus tools/governance_diff_check.py validate_bundle hook plus docs/GOVERNANCE-DIFF-POLICY.md section 11; data/five-board-recognition.json refresh is derived hash only"
  },
  "known_exceptions": [],
  "compliance_vector": {
    "ART15_NO_ATTENTION_ORGAN": {"before": 1, "after": 1},
    "ART19_1_ENCODING_NOT_AUDIT": {"before": 1, "after": 1},
    "ART19_2_SINGLE_LOGIC_NOT_COMPLETE": {"before": 1, "after": 1},
    "ART19_3_BOUNDARY_NOT_ENGINEERING_LIMIT": {"before": 1, "after": 1}
  },
  "potential_drop": {
    "phi_before": 2,
    "phi_after": 0,
    "delta": 2
  },
  "merge_split_budget": {
    "f0": 2,
    "delta_energy": 1,
    "accepted_merges": 0,
    "accepted_splits": 0
  },
  "split_merge_declaration": {
    "kind": "NO_SPLIT_OR_MERGE",
    "justification": "本轮在治理门与政策文档落地约束图及回执机检字段，由单命令派生重建刷新 data/five-board-recognition.json 的 sources 哈希；不拆分或合并任何规则、看板、账本、计费口径、task 或行，未改行字节、权重、费率、能力衰减或榜单分数。"
  }
}
```
<!-- GOVERNANCE-RECEIPT-END -->
