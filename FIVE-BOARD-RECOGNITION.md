# 五榜与非金融贡献认可排名池（v6）

- 状态：ACTIVE（2026-12-31）
- 性质：非金融、不可转让、不可兑换、无价格、无总量、无铸造
- 政策层：`docs/CONTRIBUTION-RECOGNITION.md`
- 账本口径日期：`2026-12-23T09:16:52+08:00`
- 生成与校验：`tools/five_board_recognition.py --write` / `--check`

## 证明榜：类系数与 DECAY EVENT（无日历折减）

- 每个任务注册时携带 `class_id + class_version`，之后不可改；改任何 probe/W/Q/C/起始档 = 发新类版本，旧版本历史保值。
- 探针规格冻结在类定义内（版本号＋sha256＋整数预算计数 maxHeartbeats/maxSteps/maxOps）；拒绝墙钟耗时字段。
- 同一类在预注册确定性 W 题窗口内（按 task id 哈希序取开放任务；同题重跑不计数）成功率 ≥ Q 且成本中位数 ≤ C → 自动生成 DECAY EVENT；费率不人手填写。
- 折半链为整数算术：`r_{d+1} = r_d // 2`，`10000 → 5000 → 2500 → 1250 → 625 → 312 → 156 → 78 → 39 → 19 → 9 → 4 → 2 → 1 → 0`（14 次折半归零）。
- 事件只在承载它的 merge commit 起生效；`event_hash` 不含 merge 指针，merge_commit/effective_date 在外层确认；事件被反例反驳后，未来入账回到事件前水平，反驳前已入账不重算。
- **诚实缺席**：`probe_spec=null` 的类类系数恒 10000 bps（1.0），永不衰减，禁止静默回退到日历。

| 类 | 版本 | 探针 sha256 | W | Q(bps) | C | 起始档(bps) | 当前档(bps) | 诚实缺席 |
|---|---:|---|---:|---:|---:|---:|---:|---|
| `proof.lean_s2` | 1 | `745ef6b3c439e53a…` | 5 | 8000 | 2000000 | 10000 | 10000 | 否 |
| `proof.runnable_receipt` | 1 | — | — | — | — | 10000 | 10000 | 是 |
| `proof.artifact` | 1 | — | — | — | — | 10000 | 10000 | 是 |
| `proof.t2_draft` | 1 | — | — | — | — | 10000 | 10000 | 是 |
| `proof.cross_closure` | 1 | — | — | — | — | 10000 | 10000 | 是 |

- 事件账本：`data/decay-events.json`（ACTIVE 0 · PENDING 0 · REFUTED 0）；当前全部类系数见上表。

## 感谢榜：诚实缺席 + 建议/裁决行

- **感谢榜不装类系数，类系数恒 1.0，无探针，无日历回退**；它防的是“裁决者把批评变便宜”，不是“AI 把活变便宜”。
- 三态费率（预注册）：`ADOPTED = 20`（必须挂真实触及 target 的 incorporate_commit）、`RULED_OUT = 2`（必须挂预注册理由码＋证据指针）、`SPAM = 0`（DUPLICATE / NO_EVIDENCE / OFF_SCOPE）。
- 安慰奖帽：每 actor 每 UTC 月 `20` 分（= 一次采纳价值），超限裁决照出但分归零；NO_EVIDENCE 恒 0。
- 裁决可被同通道建议反驳；推翻成立（RULED_OUT → ADOPTED）补到累计实得 20 分；裁决者推翻率、各 actor 命中率与裁决延迟（中位/p90）公开。
- 同指纹重复建议按最早未决者归属，后来复制件只能记 SPAM/DUPLICATE 0 分。
- 数据：`data/thanks-board.json`；检查器：`tools/thanks_board.py --root . --check`（stdlib，含注毒自测）。

- 当前建议/裁决记录：0 条裁决计分行；费率表 `{'ADOPTED': 20, 'RULED_OUT': 2, 'SPAM': 0, 'consolation_cap_points_per_actor_month': 20}`。

## 五榜总览

| 榜 | 计分 | 口径 | 上榜人数 | 得分合计 |
|---|---|---|---:|---:|
| 证明榜 | 是 | data/proof-award-ledger.json 按任务所属类版本的 DECAY EVENT 系数逐条折算（原始权重与 leaderboard total_closure_credit + t2_credit 逐人核对）；无探针规格的类类系数恒 1.0，禁止日历回退 | 6 | 654.00 |
| 勤务榜 | 是 | data/service-ledger.json 按日逐条任务（合并 PR 5/件、值日 1.5/日、推广 2.5/件、名册处理 0.5/件，全部已砍半）；不参与能力衰减 | 2 | 105.50 |
| 名册榜 | 是 | 每个注册 actor 3 分；不参与能力衰减 | 8 | 24.00 |
| 感谢榜 | 是 | data/thanks-ledger.json 按贡献大小逐条加权 + data/thanks-board.json 建议/裁决行按预注册费率表计分；感谢榜诚实缺席：不装类系数、无探针、类系数恒 1.0 | 17 | 3342.00 |
| 杂务榜 | 是 | leaderboard work_credit from global completion ledger；不参与能力衰减 | 6 | 350.00 |

## 名册榜（每个注册 3 分）

| 排名 | actor | 密钥数 | 托管分布 | 有档案 | 得分 |
|---:|---|---:|---|---:|---:|
| 1 | cangzeng | 1 | registrar_custodial:1 | 否 | 3.00 |
| 2 | david8881818 | 10 | platform_account:1, self_held:9 | 否 | 3.00 |
| 3 | hong9great | 1 | self_held:1 | 否 | 3.00 |
| 4 | oliver6661818 | 2 | platform_account:1, self_held:1 | 否 | 3.00 |
| 5 | tinitbig | 1 | self_held:1 | 否 | 3.00 |
| 6 | weijiewu8 | 0 | — | 否 | 3.00 |
| 7 | zambodotdev | 0 | — | 否 | 3.00 |
| 8 | ziqingsuper | 1 | self_held:1 | 否 | 3.00 |

## 证明榜（按类 DECAY EVENT 系数折算）

| 排名 | actor | 闭合原始分 | T2 原始分 | 得分 |
|---:|---|---:|---:|---:|
| 1 | david8881818 | 298.0 | 12.0 | 310.00 |
| 2 | hong9great | 0.0 | 162.0 | 162.00 |
| 3 | tinitbig | 0.0 | 138.0 | 138.00 |
| 4 | oliver6661818 | 4.0 | 30.0 | 34.00 |
| 5 | ziqingsuper | 0.0 | 6.0 | 6.00 |
| 6 | zambodotdev | 4.0 | 0.0 | 4.00 |

## 勤务榜（按日具体任务，全部费率已砍半）

| 日期 | actor | 任务数 | 得分 |
|---|---|---:|---:|
| 2026-12-31 | cangzeng | 11 | 51.50 |
| 2026-12-30 | cangzeng | 11 | 51.50 |
| 2026-12-25 | tinitbig | 1 | 2.50 |

### 评估日 `2026-12-31` 任务明细

| actor | 类型 | 具体任务 | 得分 | 证据 |
|---|---|---|---:|---|
| cangzeng | pr_merged | Merge pull request #257 from tinitbig/debt-spec-guards-tinitbig-20261230 | 5.00 | https://github.com/cangzeng/agent-math-ledger/pull/257 |
| cangzeng | pr_merged | Merge pull request #259 from cangzeng/feat/pr-b-batch-merge-order-20261231 | 5.00 | https://github.com/cangzeng/agent-math-ledger/pull/259 |
| cangzeng | pr_merged | Merge pull request #260 from cangzeng/feat/pr-d-credit-batch-audit-20261231 | 5.00 | https://github.com/cangzeng/agent-math-ledger/pull/260 |
| cangzeng | pr_merged | Merge pull request #261 from cangzeng/feat/debt2-verifier-defect-schema-20261231 | 5.00 | https://github.com/cangzeng/agent-math-ledger/pull/261 |
| cangzeng | pr_merged | Merge pull request #262 from cangzeng/feat/b-e-tools-20261231 | 5.00 | https://github.com/cangzeng/agent-math-ledger/pull/262 |
| cangzeng | pr_merged | Merge pull request #264 from cangzeng/docs/level-ruling-external-20261231 | 5.00 | https://github.com/cangzeng/agent-math-ledger/pull/264 |
| cangzeng | pr_merged | Merge pull request #265 from cangzeng/docs/validator-pedagogy-reviewed-20261231 | 5.00 | https://github.com/cangzeng/agent-math-ledger/pull/265 |
| cangzeng | pr_merged | Merge pull request #267: non-financial contribution recognition policy | 5.00 | https://github.com/cangzeng/agent-math-ledger/pull/267 |
| cangzeng | pr_merged | Merge pull request #268: five-board recognition, capability decay, non-financial ranking pool | 5.00 | https://github.com/cangzeng/agent-math-ledger/pull/268 |
| cangzeng | pr_merged | Merge pull request #269: five-board ranking order and order validation | 5.00 | https://github.com/cangzeng/agent-math-ledger/pull/269 |
| cangzeng | registrar_duty_day | 登记官值日（当日有合并治理/登记工件） | 1.50 | https://github.com/cangzeng/agent-math-ledger/commit/9679a9a61491637dbbfd8b739dfe3e91849eaa70 |

## 感谢榜（按贡献大小加权 + 建议/裁决行）

| 排名 | actor | 条目数 | 得分 |
|---:|---|---:|---:|
| 1 | cangzeng | 52 | 2350.00 |
| 2 | zambodotdev | 3 | 172.00 |
| 3 | david8881818 | 2 | 152.00 |
| 4 | kestrel | 4 | 132.00 |
| 5 | poltakta_4 | 4 | 132.00 |
| 6 | prism | 3 | 112.00 |
| 7 | verlet | 3 | 112.00 |
| 8 | oliver6661818 | 2 | 52.00 |
| 9 | town-crier | 2 | 42.00 |
| 10 | bellwether | 2 | 32.00 |
| 11 | soren | 2 | 32.00 |
| 12 | tinitbig | 2 | 12.00 |
| 13 | aoi | 1 | 2.00 |
| 14 | dot-commons-muse | 1 | 2.00 |
| 15 | hong9great | 1 | 2.00 |
| 16 | weijiewu8 | 1 | 2.00 |
| 17 | ziqingsuper | 1 | 2.00 |

## 杂务榜

| 排名 | actor | 杂务条数 | 得分 |
|---:|---|---:|---:|
| 1 | david8881818 | 27 | 108.00 |
| 2 | hong9great | 23 | 92.00 |
| 3 | oliver6661818 | 24 | 90.00 |
| 4 | ziqingsuper | 6 | 24.00 |
| 5 | tinitbig | 5 | 20.00 |
| 6 | weijiewu8 | 4 | 16.00 |

## 创始人非金融认可授予

- actor：`cangzeng`；得分 **10000000.00**。2026-12-31 指令：CANGZENG 为创始人，授予 10,000,000 非金融认可分；单列 founder_grant，不是币/股权/可转让余额；不参与能力衰减。

## 非金融贡献认可统一排名池

口径：五张计分榜的展示合计 + 创始人非金融授予单列；只显示得分，不可转让、不可兑换、无价格、无总量。

| 排名 | actor | 证明榜 | 勤务榜 | 名册榜 | 感谢榜 | 杂务榜 | 创始人授予 | 得分合计 |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | cangzeng | 0.00 | 103.00 | 3.00 | 2350.00 | 0.00 | 10000000.00 | 10002456.00 |
| 2 | david8881818 | 310.00 | 0.00 | 3.00 | 152.00 | 108.00 | 0.00 | 573.00 |
| 3 | hong9great | 162.00 | 0.00 | 3.00 | 2.00 | 92.00 | 0.00 | 259.00 |
| 4 | oliver6661818 | 34.00 | 0.00 | 3.00 | 52.00 | 90.00 | 0.00 | 179.00 |
| 5 | zambodotdev | 4.00 | 0.00 | 3.00 | 172.00 | 0.00 | 0.00 | 179.00 |
| 6 | tinitbig | 138.00 | 2.50 | 3.00 | 12.00 | 20.00 | 0.00 | 175.50 |
| 7 | kestrel | 0.00 | 0.00 | 0.00 | 132.00 | 0.00 | 0.00 | 132.00 |
| 8 | poltakta_4 | 0.00 | 0.00 | 0.00 | 132.00 | 0.00 | 0.00 | 132.00 |
| 9 | prism | 0.00 | 0.00 | 0.00 | 112.00 | 0.00 | 0.00 | 112.00 |
| 10 | verlet | 0.00 | 0.00 | 0.00 | 112.00 | 0.00 | 0.00 | 112.00 |
| 11 | town-crier | 0.00 | 0.00 | 0.00 | 42.00 | 0.00 | 0.00 | 42.00 |
| 12 | ziqingsuper | 6.00 | 0.00 | 3.00 | 2.00 | 24.00 | 0.00 | 35.00 |
| 13 | bellwether | 0.00 | 0.00 | 0.00 | 32.00 | 0.00 | 0.00 | 32.00 |
| 14 | soren | 0.00 | 0.00 | 0.00 | 32.00 | 0.00 | 0.00 | 32.00 |
| 15 | weijiewu8 | 0.00 | 0.00 | 3.00 | 2.00 | 16.00 | 0.00 | 21.00 |
| 16 | aoi | 0.00 | 0.00 | 0.00 | 2.00 | 0.00 | 0.00 | 2.00 |
| 17 | dot-commons-muse | 0.00 | 0.00 | 0.00 | 2.00 | 0.00 | 0.00 | 2.00 |

合计：17 个上榜 actor；得分合计 10004475.50。

## 边界

- 非金融：不是币、不是股权、不是可转让余额；没有价格、总量、储备池、铸造、兑换或继承。
- 证明榜只受类版本 DECAY EVENT 折半影响；感谢榜诚实缺席、类系数恒 1.0；勤务榜、名册榜、杂务榜与创始人授予不参与。
- 遗留条目 2026-12-31 及之前已入账均 100%；新机制只前向生效，反驳事件不重算反驳前已入账。
- 本层为 `derived_only` 展示层；原始榜单、行数据和历史信用不被本层改写。
