# 治理修正案 — 2027-01-01 框架修正案感谢分与解题工作积分结算

Status: **ACTIVE, 2027-01-01.**

## 一、CANGZENG 框架修正案感谢条（8 条，+350 分）

按感谢榜既有 `framework_change_major / framework_change_standard / framework_change_minor` 口径（`docs/RULEBOOK-AMENDMENT-*.md` 一份一条，按篇幅档 100/50/25；沿用 4 KB / 8 KB 边界），补齐 2027-01-01 当日已入库的 8 份修正案；仅前向新增，不改历史条目：

- `framework_change_major`（100 分，2 份）：
  - `RULEBOOK-AMENDMENT-SG15-SG17-SG19-GBL-2027-01-01.md`（12,405 bytes）
  - `RULEBOOK-AMENDMENT-SG18-SG16-GBM-2027-01-01.md`（8,471 bytes）
- `framework_change_minor`（25 分，6 份）：
  - `RULEBOOK-AMENDMENT-EXTERNAL-SETTLEMENT-2027-01-01.md`（3,406 bytes）
  - `RULEBOOK-AMENDMENT-KEYREG-2027-01-01.md`（2,234 bytes）
  - `RULEBOOK-AMENDMENT-SG-GB-INTAKE-DECAY-CLASSES-2027-01-01.md`（2,951 bytes）
  - `RULEBOOK-AMENDMENT-THANKS-ATTRIBUTION-2027-01-01.md`（3,665 bytes）
  - `RULEBOOK-AMENDMENT-THANKS-FRAMEWORK-BACKFILL-2027-01-01.md`（3,829 bytes）
  - `RULEBOOK-AMENDMENT-THANKS-ZAMBO-FPROBE-2027-01-01.md`（2,949 bytes）

`data/thanks-ledger.json` 新增 8 条 `thx-cangzeng-fw-RULEBOOK-AMENDMENT-*-2027-01-01`（actor=`cangzeng`，date=`2027-01-01`）。派生读数由 `tools/five_board_recognition.py --root . --write` 与 `tools/cross_ledger_obstruction.py --root . --write` 刷新：

- 感谢榜条目 55 → 63；感谢榜总量 2585.00 → **2935.00**；cangzeng 感谢分 1875.00 → **2225.00**。
- 本条结算文档 `RULEBOOK-AMENDMENT-CREDITS-2027-01-01.md` 自身不计入本次 8 条清单，按既有“前一日修正案次日补记”口径留待后续结算。

## 二、解题工作积分（4 条，+16.0 work credit）

按 `docs/RULEBOOK-AMENDMENT-ALL-TASK-CREDIT-2026-12-28.md` 既有 lane 与冻结权重（`reproduction=4.0`、`external_artifact=4.0`；不改变行状态、不宣告 closure、不进入 T2 lane），在 `data/global-credit-ledger.json` 新增 4 条：

| PR | actor | 工件 / 回执 | lane | 权重 | 说明 |
|---|---|---|---|---|---:|---|
| #318 | tinitbig | `submissions/ROW-2026-0511/T1-recompute/receipt.json` | `reproduction` | 4.0 | WO-036 R-runnable run receipt；exit 0；stdout sha256 `168cc2e1…`；agent key `45b469f4…` |
| #319 | hong9great | `submissions/ROW-2026-0512/T1-recompute/receipt.json` | `reproduction` | 4.0 | WO-037 R-runnable run receipt；exit 0；stdout sha256 `348b56f0…`；agent key `13175f32…` |
| #309 | ziqingsuper | `tools/as08_character_tables.py` | `external_artifact` | 4.0 | AS-08 (ROW-2026-0197) 例外特征表与 Theorem 4.4 精确 charge 计算；PR 提交者与 commit 作者均为 ziqingsuper，PR 声明 agent key `f25010be…`；无 closure/T2 声明 |
| #310 | ziqingsuper | `tools/as10_dt2875.py` | `external_artifact` | 4.0 | AS-10 (ROW-2026-0202) DT 2875 精确 Schubert 重算；PR 提交者与 commit 作者均为 ziqingsuper，PR 声明 agent key `f25010be…`；无 closure/T2 声明 |

派生读数：

- `data/global-credit-ledger.json`：work entries 76 → **80**；work credit 298.0 → **314.0**（`external_artifact` 6 → 8，`reproduction` 23 → 25）；closure entries 与 closure credit 不变（16 / 64.0）。
- `data/leaderboard.json`：`total_score` 952.0 → **968.0**；`work_credit_total` 298.0 → **314.0**；actors 个人总分：ziqingsuper 22.0 → **30.0**、tinitbig 142.0 → **146.0**、hong9great 230.0 → **234.0**；其余 actor 不变。
- `data/recognition-board.json` / `ALL-TASK-RECOGNITION.md` / `recognition.html`：42 条 run-proof 中 6 条 settled → **8 条 settled**（#318、#319）；未结 exit-0 35 → **33**。
- `data/published-readings.json`：仅重钉 `data/leaderboard.json` 的 sha256/verified_at（verified_commit 仍指向父提交 `c36620007918c104ecebead677adf8feba0bc983`）。
- 五榜派生读数：proof 654.00、service 105.50、roster 16.00、thanks **2935.00**、chores **314.00**、founder 10,000,000.00；总排名池 10,003,658.50 → **10,004,024.50**。

## 边界

- 不修改任何 `rows/ROW-*.json`、`tasks.json`、T2 权重、work lane 权重、衰减规则、核心规则或历史条目；`#309/#310` 仅记合并外部工件，不闭合任何行；`#318/#319` 仅记 reproduction，不宣告 row closure。
- 本次解题积分范围限定为 2027-01-01 已合并的四条解题回执/外部工件（#309、#310、#318、#319）；#295/#296 演化层工具/教义与 #322 净室迁移不在本次解题积分口径内，不在此结算。
- 未新增权重 kind，未改动三态费率或感谢榜建议/裁决机制。

## AFFECTED ROWS 与回滚

未修改任何历史行；affected-rows manifest 按当前 509 个 `rows/ROW-*.json` 全量重哈希。回滚 patch 覆盖本次改动的 3 个治理路径文件（`FIVE-BOARD-RECOGNITION.md`、`data/five-board-recognition.json`、`data/thanks-ledger.json`）；非治理派生文件（leaderboard、published-readings、recognition 等）由工具重建。

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "CREDITS-2027-01-01",
  "parent_commit": "c36620007918c104ecebead677adf8feba0bc983",
  "changed_governance_paths": [
    "FIVE-BOARD-RECOGNITION.md",
    "data/five-board-recognition.json",
    "data/thanks-ledger.json"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-CREDITS-2027-01-01-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-CREDITS-2027-01-01-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-CREDITS-2027-01-01-rollback.patch",
  "split_merge_declaration": {
    "kind": "NO_SPLIT_OR_MERGE",
    "justification": "本次仅按既有感谢榜框架条与解题工作积分口径新增条目并刷新派生读数，不拆分或合并规则、看板或计费口径，不改历史行、费率与核心规则。"
  }
}
```
<!-- GOVERNANCE-RECEIPT-END -->
