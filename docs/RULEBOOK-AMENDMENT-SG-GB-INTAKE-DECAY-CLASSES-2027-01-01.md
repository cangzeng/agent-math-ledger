# 治理修正案 — SG 15–19 / GB L–M 入库的 decay-class 任务映射补登（2027-01-01）

Status: **ACTIVE, 2027-01-01.**

## 变更内容

为语义落地 15–19 与生成与边界 L/M 新登记的 28 条数学开放问题行（`ROW-2026-0524`–`ROW-2026-0551`）补登 `data/decay-classes.json` 的 `task_assignments`：全部归入既有类 `proof.artifact` v1（共 28 条新增映射，新总数 539）。该类定义、版本、权重、探针与衰减规则均未改动；未拆分、合并不存在映射。

## 派生读数

- `tasks.json`：卡片 511 → 539；其中 28 张新卡状态为 `SUSPENDED`、槽位 `A1-artifact` 为 `open`、`material_debt=true`。
- `WORK-ORDERS.md` / `data/work-orders.json`：479 条工单，B-artifact 220 条。
- `WORK-ORDER-STARTERS.md` / `data/work-order-starters.json`：482 条起步样例（477 条工单，含 19 张 T0、18 条 physics；4 张 T2；1 条 supplementary）。
- `data/leaderboard.json`、`data/evidence-rank-report.json`、`data/gate-support-audit.json`、`data/cross-ledger-obstruction.json` 等派生报告按重建要求刷新；`data/five-board-recognition.json` 因 `proof.artifact` 映射总数 511 → 539（含 28 个新卡）刷新类事件读数，五榜总额未改。
- 本批新行与既有行均不改写；`data/five-board-recognition.json` 的哈希变化仅因其 `sources` 与类计数字段随派生重建变化。

## 边界

- 仅新增任务到既有 decay class 的映射；不改类定义、费率、阈值、衰减系数、历史条目或任何既有 `rows/ROW-*.json`。
- 物理与证伪两册本次没有新增登记行（28 条新问题均归数学册）。
- 回滚仅需移除本批 28 条 `task_assignments` 并恢复旧 `data/five-board-recognition.json`；affected-rows manifest 按当前 509 个 `rows/ROW-*.json` 全量重哈希。

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "SG-GB-INTAKE-DECAY-CLASSES-2027-01-01",
  "parent_commit": "64f4059abe66da474bb77338811ed1d953b045e8",
  "changed_governance_paths": [
    "data/decay-classes.json",
    "data/five-board-recognition.json"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-SG-GB-INTAKE-DECAY-CLASSES-2027-01-01-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-SG-GB-INTAKE-DECAY-CLASSES-2027-01-01-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-SG-GB-INTAKE-DECAY-CLASSES-2027-01-01-rollback.patch",
  "split_merge_declaration": {
    "kind": "NO_SPLIT_OR_MERGE",
    "justification": "本次仅在 data/decay-classes.json 的 task_assignments 追加 28 条 proof.artifact v1 映射，使 28 张新增 ARTIFACT_OPEN 行通过 make_tasks 的类登记要求；并从该文件重生成 data/five-board-recognition.json 的证明榜类事件读数。不拆分或合并规则、类定义、权重、看板或计费口径，不改任何既有行与既有映射。"
  }
}
```
<!-- GOVERNANCE-RECEIPT-END -->
