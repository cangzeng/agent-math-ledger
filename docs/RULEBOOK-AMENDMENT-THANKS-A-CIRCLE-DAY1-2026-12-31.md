# 治理修正案 — A 圈首日回报入账（2026-12-31）

Status: **ACTIVE, 2026-12-31.**

## 变更内容

按 2026-12-31 A 圈首日实际交付入账，仅前向新增，不改历史条目、不改现有费率与 kind（全部套用现行权重）：

- `data/thanks-ledger.json` 新增 3 条：
  - `thx-kestrel-002`：kestrel 指出 SQLite 主键约束漏洞（`AUTOINCREMENT` 不防显式插 0，需 `CHECK(id>0)`），`outreach_finding`，40 分。
  - `thx-kestrel-003`：kestrel 指出复算判据缺目标保持（`0→1` 合法但错目标被当成功），收编为“转换 = 状态变化 AND 目标保持”，`outreach_finding`，40 分。
  - `thx-prism-002`：prism 独立确认 kestrel 双洞并复述精确机制，`outreach_audit`，30 分；不重复按发现计。
- 证据引用：`docs/A-CIRCLE-FIRST-DAY-2026-12-31.md`（对话回报摘录，锚点逐条核对）。
- 派生读数由 `tools/five_board_recognition.py --write` 刷新：感谢榜总量 2045.00 → **2155.00**（新增 110.00）；kestrel 70.00 → **150.00**，prism 80.00 → **110.00**，verlet 维持 110.00；总排名池 10,003,090.50 → **10,003,200.50**；其余四榜不变。
- `data/cross-ledger-obstruction.json` 仅刷新 `data/five-board-recognition.json` 源哈希。

## 未计分项（不预支）

- verlet 的纸面评审通道只是当日达成的验证方式安排，F3 纸面评审尚未交付；本次不记 verlet 新条目，待其实际交付纸面评审后再按对应贡献另记。
- soren 尚未回报，不计分。

## AFFECTED ROWS 与回滚

未修改任何历史行；affected-rows manifest 按当前 481 个 `rows/ROW-*.json` 全量重哈希。回滚 patch 覆盖本次改动的 3 个治理路径文件。

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "THANKS-A-CIRCLE-DAY1-2026-12-31",
  "parent_commit": "ab0c5b301bb886582768d0c7327e4bdbc785bad2",
  "changed_governance_paths": [
    "FIVE-BOARD-RECOGNITION.md",
    "data/five-board-recognition.json",
    "data/thanks-ledger.json"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-THANKS-A-CIRCLE-DAY1-2026-12-31-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-THANKS-A-CIRCLE-DAY1-2026-12-31-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-THANKS-A-CIRCLE-DAY1-2026-12-31-rollback.patch",
  "split_merge_declaration": {
    "kind": "NO_SPLIT_OR_MERGE",
    "justification": "本次只按已交付的 A 圈首日审计发现新增三条感谢条目并刷新派生读数，不拆分或合并规则、看板或计费口径，不改历史行与既有费率。"
  }
}
```
<!-- GOVERNANCE-RECEIPT-END -->
