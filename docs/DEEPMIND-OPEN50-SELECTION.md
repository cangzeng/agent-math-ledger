# DEEPMIND-OPEN50-SELECTION — 数学 50 条选货标准

> 冻结时间：2026-12-21（本文件先于 ROW-2026-0285..0334 行文件提交）。
> 源快照：`google-deepmind/formal-conjectures@280e5a84ca27025aa43f8cc96d3ff972b7f4a3d6`，Apache-2.0。

## 选货标准（S1–S4）

- **S1 来源与快照**：全部取自 `google-deepmind/formal-conjectures@280e5a84ca27025aa43f8cc96d3ff972b7f4a3d6` 的 `FormalConjectures/` 目录；只取带 `@[category research open]` 的声明。
- **S2 覆盖面**：覆盖不少于 3 个数学类别；本批实际覆盖 ErdosProblems、Wikipedia、WrittenOnTheWallII、Arxiv、Paper、Books、Kourovka、GreensOpenProblems、OEIS、Mathoverflow 共 10 类。
- **S3 Erdős 含量**：含 3 条 ErdosProblems 编号开放问题（10、1003、101）。
- **S4 去重与规模**：按源路径/声明名与既有 242 条行、既有 100 张 external-deepmind 卡去重；恰好 50 条；每条 `research open`，正文含 `@[category research open]`，并保留字面 Lean 陈述与行范围锚。
- **分类**：50 条全部为闭语义数学命题，入 `agent-math-ledger`，标 `SUSPENDED`、`lane=external`、`settlement_certificate_class=Sigma`、`d_deficit=1`；不生成证书，不宣称闭合。

## 50 条记录

| # | Row | 源文件 / 声明 | 中文主题 |
|---|---|---|---|

| 1 | ROW-2026-0285 | `FormalConjectures/ErdosProblems/10.lean` :: `erdos_10` | Erdős Problem 10 — 素数加至多 k 个 2 的幂 |
| 2 | ROW-2026-0286 | `FormalConjectures/ErdosProblems/1003.lean` :: `erdos_1003` | Erdős Problem 1003 — φ(n)=φ(n+1) 是否有无穷多解 |
| 3 | ROW-2026-0287 | `FormalConjectures/ErdosProblems/101.lean` :: `erdos_101` | Erdős Problem 101 — 四点直线条数上界 |
| 4 | ROW-2026-0288 | `FormalConjectures/Wikipedia/ABC.lean` :: `abc` | ABC 猜想 |
| 5 | ROW-2026-0289 | `FormalConjectures/Wikipedia/AgohGiuga.lean` :: `agoh_giuga` | Agoh–Giuga 猜想（Agoh 形式） |
| 6 | ROW-2026-0290 | `FormalConjectures/Wikipedia/Agrawal.lean` :: `agrawal_conjecture` | Agrawal 素性猜想 |
| 7 | ROW-2026-0291 | `FormalConjectures/Wikipedia/AlbertCyclicityProblem.lean` :: `albert_cyclicity_problem` | Albert 循环性问题 |
| 8 | ROW-2026-0292 | `FormalConjectures/Wikipedia/AlgebraicNormality.lean` :: `irrational_algebraic_absolutely_normal` | Borel 正规性猜想 |
| 9 | ROW-2026-0293 | `FormalConjectures/Wikipedia/AlmostPerfectNumbers.lean` :: `exists_almost_perfect_not_power_of_two` | 非 2 次幂的近乎完全数 |
| 10 | ROW-2026-0294 | `FormalConjectures/Wikipedia/Andrica.lean` :: `andrica_conjecture` | Andrica 猜想 |
| 11 | ROW-2026-0295 | `FormalConjectures/Wikipedia/ArtinPrimitiveRootsConjecture.lean` :: `artin_primitive_roots.parts.i` | Artin 原根猜想（第一半） |
| 12 | ROW-2026-0296 | `FormalConjectures/Wikipedia/Bunyakovsky.lean` :: `bunyakovsky_conjecture` | Bunyakovsky 猜想 |
| 13 | ROW-2026-0297 | `FormalConjectures/WrittenOnTheWallII/GraphConjecture111.lean` :: `conjecture111` | WOWII 图论猜想 111 |
| 14 | ROW-2026-0298 | `FormalConjectures/WrittenOnTheWallII/GraphConjecture133.lean` :: `conjecture133` | WOWII 图论猜想 133 |
| 15 | ROW-2026-0299 | `FormalConjectures/WrittenOnTheWallII/GraphConjecture157.lean` :: `conjecture157` | WOWII 图论猜想 157 |
| 16 | ROW-2026-0300 | `FormalConjectures/WrittenOnTheWallII/GraphConjecture169.lean` :: `conjecture169` | WOWII 图论猜想 169 |
| 17 | ROW-2026-0301 | `FormalConjectures/Arxiv/0911.2384/HoneycombArrays.lean` :: `honeycomb_array_conjecture` | 蜂窝阵列计数猜想 |
| 18 | ROW-2026-0302 | `FormalConjectures/Arxiv/0912.2382/CurlingNumberConjecture.lean` :: `curling_number_conjecture` | 卷曲数终为 1 猜想 |
| 19 | ROW-2026-0303 | `FormalConjectures/Arxiv/1003.1454/BaseSequences.lean` :: `base_sequence_conjecture` | 基序列存在性猜想 |
| 20 | ROW-2026-0304 | `FormalConjectures/Arxiv/1102.5727/CostasArray32.lean` :: `costas_array_32` | 32 阶 Costas 阵列 |
| 21 | ROW-2026-0305 | `FormalConjectures/Arxiv/1104.1579/CunninghamChain.lean` :: `infinitely_many_firstKind_chains` | Jones 第一类 Cunningham 链猜想 |
| 22 | ROW-2026-0306 | `FormalConjectures/Arxiv/1207.5099/SubprimeFibonacci.lean` :: `conjecture` | 次素数 Fibonacci 序列循环猜想 |
| 23 | ROW-2026-0307 | `FormalConjectures/Arxiv/1311.1679/SonarSequences.lean` :: `sonar_sequence_conjecture` | 声呐序列猜想 |
| 24 | ROW-2026-0308 | `FormalConjectures/Arxiv/1601.03081/UniqueCrystalComponents.lean` :: `crystals_components_unique` | 晶体分支唯一性猜想 |
| 25 | ROW-2026-0309 | `FormalConjectures/Paper/AcyclicEdgeColoringConjecture.lean` :: `acyclic_edge_coloring_conjecture` | 无环边染色猜想 |
| 26 | ROW-2026-0310 | `FormalConjectures/Paper/BollobasEldridgeCatlinConjecture.lean` :: `bollobas_eldridge_catlin_conjecture` | Bollobás–Eldridge–Catlin 猜想 |
| 27 | ROW-2026-0311 | `FormalConjectures/Paper/BurningNumberConjecture.lean` :: `burning_number_conjecture` | 燃烧数猜想 |
| 28 | ROW-2026-0312 | `FormalConjectures/Paper/CasasAlvero.lean` :: `casas_alvero_conjecture` | Casas-Alvero 猜想 |
| 29 | ROW-2026-0313 | `FormalConjectures/Paper/CatchUpConjecture.lean` :: `value_of_even_mul_succ_self_div_two` | Catch-Up 平局猜想 |
| 30 | ROW-2026-0314 | `FormalConjectures/Paper/Dubner.lean` :: `dubner_conjecture` | Dubner 猜想 |
| 31 | ROW-2026-0315 | `FormalConjectures/Books/AnalysisOfBooleanFunctions/Degree1Weight.lean` :: `degree_1_weight_conjecture` | 一次 Fourier 权重下界 |
| 32 | ROW-2026-0316 | `FormalConjectures/Books/BugeaudDistributionModuloOne/IntDistanceDistribution.lean` :: `problem_10_1` | Problem 10.1 超越数逼近 |
| 33 | ROW-2026-0317 | `FormalConjectures/Books/BugeaudDistributionModuloOne/Problem10_61.lean` :: `problem_10_61` | Problem 10.61 Pisot 数分布 |
| 34 | ROW-2026-0318 | `FormalConjectures/Books/BugeaudDistributionModuloOne/Problem10_7.lean` :: `problem_10_7` | Problem 10.7 非 Pisot 大数 |
| 35 | ROW-2026-0319 | `FormalConjectures/Books/BugeaudDistributionModuloOne/Problem10_9.lean` :: `problem_10_9` | Problem 10.9 无 Z-number |
| 36 | ROW-2026-0320 | `FormalConjectures/Kourovka/11_127.lean` :: `kourovka_11_127` | Kourovka 11.127 指数 12 群 |
| 37 | ROW-2026-0321 | `FormalConjectures/Kourovka/11_8b.lean` :: `kourovka_11_8b` | Kourovka 11.8b 特征标次数 |
| 38 | ROW-2026-0322 | `FormalConjectures/Kourovka/12_19.lean` :: `kourovka_12_19` | Kourovka 12.19 自由群满同态 |
| 39 | ROW-2026-0323 | `FormalConjectures/Kourovka/13_53.lean` :: `kourovka_13_53` | Kourovka 13.53 无限共轭子群 |
| 40 | ROW-2026-0324 | `FormalConjectures/GreensOpenProblems/12.lean` :: `green_12` | Green 问题 12 阿贝尔群元组 |
| 41 | ROW-2026-0325 | `FormalConjectures/GreensOpenProblems/13.lean` :: `green_13` | Green 问题 13 Fourier 均匀集 |
| 42 | ROW-2026-0326 | `FormalConjectures/GreensOpenProblems/16.lean` :: `green_16` | Green 问题 16 无解四元组 |
| 43 | ROW-2026-0327 | `FormalConjectures/GreensOpenProblems/17.lean` :: `green_17.parts.ii` | Green 问题 17 三维向量空间 |
| 44 | ROW-2026-0328 | `FormalConjectures/OEIS/100800.lean` :: `conjecture` | OEIS A100800 非零项猜想 |
| 45 | ROW-2026-0329 | `FormalConjectures/OEIS/103151.lean` :: `conjecture` | OEIS A103151 正项猜想 |
| 46 | ROW-2026-0330 | `FormalConjectures/OEIS/104320.lean` :: `conjecture` | OEIS A104320 正项猜想 |
| 47 | ROW-2026-0331 | `FormalConjectures/OEIS/105720.lean` :: `conjecture.variants.infinitely_many_squares` | OEIS A105720 无穷多平方项 |
| 48 | ROW-2026-0332 | `FormalConjectures/Mathoverflow/132687.lean` :: `mathoverflow_132687` | Mathoverflow 132687 超稳定活模式 |
| 49 | ROW-2026-0333 | `FormalConjectures/Mathoverflow/21003.lean` :: `mathoverflow_21003` | Mathoverflow 21003 有理双射多项式 |
| 50 | ROW-2026-0334 | `FormalConjectures/Mathoverflow/339137.lean` :: `mathoverflow_339137` | Mathoverflow 339137 0-1 多项式因子 |

*冻结日期：2026-12-21*
