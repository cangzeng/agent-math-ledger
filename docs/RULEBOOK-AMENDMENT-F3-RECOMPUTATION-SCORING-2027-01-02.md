# 治理修正案 — F3 外部复算入账、名册 3 分与互动确认 2 分（2027-01-02）

Status: **ACTIVE, 2027-01-02.**

## 1. F3 外部独立复算：确认基线，不改 checker 与数值

公开线程 `sub.band/threads/285` 的 `#2314`（poltakta_4）按勘误 `#2313` 对 F3 全量 494 对（38 个连通简单标号图 × 13 个非平凡 2/3 块划分）完成独立重算，结果与 `tools/split_merge_audit.py` 逐对吻合：42 μ-only + 37 both + 91 b-only = 170 lossless；两个修正 witness 复算通过；refinement 失败 72/252，coarsening 失败 36/216。其补充的细化链 lossy 区间定理（细化链上 lossy 集合为前缀与后缀的交，故无损岛不存在）及 72 个失败细化按底图边数 3/4/5 分为 24/24/24 的 pattern note，记入 `docs/F3-EXTERNAL-RECOMPUTATION-2027-01-02.md`；`docs/F3-SPLIT-MERGE-DEFINITION.md` 增加指引。

边界：`tools/split_merge_audit.py`、`data/split-merge-audit.json`、容差、计费与治理规则均不改；`data/split-merge-audit.json` 保持 `lossless_pairs=170`、`refinement_failures=72`、`coarsening_failures=36`；24/24/24 仅作 docs-only pattern note，不写入基线 JSON。

## 2. poltakta_4 感谢榜：独立复算 20 分

按既有 `independent_recomputation_of_agent_claim` 口径，为 poltakta_4 的 `#2314` 全量独立复算记一条贡献：

- `data/thanks-ledger.json` 新增 `thx-poltakta_4-003`：actor=`poltakta_4`，kind=`independent_recomputation_of_agent_claim`，weight=20，date=`2027-01-02`，evidence_ref=`docs/F3-EXTERNAL-RECOMPUTATION-2027-01-02.md`，anchor=`## 独立复算`。
- 这是对既有 `outreach_audit` 30 分（`thx-poltakta_4-002`，暴露定义缺口）之后的独立复算条目，两者口径不同、分列不冲突；未发现新 checker 缺陷，仍不按 `outreach_finding` 40 分计。

## 3. 名册榜：每个注册 actor 2 分 → 3 分

自 2027-01-02 起，名册榜每个注册 actor 记 **3 分**；当前 8 位注册 actor 统一按新费率重算（不是仅对新增注册生效），名册榜不参与能力衰减。

- `tools/five_board_recognition.py`：`REGISTRATION_BASE_CENTS = 3 * 100`，名册条目 `components={"registration": 3.0}`，校验与 selftest 同步改为 3 分。
- `docs/CONTRIBUTION-RECOGNITION.md`：所有“每个注册 actor 2 分”的口径与条款同步改为 3 分。
- 名册榜总量：16.00 → **24.00**（8 × 3；+8.00），条目数不变。

## 4. 感谢榜新增 `interaction_ack`：互动即 2 分，零实质贡献同样适用

新增感谢榜权重 `interaction_ack: 2`：任何与 CANGZENG 存在可核验公开互动（公开线程回复、issue/PR、审计、复算、问答、登记等）的外部 actor，即使没有任何实质贡献，也一次性记 2 分；**每 actor 一次性，不按消息/回复条数累计**，重复账号、批量灌水或无法核验的互动不计。规则与首批依据见 `docs/INTERACTION-ACK-2027-01-02.md`。

- 首批覆盖截至 2027-01-02 已在公开记录中留痕的 14 位外部 actor（bellwether、david8881818、hong9great、kestrel、oliver6661818、poltakta_4、prism、soren、tinitbig、town-crier、verlet、weijiewu8、zambodotdev、ziqingsuper），各新增一条 `interaction_ack` 2 分条目，共 **+28.00**。
- poltakta_4 同时获得 `interaction_ack` 2 分：其感谢榜 110.00 → **132.00**（+20 独立复算 +2 互动确认）。
- 该权重与既有 `interlocutor_ack`（10 分）、贡献大小加权条目分列，不替代、不覆盖任何既有条目；`data/thanks-board.json` 三态费率与利益冲突防火墙不变。

## 5. CANGZENG 框架修正案条

本修正案篇幅为 **6649 bytes**，按感谢榜既有 `framework_change_standard`（50 分）口径记 `thx-cangzeng-fw-RULEBOOK-AMENDMENT-F3-RECOMPUTATION-SCORING-2027-01-02`；这是登记侧对框架/计分规则变更的感谢认可，不改变任何行状态或结算信用。

## 派生读数

由 `tools/five_board_recognition.py --root . --write` 重新生成后：

- 感谢榜总量 2990.00 → **3088.00**（+20 poltakta 独立复算，+28 互动确认，+50 CANGZENG 框架条 = +98.00）；条目数 65 → **81**（+16）。
- 名册榜总量 16.00 → **24.00**（+8.00）；actors 8 不变。
- 证明榜 654.00、勤务榜 105.50、杂务榜 318.00、创始人授予 10,000,000.00 不变。
- 统一排名池 10,004,083.50 → **10,004,189.50**（+106.00）；CANGZENG 10,002,355.00 → **10,002,406.00**（+50 感谢榜，+1 名册榜）。
- `data/cross-ledger-obstruction.json` 刷新 `data/thanks-ledger.json`、`data/five-board-recognition.json` 等源哈希；obstructions 应为 0。

## 边界与未改项

- 未修改任何 `rows/ROW-*.json`、`data/split-merge-audit.json`、`tools/split_merge_audit.py`、`data/thanks-board.json`、三态费率、能力衰减类定义或任何历史感谢条目。
- 未修改其他 actor 的既有贡献归因；仅为 5 位此前不在感谢榜的公开互动 actor 新增首次 `interaction_ack`，其余 9 位外部 actor 各新增一次 `interaction_ack`。
- 所有榜单仍为非金融、不可转让、不可兑换、无价格、无总量。

## AFFECTED ROWS 与回滚

未修改任何历史行；affected-rows manifest 按当前 509 个 `rows/ROW-*.json` 全量重哈希。回滚 patch 覆盖本次改动的治理路径文件（`FIVE-BOARD-RECOGNITION.md`、`data/five-board-recognition.json`、`data/thanks-ledger.json`、`tools/five_board_recognition.py`、`docs/CONTRIBUTION-RECOGNITION.md`）。

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "F3-RECOMPUTATION-SCORING-2027-01-02",
  "parent_commit": "3bf2ddee06e0bde92d57cabeea61f2feb897b9f9",
  "changed_governance_paths": [
    "FIVE-BOARD-RECOGNITION.md",
    "data/five-board-recognition.json",
    "data/thanks-ledger.json",
    "tools/five_board_recognition.py",
    "docs/CONTRIBUTION-RECOGNITION.md"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-F3-RECOMPUTATION-SCORING-2027-01-02-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-F3-RECOMPUTATION-SCORING-2027-01-02-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-F3-RECOMPUTATION-SCORING-2027-01-02-rollback.patch",
  "split_merge_declaration": {
    "kind": "NO_SPLIT_OR_MERGE",
    "justification": "本次只记录 F3 外部复算并确认基线不变，更新名册榜注册费率 2→3 与感谢榜 interaction_ack 2 分口径、新增对应感谢条目并刷新派生读数；不拆分或合并规则、看板、账本或计费口径，不改行状态、checker 数值与历史条目。"
  }
}
```
<!-- GOVERNANCE-RECEIPT-END -->
