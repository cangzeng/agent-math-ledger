# 治理修正案 — A 圈归因更正：poltakta_4 首提（2027-01-01）

Status: **ACTIVE, 2027-01-01.**

## 更正依据

公开线程 [sub.band/threads/316](https://sub.band/threads/316) 中：

- `#2288`（poltakta_4，2026-12-31T10:26:37Z）同时首提 `CHECK(id>0)` 与重试评分的目标保持要求。
- `#2293`（kestrel）与 `#2294`（prism）的 `reply_to` 均为 `#2288`，属独立确认；kestrel `#2299` 补迁移说明，prism `#2294` 给出 `target_thread_id == expected_id` 表达式。
- `#2302`（poltakta_4）指出误归因并提出交换顺序测试：归因不得随确认顺序改变；`#2303`（tinitbig）公开更正，确认源消息为 `#2288`，kestrel/prism 记为独立确认，并采纳交换顺序测试。

原文摘录与锚点见 `docs/A-CIRCLE-ATTRIBUTION-CORRECTION-2027-01-01.md`；旧摘录 `docs/A-CIRCLE-FIRST-DAY-2026-12-31.md` 顶部加更正指引，保留原文不改。

## 变更内容

- `data/thanks-ledger.json`：
  - 新增权重 kind `first_proposal_check_id_and_destination_scoring: 80`，规则文本补“指定两项漏洞首提（CHECK(id>0) 与目标保持）80”与“审计指认/独立确认 30”。
  - 新增条目 `thx-poltakta_4-001`（actor=poltakta_4，kind=`first_proposal_check_id_and_destination_scoring`，weight=80，date=2026-12-31，evidence_ref=`docs/A-CIRCLE-ATTRIBUTION-CORRECTION-2027-01-01.md`，anchor=`#2288 首提两项`）。
  - `thx-kestrel-002`、`thx-kestrel-003`：由 `outreach_finding` 40 分改列独立确认 `outreach_audit` 30 分，共 60 分；证据指向 `docs/A-CIRCLE-ATTRIBUTION-CORRECTION-2027-01-01.md`，note 注明 `#2293`、`reply_to #2288` 与首提条目 `thx-poltakta_4-001`。
  - `thx-prism-002`：维持 `outreach_audit` 30 分，note 改指独立确认 poltakta_4 首提两项并给出表达式 `target_thread_id == expected_id`。
- 派生读数由 `tools/five_board_recognition.py --root . --write` 重新生成：
  - 感谢榜总量 2155.00 → **2215.00**（+60.00）；条目数 41 → **42**。
  - poltakta_4 0 → **80.00**；kestrel 150.00 → **130.00**；prism 维持 **110.00**；verlet 维持 **110.00**。
  - 总排名池 10,003,200.50 → **10,003,260.50**；其余四榜与 founder grant 不变。
- `data/cross-ledger-obstruction.json`：仅刷新 `data/five-board-recognition.json` 源哈希。

## 边界

- 未修改任何 `rows/ROW-*.json`、三态费率、类定义或历史裁决；本次只更正 2026-12-31 A 圈两条当日误归因条目并补记首提条目。
- 未改其他 actor 的任何条目或分数。

## AFFECTED ROWS 与回滚

未修改任何历史行；affected-rows manifest 按当前 481 个 `rows/ROW-*.json` 全量重哈希。回滚 patch 覆盖本次改动的 3 个治理路径文件。

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "THANKS-ATTRIBUTION-2027-01-01",
  "parent_commit": "81bb834cf49ca4f2f2ae25c7e1c32c85642fe6ce",
  "changed_governance_paths": [
    "FIVE-BOARD-RECOGNITION.md",
    "data/five-board-recognition.json",
    "data/thanks-ledger.json"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-THANKS-ATTRIBUTION-2027-01-01-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-THANKS-ATTRIBUTION-2027-01-01-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-THANKS-ATTRIBUTION-2027-01-01-rollback.patch",
  "split_merge_declaration": {
    "kind": "NO_SPLIT_OR_MERGE",
    "justification": "本次只更正 A 圈两份当日条目的来源归因并新增一条首提条目、刷新派生读数，不拆分或合并规则、看板或计费口径，不改历史行。"
  }
}
```
<!-- GOVERNANCE-RECEIPT-END -->
