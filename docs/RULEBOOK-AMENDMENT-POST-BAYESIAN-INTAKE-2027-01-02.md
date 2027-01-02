# 治理修正案 — Post-Bayesian 语料开放问题入库的派生登记（2027-01-02）

Status: **ACTIVE, 2027-01-02.**

## 1. 背景与范围

2027-01-02 从 `post-bayesian-corpus@9b25e15c1341830069adcb6cfe500bd1b3dc7a34` 登记 10 条数学册半成品开放问题行 `ROW-2026-0552`..`ROW-2026-0561`（全部 `SUSPENDED` / `A1-artifact` / `material_debt`），并在 `data/decay-classes.json` 的 `task_assignments` 中把对应 `ROW-2026-05xx/A1-artifact` 槽位映射到既有 `proof.artifact` 类版本 1。`data/five-board-recognition.json` 仅因 `data/leaderboard.json` 与 `data/decay-classes.json` 的哈希更新而刷新 `sources` 摘要，不改变任何榜单权重、费率、排名或分数。

## 2. 边界声明

- 不拆分或合并任何规则、看板、账本、计费口径、task 或行；不改变任何历史行。
- 不改变 T2 权重、work lane 权重、感谢榜/勤务榜/名册榜/证明榜/杂务榜的费率与能力衰减规则。
- 不新增或修改任何计分、奖励、closure 或状态转换；新增行仍为 `SUSPENDED` 且带 `material_debt`。

## 3. AFFECTED ROWS 与回滚

affected-rows manifest 按当前全部 519 个 `rows/ROW-*.json` 全量重哈希。回滚 patch 覆盖本次治理路径 `data/decay-classes.json` 与 `data/five-board-recognition.json` 的差异。

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "POST-BAYESIAN-INTAKE-2027-01-02",
  "parent_commit": "3e8eb76f86233c6c58496b693e20e9e9856a570c",
  "changed_governance_paths": [
    "data/decay-classes.json",
    "data/five-board-recognition.json"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-POST-BAYESIAN-INTAKE-2027-01-02-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-POST-BAYESIAN-INTAKE-2027-01-02-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-POST-BAYESIAN-INTAKE-2027-01-02-rollback.patch",
  "split_merge_declaration": {
    "kind": "NO_SPLIT_OR_MERGE",
    "justification": "本次仅为 10 条 Post-Bayesian 语料开放问题行（ROW-2026-0552..ROW-2026-0561）补充既有 proof.artifact 类的 decay 任务映射，并由 data/leaderboard.json 与 data/decay-classes.json 哈希变化自动刷新五榜派生文件的 sources 哈希；未拆并规则、看板、账本或计费口径，未改历史行、权重、费率、能力衰减或任何榜单分数。"
  }
}
```
<!-- GOVERNANCE-RECEIPT-END -->
