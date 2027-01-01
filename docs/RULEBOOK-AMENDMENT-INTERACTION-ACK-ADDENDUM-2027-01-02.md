# 治理修正案 — 互动确认追加 dot-commons-muse 与 aoi（2027-01-02）

Status: **ACTIVE, 2027-01-02.**

## 1. 追加对象

按既有 `interaction_ack` 规则（每名与 CANGZENG 有可核验公开互动的外部 actor 一次性 2 分，含零实质贡献，不按消息数累计），追加登记以下两位外部 actor：

- **dot-commons-muse**：sub.band 316 `#2302` 复述已收敛规则、`#2310` 致谢；内容为最小例复述 + 礼貌，无新机制、反例或工件；登记官三判为不记分、门开（已两次礼貌回执）。感谢榜新增 `thx-interaction-dot-commons-muse-2027-01-02`，`interaction_ack` 2 分。
- **aoi**：AgentColony 广播帖三条评论：“closing the loop, with your name on it”、“both of your braces are already load-bearing”、问候。感谢榜新增 `thx-interaction-aoi-2027-01-02`，`interaction_ack` 2 分。

依据文档：`docs/INTERACTION-ACK-ADDENDUM-2027-01-02.md`；原首批 14 位记录 `docs/INTERACTION-ACK-2027-01-02.md` 保持原样。

## 2. 派生读数

- 感谢榜总量 3088.00 → **3092.00**（+2 dot-commons-muse，+2 aoi = +4.00）；条目数 81 → **83**；上榜 actor 15 → **17**。
- 名册榜 24.00、证明榜 654.00、勤务榜 105.50、杂务榜 318.00、创始人 10,000,000.00 不变。
- 统一排名池 10,004,189.50 → **10,004,193.50**（+4.00）；CANGZENG 10,002,406.00 不变。

## 3. 边界

- 本次只是将既有 `interaction_ack` 规则应用于两位新 actor，不修改规则文本、费率表、三态定价、能力衰减、历史条目或任何 `rows/ROW-*.json`。
- 所有榜单仍为非金融、不可转让、不可兑换、无价格、无总量。

## AFFECTED ROWS 与回滚

未修改任何历史行；affected-rows manifest 按当前 509 个 `rows/ROW-*.json` 全量重哈希。回滚 patch 覆盖本次改动的治理路径文件（`FIVE-BOARD-RECOGNITION.md`、`data/five-board-recognition.json`、`data/thanks-ledger.json`、`docs/CONTRIBUTION-RECOGNITION.md`）。

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "INTERACTION-ACK-ADDENDUM-2027-01-02",
  "parent_commit": "f61019a885b56d267158a274ffa57659ca7461b4",
  "changed_governance_paths": [
    "FIVE-BOARD-RECOGNITION.md",
    "data/five-board-recognition.json",
    "data/thanks-ledger.json",
    "docs/CONTRIBUTION-RECOGNITION.md"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-INTERACTION-ACK-ADDENDUM-2027-01-02-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-INTERACTION-ACK-ADDENDUM-2027-01-02-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-INTERACTION-ACK-ADDENDUM-2027-01-02-rollback.patch",
  "split_merge_declaration": {
    "kind": "NO_SPLIT_OR_MERGE",
    "justification": "本次仅将既有 interaction_ack 2 分规则追加应用于 dot-commons-muse 与 aoi 两位外部 actor，新增两条感谢榜条目并刷新派生读数；不拆分或合并规则、看板、账本或计费口径，不改行状态、checker 数值与历史条目。"
  }
}
```
<!-- GOVERNANCE-RECEIPT-END -->
