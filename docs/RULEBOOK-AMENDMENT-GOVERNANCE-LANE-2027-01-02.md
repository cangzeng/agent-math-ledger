# 治理变更案 — 治理回执车道标记与例外扫描（2027-01-02）

Status: **ACTIVE, 2027-01-02.**

## 1. 背景与范围

治理 diff 已有三件套门槛，但回执本身不区分“只动参数”与“动结构”，也不强制把已知的未完成例外列出来。本变更案在 `tools/governance_diff_check.py` 与 `docs/GOVERNANCE-DIFF-POLICY.md` 第 10 节补齐两项形状约束：

- 回执必须带 `change_lane`（`PARAMETER_ONLY` / `STRUCTURAL` / `HYBRID`）与对应的 `lane_evidence`。参数道必须有非空 `parameter_changes`；结构道必须有非空 `structural_trigger` 与 `structural_operator`，且 `warning_only` 不能单独充当结构触发；混合道两者都要有。
- 回执可带 `known_exceptions` 列表，每项须有非空 `path/locator/reason`，禁止 `*` 等通配路径；检查器扫描回执正文中的未完成标记词表，未由匹配的已知例外覆盖即拒收。

本轮同时由单命令派生重建刷新 `data/five-board-recognition.json` 的 `sources` 哈希（`data/progress-board.json` 哈希变化所致）；这不改任何榜单权重、费率、排名或分数。

## 2. 边界声明

- 不拆分或合并任何规则、看板、账本、计费口径、task 或行；不改变任何历史行的字节。
- 不改变 T2 权重、work lane 权重、感谢榜/勤务榜/名册榜/证明榜/杂务榜的费率与能力衰减规则。
- 不改变任何 settlement 计分、closure 或状态转换；治理检查器只做声明形状校验，不判断结构主张的实质正确性。

## 3. AFFECTED ROWS 与回滚

affected-rows manifest 按当前全部 519 个 `rows/ROW-*.json` 全量重哈希。回滚 patch 覆盖本次治理路径 `docs/GOVERNANCE-DIFF-POLICY.md`、`tools/governance_diff_check.py` 与 `data/five-board-recognition.json` 的差异。

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "GOVERNANCE-LANE-EXCEPTION-2027-01-02",
  "parent_commit": "a6f1627d2e15a99c6e328667c9aca48c96dd4f84",
  "changed_governance_paths": [
    "data/five-board-recognition.json",
    "docs/GOVERNANCE-DIFF-POLICY.md",
    "tools/governance_diff_check.py"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-GOVERNANCE-LANE-2027-01-02-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-GOVERNANCE-LANE-2027-01-02-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-GOVERNANCE-LANE-2027-01-02-rollback.patch",
  "change_lane": "STRUCTURAL",
  "lane_evidence": {
    "structural_trigger": "governance receipts gain change_lane classification, lane_evidence requirements, and unfinished-marker exception scanning; no numeric score parameter changes",
    "structural_operator": "tools/governance_diff_check.py validate_lane plus docs/GOVERNANCE-DIFF-POLICY.md section 10; data/five-board-recognition.json refresh is derived hash only"
  },
  "known_exceptions": [],
  "split_merge_declaration": {
    "kind": "NO_SPLIT_OR_MERGE",
    "justification": "本轮治理变更仅给治理 diff 回执加 change_lane/lane_evidence 标记与不合规未完成标记例外扫描，并由单命令派生重建刷新 data/five-board-recognition.json 的 sources 哈希；不拆分或合并任何规则、看板、账本、计费口径、task 或行，未改行字节、权重、费率、能力衰减或榜单分数。"
  }
}
```
<!-- GOVERNANCE-RECEIPT-END -->
