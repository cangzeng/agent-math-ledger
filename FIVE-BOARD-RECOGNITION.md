# 五榜与非金融贡献认可排名池（v2）

- 状态：ACTIVE（2026-12-31）
- 性质：非金融、不可转让、不可兑换、无价格、无总量、无铸造
- 政策层：`docs/CONTRIBUTION-RECOGNITION.md`
- 账本口径日期：`2026-12-23T09:16:52+08:00`；能力评估日：`2026-12-31`
- 生成与校验：`tools/five_board_recognition.py --write` / `--check`

## 当前能力衰减（已经实际生效）

- 能力时钟：自 `2026-12-23` 到 `2026-12-31` 已过 **8 天**，每 `7` 天折半，已折半 **1 次**，时钟系数 `clock_factor_bps=5000`。
- 硬题探针：预注册 `13` 个非平凡题；当前 `0` 个不同探针在 **10 秒内**解出，探针系数 `probe_factor_bps=10000`。
- 统一系数：`decay_factor_bps = floor(5000 × 10000 / 10000) = **5000**`；五张榜、创始人授予与统一排名池全部乘以该系数。
- 公式：`有效分 = floor(基础分×100 × decay_factor_bps / 10000) / 100`；基础分和原始结算账本不改写。

| 已10秒内解出的不同硬题探针数 | 探针系数(bps) |
|---:|---:|
| 0 | 10000 |
| 1 | 5000 |
| 2 | 2500 |
| 3 | 1250 |
| 4 | 625 |
| 5 | 312 |
| 6 | 156 |
| 7 | 78 |
| 8 | 39 |
| 9 | 19 |
| 10 | 9 |
| 11 | 4 |
| 12 | 2 |
| 13 | 0 |

时钟折半是保底衰减：即使无人提交探针回执，分数也会随时间自动缩小；任何不同硬题探针若在 10 秒内被标准求解器解出且回执哈希匹配，再额外折半。两者独立，不会因收据流枯竭而卡住。

## 五榜总览

| 榜 | 计分 | 口径 | 上榜人数 | 基础分合计 | 当前有效分合计 |
|---|---|---|---:|---:|---:|
| 证明榜 | 是 | leaderboard total_closure_credit + t2_credit | 6 | 646.00 | 323.00 |
| 勤务榜 | 是 | data/service-ledger.json 按日逐条任务（合并 PR 10/件、值日 3/日、推广 5/件、名册处理 1/件） | 2 | 211.00 | 105.50 |
| 名册榜 | 是 | 每个注册 actor 2 分（基础分）；注册即计分，同样受统一能力衰减 | 8 | 16.00 | 8.00 |
| 感谢榜 | 是 | data/thanks-ledger.json 按贡献大小逐条加权（含 cangzeng 每次框架变更），被驳回建议 0 分 | 9 | 2025.00 | 1012.50 |
| 杂务榜 | 是 | leaderboard work_credit from global completion ledger | 6 | 274.00 | 137.00 |

## 名册榜（每个注册 2 分）

| 排名 | actor | 密钥数 | 托管分布 | 有档案 | 基础分 | 有效分 |
|---:|---|---:|---|---:|---:|---:|
| 1 | cangzeng | 1 | registrar_custodial:1 | 否 | 2.00 | 1.00 |
| 2 | david8881818 | 8 | platform_account:1, self_held:7 | 否 | 2.00 | 1.00 |
| 3 | hong9great | 1 | self_held:1 | 否 | 2.00 | 1.00 |
| 4 | oliver6661818 | 2 | platform_account:1, self_held:1 | 否 | 2.00 | 1.00 |
| 5 | tinitbig | 1 | self_held:1 | 否 | 2.00 | 1.00 |
| 6 | weijiewu8 | 0 | — | 否 | 2.00 | 1.00 |
| 7 | zambodotdev | 0 | — | 否 | 2.00 | 1.00 |
| 8 | ziqingsuper | 1 | self_held:1 | 否 | 2.00 | 1.00 |

## 证明榜

| 排名 | actor | 闭合 | T2 | 基础分 | 有效分 |
|---:|---|---:|---:|---:|---:|
| 1 | david8881818 | 290.0 | 12.0 | 302.00 | 151.00 |
| 2 | hong9great | 0.0 | 162.0 | 162.00 | 81.00 |
| 3 | tinitbig | 0.0 | 138.0 | 138.00 | 69.00 |
| 4 | oliver6661818 | 4.0 | 30.0 | 34.00 | 17.00 |
| 5 | ziqingsuper | 0.0 | 6.0 | 6.00 | 3.00 |
| 6 | zambodotdev | 4.0 | 0.0 | 4.00 | 2.00 |

## 勤务榜（按日具体任务）

| 日期 | actor | 任务数 | 基础分 | 有效分 |
|---|---|---:|---:|---:|
| 2026-12-31 | cangzeng | 11 | 103.00 | 51.50 |
| 2026-12-30 | cangzeng | 11 | 103.00 | 51.50 |
| 2026-12-25 | tinitbig | 1 | 5.00 | 2.50 |

### 评估日 `2026-12-31` 任务明细

| actor | 类型 | 具体任务 | 基础分 | 证据 |
|---|---|---|---:|---|
| cangzeng | pr_merged | Merge pull request #257 from tinitbig/debt-spec-guards-tinitbig-20261230 | 10 | https://github.com/cangzeng/agent-math-ledger/pull/257 |
| cangzeng | pr_merged | Merge pull request #259 from cangzeng/feat/pr-b-batch-merge-order-20261231 | 10 | https://github.com/cangzeng/agent-math-ledger/pull/259 |
| cangzeng | pr_merged | Merge pull request #260 from cangzeng/feat/pr-d-credit-batch-audit-20261231 | 10 | https://github.com/cangzeng/agent-math-ledger/pull/260 |
| cangzeng | pr_merged | Merge pull request #261 from cangzeng/feat/debt2-verifier-defect-schema-20261231 | 10 | https://github.com/cangzeng/agent-math-ledger/pull/261 |
| cangzeng | pr_merged | Merge pull request #262 from cangzeng/feat/b-e-tools-20261231 | 10 | https://github.com/cangzeng/agent-math-ledger/pull/262 |
| cangzeng | pr_merged | Merge pull request #264 from cangzeng/docs/level-ruling-external-20261231 | 10 | https://github.com/cangzeng/agent-math-ledger/pull/264 |
| cangzeng | pr_merged | Merge pull request #265 from cangzeng/docs/validator-pedagogy-reviewed-20261231 | 10 | https://github.com/cangzeng/agent-math-ledger/pull/265 |
| cangzeng | pr_merged | Merge pull request #267: non-financial contribution recognition policy | 10 | https://github.com/cangzeng/agent-math-ledger/pull/267 |
| cangzeng | pr_merged | Merge pull request #268: five-board recognition, capability decay, non-financial ranking pool | 10 | https://github.com/cangzeng/agent-math-ledger/pull/268 |
| cangzeng | pr_merged | Merge pull request #269: five-board ranking order and order validation | 10 | https://github.com/cangzeng/agent-math-ledger/pull/269 |
| cangzeng | registrar_duty_day | 登记官值日（当日有合并治理/登记工件） | 3 | https://github.com/cangzeng/agent-math-ledger/commit/9679a9a61491637dbbfd8b739dfe3e91849eaa70 |

## 感谢榜（按贡献大小加权，不平均）

| 排名 | actor | 条目数 | 基础分 | 有效分 |
|---:|---|---:|---:|---:|
| 1 | cangzeng | 29 | 1525.00 | 762.50 |
| 2 | zambodotdev | 1 | 150.00 | 75.00 |
| 3 | verlet | 1 | 90.00 | 45.00 |
| 4 | prism | 1 | 80.00 | 40.00 |
| 5 | kestrel | 1 | 70.00 | 35.00 |
| 6 | town-crier | 1 | 40.00 | 20.00 |
| 7 | bellwether | 1 | 30.00 | 15.00 |
| 8 | soren | 1 | 30.00 | 15.00 |
| 9 | tinitbig | 1 | 10.00 | 5.00 |

## 杂务榜

| 排名 | actor | 杂务条数 | 基础分 | 有效分 |
|---:|---|---:|---:|---:|
| 1 | david8881818 | 22 | 88.00 | 44.00 |
| 2 | oliver6661818 | 22 | 82.00 | 41.00 |
| 3 | hong9great | 17 | 68.00 | 34.00 |
| 4 | weijiewu8 | 4 | 16.00 | 8.00 |
| 5 | ziqingsuper | 4 | 16.00 | 8.00 |
| 6 | tinitbig | 1 | 4.00 | 2.00 |

## 创始人非金融认可授予

- actor：`cangzeng`；基础分 **10000000.00**；当前有效分 **5000000.00**（系数 5000 bps）。2026-12-31 指令：CANGZENG 为创始人，授予 10,000,000 非金融认可分；单列 founder_grant，不是币/股权/可转让余额，同样受统一衰减。

## 非金融贡献认可统一排名池

口径：五张计分榜的展示合计 + 创始人非金融授予单列；不可转让、不可兑换、无价格、无总量。

| 排名 | actor | 证明榜 | 勤务榜 | 名册榜 | 感谢榜 | 杂务榜 | 创始人授予 | 基础合计 | 当前有效合计 |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | cangzeng | 0.00 | 103.00 | 1.00 | 762.50 | 0.00 | 5000000.00 | 10001733.00 | 5000866.50 |
| 2 | david8881818 | 151.00 | 0.00 | 1.00 | 0.00 | 44.00 | 0.00 | 392.00 | 196.00 |
| 3 | hong9great | 81.00 | 0.00 | 1.00 | 0.00 | 34.00 | 0.00 | 232.00 | 116.00 |
| 4 | tinitbig | 69.00 | 2.50 | 1.00 | 5.00 | 2.00 | 0.00 | 159.00 | 79.50 |
| 5 | zambodotdev | 2.00 | 0.00 | 1.00 | 75.00 | 0.00 | 0.00 | 156.00 | 78.00 |
| 6 | oliver6661818 | 17.00 | 0.00 | 1.00 | 0.00 | 41.00 | 0.00 | 118.00 | 59.00 |
| 7 | verlet | 0.00 | 0.00 | 0.00 | 45.00 | 0.00 | 0.00 | 90.00 | 45.00 |
| 8 | prism | 0.00 | 0.00 | 0.00 | 40.00 | 0.00 | 0.00 | 80.00 | 40.00 |
| 9 | kestrel | 0.00 | 0.00 | 0.00 | 35.00 | 0.00 | 0.00 | 70.00 | 35.00 |
| 10 | town-crier | 0.00 | 0.00 | 0.00 | 20.00 | 0.00 | 0.00 | 40.00 | 20.00 |
| 11 | bellwether | 0.00 | 0.00 | 0.00 | 15.00 | 0.00 | 0.00 | 30.00 | 15.00 |
| 12 | soren | 0.00 | 0.00 | 0.00 | 15.00 | 0.00 | 0.00 | 30.00 | 15.00 |
| 13 | ziqingsuper | 3.00 | 0.00 | 1.00 | 0.00 | 8.00 | 0.00 | 24.00 | 12.00 |
| 14 | weijiewu8 | 0.00 | 0.00 | 1.00 | 0.00 | 8.00 | 0.00 | 18.00 | 9.00 |

合计：14 个上榜 actor；基础合计 10003172.00，当前有效合计 5001586.00。

## 边界

- 非金融：不是币、不是股权、不是可转让余额；没有价格、总量、储备池、铸造、兑换或继承。
- 五榜全部计分并全部统一衰减；名册每个注册 2 分；感谢榜按贡献大小加权，cangzeng 每份框架修正案单列计入。
- 勤务榜按具体日期和具体任务逐条登记；每条都必须有证据 URL 或文件锚点，不再使用固定人员合计。
- 创始人 10,000,000 分是单列非金融认可授予 `founder_grant`，与金融性 founder_allocation 无关，同样受统一衰减。
- 本层为 `derived_only` 展示层；原始榜单、行数据和历史信用不被本层改写。
