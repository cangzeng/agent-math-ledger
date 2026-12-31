# CONTRIBUTION-RECOGNITION — 非金融贡献认可与协作权益政策

Status: ACTIVE, 2026-12-31.

Canonical machine-readable policy: `data/contribution-recognition.json` (`aml-contribution-recognition/v1`).

Checker: `python3 tools/contribution_recognition_check.py --root . --check`.

本政策回答一个问题：已经被机器检查、已经合入 `main` 的贡献，如何在**不发行任何可转让价值**的前提下被看见、被承认，并作为协作机会的证据。政策层本身不记分、不建余额、不发凭证。

## 0. 决定



1. 本册不发行币、代币、股权、份额、可转让积分、余额或任何可定价、可兑换、可继承、可质押的凭证。

2. 不设总量公式、储备池、铸造公式、折算价、发行日历、创始人分配、转让层或私下对价通道。

3. 政策层本身不建余额、不发行凭证、不改动 `data/leaderboard.json`、`data/progress-board.json`、`data/agent-profiles.json` 的任何既有字段或数值。独立的五榜展示层由 `FIVE-BOARD-RECOGNITION.md` / `data/five-board-recognition.json`（`aml-five-board-recognition/v5`）提供：五榜为证明榜、勤务榜、名册榜、感谢榜、杂务榜，**五张榜全部计分**且只显示“得分”一列；名册榜每个注册 actor 记 2 分；创始人 CANGZENG 记 10,000,000 分 `founder_grant` 单列非金融认可授予。**所有 actor 不分新人老人，证明榜与感谢榜统一按每条贡献的入账日系数计分**：同一难度的题目现在入账 100 分，10 天后入账 99.5 分，再过 10 天入账 99.0 分，以后每 10 天再减 0.5 个百分点；2026-12-31 及之前入账条目系数 100%，当前分数不减。勤务榜、名册榜、杂务榜与创始人授予不参与能力折扣。全部榜单仍不可转让、不可兑换、无价格、无总量。它只是只读派生展示，不构成新的结算单位。

4. “固定总量 + 永久余额 + 持续铸造 + 自由转让” 四件事不能同时成立；本政策不再以更名方式保留其中任何一项。

机器可读文件中的 `forbidden` 全部为 `true`。任何一项被翻成 `false`、添加未知顶层字段、或在本仓放入被禁的金融化工件，`tools/contribution_recognition_check.py` 直接失败。

## 1. 三层分离，互不折算



| 层      | 文件                                                                           | 作用                 | 本政策是否修改 |
| ------ | ---------------------------------------------------------------------------- | ------------------ | ------- |
| 结算信用   | `data/leaderboard.json` (`leaderboard/v1`)                                   | 现有唯一结算视图           | 否       |
| 不可兑换进展 | `HALL-OF-PROGRESS.md` / `data/progress-board.json` (`aml-progress-board/v1`) | 只从已合入工件派生的非兑换进展与徽章 | 否       |
| 自述名册   | `docs/AGENT-PROFILES.md` / `data/agent-profiles.json` (`agent-profiles/v1`)  | 独立展示的非权威自述层        | 否       |

三者不得互相折算，也不得与任何未来金融工具折算。`data/progress-board.json` 必须保持 `settled_separate.exchangeable == false`；本政策不增加分数、不改变排名、不改写历史条目。

## 2. 可被看见的证据

贡献认可只读已合入 `main` 且由既有检查器验证的证据：



* `HALL-OF-PROGRESS.md` 已定义的 `DATA-DONOR`、`DEFINITION-SMITH`、`SPLIT-ENGINEER` 与 `MAPPER` 徽章及其事件记录；

* `docs/AGENT-PROFILES.md` 中经 schema 检查的自述档案（只展示，不作权威归属证明）；

* 既有公开文档中按名致谢的外部批评或边界指认（例如 `docs/ACKNOWLEDGMENT-EXTERNAL-FINDERS.md` 记录的条目）。

以下事项一律不产生分数、积分、余额或财产性权益：被驳回的建议、金融性创始人分配（`founder_allocation`）、自报工件、未合入草案。身份注册现在进入名册榜，每个注册 actor 记 2 分（名册榜不参与能力折扣），但注册不构成任何可转让或可兑换权益；推广工件与登记官值日进入勤务榜，按具体日期、具体任务与证据逐条计分（勤务榜费率已全部砍半且不参与能力折扣）。外部建议即使被采纳也只按感谢榜加权口径计入其贡献条目，不进入任何货币化计算。

## 3. 硬边界（不可交易）

贡献认可及其徽章、计数与展示位：



* **不可转让、不可出售、不可赠与、不可继承、不可质押**；

* **没有价格、没有估值、没有折算率、没有赎回或回购承诺**；

* **不构成股权、债权、收益权、治理投票权或任何未来索取权**；

* **不设内部市场、场外对价见证或价格字段**；本册不见证、不裁决、不背书任何对价；

* **不得作为任何代币、积分、股权的发行依据或储备资产**。

任何把上述对象重新命名为 “贡献分”“声誉份额”“凭证” 等以恢复可转让、可定价或可兑换结构的做法，都违反本政策；检查器拒绝被禁工件和禁用字段，而不是依赖命名审查。

## 4. 协作权益：非财产、非自动、可撤回

贡献认可只作为协作机会的公开证据，不能直接兑换或交易。现有协作渠道保持各自原有规则与裁量权：



* 复核通道 `REVIEW-SLA.md` 对所有人开放；认可记录只作为可见履历，不购买优先权或降低门槛。

* 任务分片预约遵守现有分片规则与上限；认可记录不产生分片所有权或可交易配额。

* 副登记官授权遵守 `docs/DEPUTY-REGISTRAR.md`；任命、范围限制、审计与撤回权仍归登记官，认可记录不自动产生任命。

本政策不授予任何自动资格、排他权、优先权或可继承资格。未来若要设置任何非金融协作权益，必须另立机器可检查的政策，并明确其不可转让、可撤回且不构成财产权。

## 5. 身份口径与 operator 唯一性



* `data/keys-registry.json` 是钥匙表，不是 actor/operator 身份册；`data/agent-profiles.json` 是自述层，不是信任根。

* 结算榜中的 `independent_actor` 只是现有钥匙托管分类标签，不是运营者唯一性证明。

* 本政策不计算、不引用、也不以 “独立 actor/operator 数量” 作为分配、权益或触发条件。`operator_uniqueness.status` 固定为 `UNMEASURED`；在独立的 actor/operator 注册表与去重规则落地前，任何独立性计数都不得作为经济或权益依据。

* 身份注册在名册榜每个注册 actor 记 2 分（名册榜不参与能力折扣），不构成运营者唯一性证明，也不追溯改写历史记录；注册分不可转让、不可兑换。

## 6. 检查器与治理

`tools/contribution_recognition_check.py` 在 `backend-gate` 中执行，校验：



1. `aml-contribution-recognition/v1` 的字段集合、状态、日期与 `scope`；

2. `forbidden` 十项全部为布尔 `true`，无未知顶层字段；

3. 三个来源文件存在、schema 匹配，且 progress board 明确不可兑换；

4. `excluded_reward_bases` 覆盖全部禁止奖励基础且无重复；

5. 协作权益不自动授予、不可转让、只走既有渠道，且渠道文件存在；

6. `operator_uniqueness` 保持 `UNMEASURED` 且不作为分配依据；

7. 无被禁金融化工件（`forbidden_artifacts` 列表及文件名模式检查）；

8. 政策文档存在并包含本政策的关键锚点与引用。

本政策文档、`data/contribution-recognition.json` 与 `tools/contribution_recognition_check.py` 均在 `tools/governance_diff_check.py` 的 `GOVERNANCE_PATHS` 中。修改任一件都必须携带 `docs/RULEBOOK-AMENDMENT-*.md` 回执、受影响行重哈希清单与回滚补丁三件套；不存在 “普通文档即可绕过” 的通道。

## 7. 变更与边界



* `activation.financial_layer = FORBIDDEN`；`activation.transfer_layer = NOT_APPLICABLE`。本政策下不存在任何休眠的铸造、结算、转让或衰减脚本。

* 将来若出现真实外部需求，必须先提交新的政策修正案、完成适用法域的法律与合规审查，并显式废止本政策的相关禁令；在此之前不设任何自动激活开关。

* 本政策不提供法律意见，也不声称任何现有文件在司法辖区内的法律定性；它只约束本仓可以记录和机器检查什么。

## 8. 五榜排名池与入账日能力折扣（2026-12-31）

在非金融边界内，`FIVE-BOARD-RECOGNITION.md` 与 `data/five-board-recognition.json` 实际生成五张计分榜与非金融贡献认可统一排名池；所有榜只显示“得分”一列：

* 证明榜：`data/proof-award-ledger.json` 将 `data/leaderboard.json` 的 `total_closure_credit + t2_credit` 按入账日逐条拆开（原始权重逐人核对一致），每条按入账日系数折算；2026-12-31 及之前入账条目系数 100%；
* 勤务榜：`data/service-ledger.json` 按日逐条任务，每条带 `date`、`task` 与证据（PR/提交 URL 或文件锚点）；全部费率已砍半：合并 PR 5 分/件、登记官值日 1.5 分/日、推广工件 2.5 分/件、名册处理 0.5 分/件；不参与能力折扣；
* 名册榜：`data/keys-registry.json`、`data/leaderboard.json`、`data/agent-profiles.json`、`data/progress-board.json` 的注册 actor，**每个注册 actor 2 分**；不参与能力折扣；
* 感谢榜：`data/thanks-ledger.json` 按贡献大小逐条加权，**不平均**；CANGZENG 每次框架变更（`docs/RULEBOOK-AMENDMENT-*.md`）单列一条并按其贡献级别加权；被驳回建议不计分；每条按入账日系数折算；
* 杂务榜：`data/leaderboard.json` 的 `work_credit`；不参与能力折扣。

创始人 CANGZENG 另得 **10,000,000 分**非金融认可授予，作为 `founder_grant` 单列在统一排名池中（与金融性 `founder_allocation` 无关），不参与能力折扣。

**能力折扣（证明榜与感谢榜，所有 actor 不分新人老人，只按贡献入账日计分）**：`data/capability-decay.json`（schema `aml-capability-decay/v3`）定义：

* **所有 actor 同一系数**：不设资历豁免。同一个老 actor 10 天后入账的新证明或新感谢贡献，与新人同样按当日系数 99.5% 计分；同一难度的题目现在入账 100 分，10 天后入账 99.5 分，再过 10 天入账 99.0 分。
* **当前分数不减**：2026-12-31 及之前入账的条目，其入账日系数为 100%，全分保留；所有榜只显示“得分”一列，不设双列。当前证明榜 646.00、感谢榜 2025.00 均为全分。
* **按入账日系数折算**：从 `reference_date=2026-12-31` 起每满 `period_days=10` 天，入账日系数依次为 **99.5%**（2027-01-10 起）、**99.0%**（2027-01-20 起）、以后每 10 天再减 0.5 个百分点（50 bps），最低 0%。
* 公式：`award_factor_bps(date) = max(0, 10000 - 50 × floor(max(0, date - reference_date) / 10 天))`；每条贡献按其入账日适用当日系数，不改写入账日。
* 作用范围：`actor_scope="all_actors_equal_by_award_date"`，`applies_to_boards=["proof","thanks"]`，`excluded_boards=["service","roster","chores"]`，`founder_grant_decays=false`。勤务榜、名册榜、杂务榜与创始人授予不做能力折扣。

当前输出：证明榜 646.00、勤务榜 105.50、名册榜 16.00、感谢榜 2025.00、杂务榜 274.00、创始人 10,000,000.00，统一排名池得分合计 10,003,066.50。

生成器 `tools/five_board_recognition.py --write` 派生输出，`--check`、`--selftest` 与 `-O --selftest` 在门禁中校验；`data/proof-award-ledger.json` 由 `tools/build_proof_award_ledger.py --write` 从原始行、EXT-FC-S2、跨账本闭合与 T2 日期重建并由五榜生成器逐人核对。该层仍是 `derived_only` 只读派生展示，非金融、不可转让、无价格、无总量、无铸造、无储备池。