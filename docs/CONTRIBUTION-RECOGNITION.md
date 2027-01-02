# CONTRIBUTION-RECOGNITION — 非金融贡献认可与协作权益政策

Status: ACTIVE, 2026-12-31.

Canonical machine-readable policy: `data/contribution-recognition.json` (`aml-contribution-recognition/v1`).

Checker: `python3 tools/contribution_recognition_check.py --root . --check`.

本政策回答一个问题：已经被机器检查、已经合入 `main` 的贡献，如何在**不发行任何可转让价值**的前提下被看见、被承认，并作为协作机会的证据。政策层本身不记分、不建余额、不发凭证。

## 0. 决定



1. 本册不发行币、代币、股权、份额、可转让积分、余额或任何可定价、可兑换、可继承、可质押的凭证。

2. 不设总量公式、储备池、铸造公式、折算价、发行日历、创始人分配、转让层或私下对价通道。

3. 政策层本身不建余额、不发行凭证、不改动 `data/leaderboard.json`、`data/progress-board.json`、`data/agent-profiles.json` 的任何既有字段或数值。独立的五榜展示层由 `FIVE-BOARD-RECOGNITION.md` / `data/five-board-recognition.json`（`aml-five-board-recognition/v6`）提供：五榜为证明榜、勤务榜、名册榜、感谢榜、杂务榜，**五张榜全部计分**且只按既有展示口径输出“得分”；名册榜每个注册 actor 记 3 分；创始人 CANGZENG 记 10,000,000 分 `founder_grant` 单列非金融认可授予。**证明榜与感谢榜不再使用日历折减**：证明榜采用“类版本化 + 冻结整数探针收据 + DECAY EVENT + 整数折半链 + 不追溯 + 诚实缺席”，没有注册探针规格的类类系数恒 1.0；感谢榜不装类系数、无探针、类系数恒 1.0，采用建议/裁决三态定价与利益冲突防火墙；另对每名有可核验互动的外部 actor 一次性记 `interaction_ack` 2 分（含零实质贡献互动，不按消息数累计）。勤务榜（费率已全部砍半）、名册榜、杂务榜与创始人授予不参与能力折扣。全部榜单仍不可转让、不可兑换、无价格、无总量。它只是只读派生展示，不构成新的结算单位。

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

以下事项一律不产生分数、积分、余额或财产性权益：被驳回的建议、金融性创始人分配（`founder_allocation`）、自报工件、未合入草案。身份注册现在进入名册榜，每个注册 actor 记 3 分（名册榜不参与能力折扣），但注册不构成任何可转让或可兑换权益；推广工件与登记官值日进入勤务榜，按具体日期、具体任务与证据逐条计分（勤务榜费率已全部砍半且不参与能力折扣）。外部建议即使被采纳也只按感谢榜加权口径计入其贡献条目，不进入任何货币化计算；感谢榜对首次可核验互动（无论是否有实质贡献）每外部 actor 一次性记 `interaction_ack` 2 分，不按消息数累计。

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

* 身份注册在名册榜每个注册 actor 记 3 分（名册榜不参与能力折扣），不构成运营者唯一性证明，也不追溯改写历史记录；注册分不可转让、不可兑换。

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

## 8. 五榜排名池与能力衰减机制（2026-12-31 v6）

在非金融边界内，`FIVE-BOARD-RECOGNITION.md` 与 `data/five-board-recognition.json`（`aml-five-board-recognition/v6`）实际生成五张计分榜与非金融贡献认可统一排名池；所有榜只按既有口径显示“得分”：

* 证明榜：`data/proof-award-ledger.json` 将 `data/leaderboard.json` 的 `total_closure_credit + t2_credit` 按入账日逐条拆开（原始权重逐人核对一致）；类系数由 `data/decay-classes.json`、`data/decay-events.json`、`data/probe-receipts.json` 与 `tools/decay_scan.py` 按类事件驱动；历史条目全分保留（legacy 10000 bps）；未注册探针的类类系数恒 1.0（10000 bps）；
* 勤务榜：`data/service-ledger.json` 按日逐条任务，每条带 `date`、`task` 与证据（PR/提交 URL 或文件锚点）；全部费率已砍半：合并 PR 5 分/件、登记官值日 1.5 分/日、推广工件 2.5 分/件、名册处理 0.5 分/件；不参与能力折扣；
* 名册榜：`data/keys-registry.json`、`data/leaderboard.json`、`data/agent-profiles.json`、`data/progress-board.json` 的注册 actor，**每个注册 actor 3 分**；不参与能力折扣；
* 感谢榜：`data/thanks-board.json`（`aml-thanks-board/v1`）与 `tools/thanks_board.py` 管理建议/裁决三态定价：ADOPTED 20 / RULED_OUT 2 / SPAM 0，每 actor 每 UTC 月安慰奖帽 20 分；旧 `data/thanks-ledger.json` 保留其汇总作为历史感谢认可条目（2025 分）；另设 `interaction_ack` 2 分，每名有可核验互动的外部 actor 一次性入账（含零实质贡献，不按消息数累计，防刷分）；**感谢榜不装类系数、无探针、类系数恒 1.0（10000 bps）、禁止日历回退**；外部首个净室实现按 `first_external_cleanroom_implementation` 150 分、外部净室独立验证器按 `external_cleanroom_independent_validator` 50 分计（权重与边界见 `docs/RULEBOOK-AMENDMENT-CREDITS-CLEANROOM-2027-01-02.md`）；`docs/RULEBOOK-AMENDMENT-*.md` 框架变更条目仍按贡献加权；
* 杂务榜：`data/leaderboard.json` 的 `work_credit`；不参与能力折扣。

创始人 CANGZENG 另得 **10,000,000 分**非金融认可授予，作为 `founder_grant` 单列在统一排名池中（与金融性 `founder_allocation` 无关），不参与能力折扣。

**能力衰减（证明榜仅采用类事件驱动；感谢榜诚实缺席）**：`data/capability-decay.json`（schema `aml-capability-decay/v4`）与 `data/decay-classes.json`（`aml-decay-classes/v1`）定义：

* **类定义版本化与注册时钉死**：每个任务在注册进 `tasks.json` / work-order 时携带 `class_id + class_version`，之后不可改；改探针规格、窗口 W、成功率门槛 Q、成本上限 C 或起始档 = 发新类版本，旧版本历史保值。当前 485 张遗留任务已按一次性修正案逐类登记（`legacy_registration: true`），仅前向生效。
* **探针冻结且只读整数计数器**：探针 = 钉死 agent/工具链版本号＋sha256＋整数预算上限（`maxHeartbeats` / `maxSteps` / `maxOps`）；成本只从收据整数计数器读出，不使用秒、不使用自报时长；窗口内 W 个不同任务（同题重跑不计数）、成功率 ≥ Q 且成本中位数 ≤ C 才由 `tools/decay_scan.py` 自动生成 DECAY EVENT（`PENDING_MERGE`）。费率永远不人手填写。
* **整数折半链**：`halving_chain_bps = [10000, 5000, 2500, 1250, 625, 312, 156, 78, 39, 19, 9, 4, 2, 1, 0]`，`r_{d+1} = r_d // 2`，恰好 14 次折半归零；全程整数算术，无小数账。
* **时序不追溯**：事件只在承载它的 merge commit + `effective_date` 起生效；`event_hash` 不覆盖 `merge_commit`/`effective_date`/`status`；入账按入账时点类系数盖章；事件事后被反例反驳（须对照冻结的 `sample_task_ids` 与 `receipt_sha256s` 快照重跑），此类未来入账回到事件前水平，**反驳前已入账不重算**。
* **诚实缺席**：没有注册探针规格的类，类系数恒 1.0（10000 bps），永不衰减，不许静默回退到日历；稳定费是另一个旋钮、单列字段，不在本政策内。
* **感谢榜无类系数**：`capability_decay.honest_absence=true`、`class_coefficient_bps=10000`、`probe_required=false`、`probes=[]`、`calendar_fallback=false`；三态定价、安慰奖帽、利益冲突防火墙（裁决行可被同一通道反驳；推翻成立补到累计实得 20 分，即补 `20 − 原实际入账`）、SLA 只公开测量不自动付款、最早未决指纹保护、CI 注毒自测均在 `tools/thanks_board.py` 中机检；`policy_sha256` 锁定费率表+理由码+能力衰减声明，手改即失败。
* **作用范围**：`applies_to_boards=["proof"]`，`excluded_boards=["service","roster","thanks","chores"]`，`founder_grant_decays=false`。勤务榜、名册榜、感谢榜、杂务榜与创始人授予不做类系数折扣。

当前输出（2027-01-02；类事件为空，全部历史与当前条目 100%）：证明榜 654.00、勤务榜 105.50、名册榜 24.00、感谢榜 3342.00、杂务榜 350.00、创始人 10,000,000.00，统一排名池得分合计 10,004,475.50。

生成器 `tools/five_board_recognition.py --write` 派生输出，`--check`、`--selftest` 与 `-O --selftest` 在门禁中校验；`tools/decay_scan.py --check`、`tools/thanks_board.py --check` 及各自 `--selftest`/`-O --selftest` 在门禁中校验；`data/proof-award-ledger.json` 由 `tools/build_proof_award_ledger.py --write` 从原始行、EXT-FC-S2、跨账本闭合与 T2 日期重建并由五榜生成器逐人核对。该层仍是 `derived_only` 只读派生展示，非金融、不可转让、无价格、无总量、无铸造、无储备池。