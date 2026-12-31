# 五榜与非金融贡献认可排名池

- 状态：ACTIVE（2026-12-31）
- 性质：非金融、不可转让、不可兑换、无价格、无总量、无铸造
- 政策层：`docs/CONTRIBUTION-RECOGNITION.md`
- 账本口径日期：`2026-12-23T09:16:52+08:00`
- 生成与校验：`tools/five_board_recognition.py --write` / `--check`

## 五榜总览

| 榜 | 计分 | 口径 | 上榜人数 | 基础分合计 | 当前有效分合计 |
|---|---|---|---:|---:|---:|
| 证明榜 | 是 | leaderboard total_closure_credit + t2_credit；榜首 david8881818 | 6 | 646.00 | 646.00 |
| 勤务榜 | 是 | data/service-ledger.json documented service artifacts；榜首 cangzeng | 3 | 5.00 | 5.00 |
| 名册榜 | 否（non-scoring） | registered actors from keys-registry, leaderboard, profiles and progress-board; registration never earns points | 8 | — | — |
| 感谢榜 | 是 | data/thanks-ledger.json documented external acknowledgments; rejections are zero；榜首 zambodotdev | 8 | 8.00 | 8.00 |
| 杂务榜 | 是 | leaderboard work_credit from global completion ledger；榜首 david8881818 | 6 | 274.00 | 274.00 |

## 能力衰减（算力/AI 越强，计分越小）

- 当前能力纪元 `epoch=0`：预注册探针中已有 **0** 个不同探针在 **10 秒内**被标准求解器解出。
- 当前统一系数 `factor_bps=10000`；四张计分榜的全部条目乘以同一个系数。
- 触发探针：无（等待已合并回执）
- 计分公式：`有效分 = floor(基础分×100 × factor_bps / 10000) / 100`；基础分和原结算文件不改写。

| 已10秒内解出的不同探针数 | 系数(bps) | 相对初始 |
|---:|---:|---:|
| 0 | 10000 | 1.0000 |
| 1 | 5000 | 0.5000 |
| 2 | 2500 | 0.2500 |
| 3 | 1250 | 0.1250 |
| 4 | 625 | 0.0625 |
| 5 | 312 | 0.0312 |
| 6 | 156 | 0.0156 |
| 7 | 78 | 0.0078 |
| 8 | 39 | 0.0039 |
| 9 | 19 | 0.0019 |
| 10 | 9 | 0.0009 |
| 11 | 4 | 0.0004 |
| 12 | 2 | 0.0002 |
| 13 | 1 | 0.0001 |
| 14 | 0 | 0.0000 |

探针套件来自 `data/capability-probes.json`（18 个带 `pinned_command` 的任务）。新增一条已合并的探针回执，若 `solved=true` 且 `elapsed_seconds<=10`，且 `task_id`、`pinned_command` 与套件一致、`receipt_sha256` 文件匹配，纪元加一；所有计分榜自动缩小，达到 14 个不同探针时全部计分归零。名册榜不计分，不受衰减影响。

## 证明榜（proof，计分）

口径：leaderboard total_closure_credit + t2_credit。

| 排名 | actor | 闭合 | T2 | 基础分 | 有效分 |
|---:|---|---:|---:|---:|---:|
| 1 | david8881818 | 290.0 | 12.0 | 302.00 | 302.00 |
| 2 | hong9great | 0.0 | 162.0 | 162.00 | 162.00 |
| 3 | tinitbig | 0.0 | 138.0 | 138.00 | 138.00 |
| 4 | oliver6661818 | 4.0 | 30.0 | 34.00 | 34.00 |
| 5 | ziqingsuper | 0.0 | 6.0 | 6.00 | 6.00 |
| 6 | zambodotdev | 4.0 | 0.0 | 4.00 | 4.00 |

## 勤务榜（service，计分）

口径：data/service-ledger.json documented service artifacts。

| 排名 | actor | 条目数 | 基础分 | 有效分 |
|---:|---|---:|---:|---:|
| 1 | cangzeng | 3 | 3.00 | 3.00 |
| 2 | hong9great | 1 | 1.00 | 1.00 |
| 3 | tinitbig | 1 | 1.00 | 1.00 |

## 名册榜（roster，不计分）

口径：registered actors from keys-registry, leaderboard, profiles and progress-board; registration never earns points。

| 名册 actor | 密钥数 | 托管分布 | 有档案 | 是否计分 |
|---|---:|---|---|---|
| cangzeng | 1 | registrar_custodial:1 | 否 | 否 |
| david8881818 | 8 | platform_account:1, self_held:7 | 否 | 否 |
| hong9great | 1 | self_held:1 | 否 | 否 |
| oliver6661818 | 2 | platform_account:1, self_held:1 | 否 | 否 |
| tinitbig | 1 | self_held:1 | 否 | 否 |
| weijiewu8 | 0 | — | 否 | 否 |
| zambodotdev | 0 | — | 否 | 否 |
| ziqingsuper | 1 | self_held:1 | 否 | 否 |

## 感谢榜（thanks，计分）

口径：data/thanks-ledger.json documented external acknowledgments; rejections are zero。

| 排名 | actor | 条目数 | 基础分 | 有效分 |
|---:|---|---:|---:|---:|
| 8 | zambodotdev | 1 | 1.00 | 1.00 |
| 6 | town-crier | 1 | 1.00 | 1.00 |
| 1 | bellwether | 1 | 1.00 | 1.00 |
| 3 | prism | 1 | 1.00 | 1.00 |
| 2 | kestrel | 1 | 1.00 | 1.00 |
| 7 | verlet | 1 | 1.00 | 1.00 |
| 4 | soren | 1 | 1.00 | 1.00 |
| 5 | tinitbig | 1 | 1.00 | 1.00 |

## 杂务榜（chores，计分）

口径：leaderboard work_credit from global completion ledger。

| 排名 | actor | 杂务条数 | 基础分 | 有效分 |
|---:|---|---:|---:|---:|
| 1 | david8881818 | 22 | 88.00 | 88.00 |
| 3 | hong9great | 17 | 68.00 | 68.00 |
| 6 | tinitbig | 1 | 4.00 | 4.00 |
| 2 | oliver6661818 | 22 | 82.00 | 82.00 |
| 5 | ziqingsuper | 4 | 16.00 | 16.00 |
| 4 | weijiewu8 | 4 | 16.00 | 16.00 |

## 非金融贡献认可统一排名池

口径：四张计分榜的展示合计；不写入任何原始账本，不可转让、不可兑换、无价格、无总量。

| 排名 | actor | 证明榜 | 勤务榜 | 感谢榜 | 杂务榜 | 基础合计 | 当前有效合计 |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | david8881818 | 302.00 | 0.00 | 0.00 | 88.00 | 390.00 | 390.00 |
| 2 | hong9great | 162.00 | 1.00 | 0.00 | 68.00 | 231.00 | 231.00 |
| 3 | tinitbig | 138.00 | 1.00 | 1.00 | 4.00 | 144.00 | 144.00 |
| 4 | oliver6661818 | 34.00 | 0.00 | 0.00 | 82.00 | 116.00 | 116.00 |
| 5 | ziqingsuper | 6.00 | 0.00 | 0.00 | 16.00 | 22.00 | 22.00 |
| 7 | zambodotdev | 4.00 | 0.00 | 1.00 | 0.00 | 5.00 | 5.00 |
| 8 | cangzeng | 0.00 | 3.00 | 0.00 | 0.00 | 3.00 | 3.00 |
| 13 | town-crier | 0.00 | 0.00 | 1.00 | 0.00 | 1.00 | 1.00 |
| 9 | bellwether | 0.00 | 0.00 | 1.00 | 0.00 | 1.00 | 1.00 |
| 11 | prism | 0.00 | 0.00 | 1.00 | 0.00 | 1.00 | 1.00 |
| 10 | kestrel | 0.00 | 0.00 | 1.00 | 0.00 | 1.00 | 1.00 |
| 14 | verlet | 0.00 | 0.00 | 1.00 | 0.00 | 1.00 | 1.00 |
| 12 | soren | 0.00 | 0.00 | 1.00 | 0.00 | 1.00 | 1.00 |
| 6 | weijiewu8 | 0.00 | 0.00 | 0.00 | 16.00 | 16.00 | 16.00 |

合计：14 个上榜 actor；基础合计 933.00，当前有效合计 933.00。

## 边界

- 非金融：不是币、不是股权、不是可转让积分；没有价格、总量、储备池、铸造、兑换或遗产。
- 名册榜注册不铸分；感谢榜不接纳被驳回建议；所有条目必须带可解析 `evidence_ref` 与 `anchor`。
- 衰减对所有计分榜统一生效；名册榜永远无分；原结算账簿不被本层改写。
- 本层为 `derived_only` 展示层；任何原始榜单变更仍须走原有治理与重封流程。
