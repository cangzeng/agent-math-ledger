# DeepMind 数学开放问题 50B 选目（ROW-2026-0348..ROW-2026-0397）

- 冻结时间：2026-12-24T10:10:00+08:00；源仓 `google-deepmind/formal-conjectures` main commit `5f2098d5aa4410777edbbc2d49b5b8671eec7835`（commit date 2026-12-23T21:23:27Z）；release tag `bench-v1-lean4.27.0` @ `7a41db3d761324599812d6ca6cb6a9f311046dc7`。
- 来源：`FormalConjectures/**` 中带 `@[category research open]` 的 Lean 声明；只取 `research open`，不取 solved/benchmark。
- 去重：排除已有 60 个数学册外部来源路径与 110 条已登记 (path, decl)，且排除 50B 物理批次的全部键；不重用 2026-12-21 数学 50 条的任何路径。
- 口径：第三方开放问题库存登记；`Sigma` 类，Lean backend `n_supplied=0`，`d_deficit=1`；不构成闭合、不进入 demand。
- 覆盖：9 个目录，50 条：ErdosProblems 8、Wikipedia 8、OEIS 10、Arxiv 7、Paper 7、Books 3、Kourovka 3、GreensOpenProblems 2、Mathoverflow 2。
- 逐行锚与中文题名见下表；`statement_en` 为锚定行范围内的源码字面陈述。

| # | row_id | 源声明 | 文件锚 | 目录 | 中文题名 |
|---:|---|---|---|---|---|
| 1 | ROW-2026-0348 | `erdos_100` | `FormalConjectures/ErdosProblems/100.lean#L43-L48` | ErdosProblems | Erdős 100 — 平面分离点集直径下界 |
| 2 | ROW-2026-0349 | `erdos_100.variants.strong` | `FormalConjectures/ErdosProblems/100.lean#L52-L57` | ErdosProblems | Erdős 100 — 加强直径下界 |
| 3 | ROW-2026-0350 | `erdos_1002` | `FormalConjectures/ErdosProblems/1002.lean#L41-L46` | ErdosProblems | Erdős 1002 — 分数部分和渐近分布 |
| 4 | ROW-2026-0351 | `erdos_1004` | `FormalConjectures/ErdosProblems/1004.lean#L41-L44` | ErdosProblems | Erdős 1004 — 连续欧拉函数值相异 |
| 5 | ROW-2026-0352 | `erdos_1011` | `FormalConjectures/ErdosProblems/1011.lean#L52-L53` | ErdosProblems | Erdős 1011 — 含三角形的最小边数阈值 |
| 6 | ROW-2026-0353 | `erdos_1013.parts.i` | `FormalConjectures/ErdosProblems/1013.lean#L68-L70` | ErdosProblems | Erdős 1013 — 无三角形高色数图阶渐近 |
| 7 | ROW-2026-0354 | `erdos_1013.parts.ii` | `FormalConjectures/ErdosProblems/1013.lean#L80-L82` | ErdosProblems | Erdős 1013 — 相邻 h_3 比值极限 |
| 8 | ROW-2026-0355 | `erdos_102` | `FormalConjectures/ErdosProblems/102.lean#L115-L117` | ErdosProblems | Erdős 102 — 平面点线配置富线增长 |
| 9 | ROW-2026-0356 | `alspach_conjecture.variants.oberwolfach` | `FormalConjectures/Wikipedia/AlspachConjecture.lean#L182-L189` | Wikipedia | Oberwolfach 问题 |
| 10 | ROW-2026-0357 | `relatively_prime_amicable` | `FormalConjectures/Wikipedia/AmicableNumbers.lean#L65-L67` | Wikipedia | 互素亲和数对 |
| 11 | ROW-2026-0358 | `infinitely_many_amicable` | `FormalConjectures/Wikipedia/AmicableNumbers.lean#L80-L81` | Wikipedia | 无穷多亲和数对 |
| 12 | ROW-2026-0359 | `opposite_parity_amicable` | `FormalConjectures/Wikipedia/AmicableNumbers.lean#L93-L95` | Wikipedia | 异奇偶亲和数对 |
| 13 | ROW-2026-0360 | `andrews_curtis_conjecture` | `FormalConjectures/Wikipedia/AndrewsCurtis.lean#L76-L79` | Wikipedia | Andrews–Curtis 猜想 |
| 14 | ROW-2026-0361 | `balanced_primes` | `FormalConjectures/Wikipedia/BalancedPrimes.lean#L36-L38` | Wikipedia | 平衡素数 |
| 15 | ROW-2026-0362 | `balanced_primes_order` | `FormalConjectures/Wikipedia/BalancedPrimes.lean#L46-L49` | Wikipedia | 高阶平衡素数 |
| 16 | ROW-2026-0363 | `bateman_horn_conjecture` | `FormalConjectures/Wikipedia/BatemanHornConjecture.lean#L81-L89` | Wikipedia | Bateman–Horn 猜想 |
| 17 | ROW-2026-0364 | `conjecture` | `FormalConjectures/OEIS/100474.lean#L146-L147` | OEIS | OEIS A100474 — 下一素数项 |
| 18 | ROW-2026-0365 | `conjecture` | `FormalConjectures/OEIS/101779.lean#L70-L71` | OEIS | OEIS A101779 — 参数 k 的存在性 |
| 19 | ROW-2026-0366 | `conjecture` | `FormalConjectures/OEIS/102847.lean#L74-L75` | OEIS | OEIS A102847 — 下一素数项 |
| 20 | ROW-2026-0367 | `conjecture.variants.a_40` | `FormalConjectures/OEIS/103662.lean#L138-L140` | OEIS | OEIS A103662 — a(40) 存在性 |
| 21 | ROW-2026-0368 | `conjecture` | `FormalConjectures/OEIS/105020.lean#L93-L102` | OEIS | OEIS A105020 — 序列版 Goldbach |
| 22 | ROW-2026-0369 | `conjecture_disjoint_starting_values` | `FormalConjectures/OEIS/105210.lean#L87-L93` | OEIS | OEIS A105210 — 不合并起始值 |
| 23 | ROW-2026-0370 | `conjecture` | `FormalConjectures/OEIS/105210.lean#L100-L107` | OEIS | OEIS A105210 — 无穷多不合并序列 |
| 24 | ROW-2026-0371 | `conjecture.variants.moll_p_mod_4_eq_1` | `FormalConjectures/OEIS/105751.lean#L95-L97` | OEIS | OEIS A105751 — Moll 猜想 p≡1 mod 4 情形 |
| 25 | ROW-2026-0372 | `conjecture` | `FormalConjectures/OEIS/107247.lean#L132-L134` | OEIS | OEIS A107247 — 下一素数项 |
| 26 | ROW-2026-0373 | `conjecture` | `FormalConjectures/OEIS/108129.lean#L72-L74` | OEIS | OEIS A108129 — 最小 Riesel 数 |
| 27 | ROW-2026-0374 | `isGenericRank_of_le_critical` | `FormalConjectures/Arxiv/0805.3777/TensorRank.lean#L290-L293` | Arxiv | Friedland 猜想 — 张量泛型秩 |
| 28 | ROW-2026-0375 | `disjoint_golomb_rulers` | `FormalConjectures/Arxiv/1405.4535/DisjointGolombRulers.lean#L132-L136` | Arxiv | 不交 Golomb 标尺 |
| 29 | ROW-2026-0376 | `binary_golay_other_lengths` | `FormalConjectures/Arxiv/1602.03722/BinaryGolayLengths.lean#L118-L120` | Arxiv | 二元 Golay 对长度 |
| 30 | ROW-2026-0377 | `maximalLength_le_strong` | `FormalConjectures/Arxiv/1609.08688/sIncreasingrTuples.lean#L309-L310` | Arxiv | s-递增 r-元组上界 |
| 31 | ROW-2026-0378 | `crossing_superlinear` | `FormalConjectures/Arxiv/1701.04475/CrossingPartitionRank.lean#L91-L94` | Arxiv | Naslund 交叉划分秩 |
| 32 | ROW-2026-0379 | `second_moment` | `FormalConjectures/Arxiv/1701.08900/SecondMoment.lean#L44-L49` | Arxiv | Pittel 二阶矩猜想 |
| 33 | ROW-2026-0380 | `second_moment_one_extra_worker` | `FormalConjectures/Arxiv/1701.08900/SecondMoment.lean#L53-L57` | Arxiv | Pittel 单多一工人市场二阶矩 |
| 34 | ROW-2026-0381 | `alon_jaeger_tarsi_conjecture` | `FormalConjectures/Paper/AlonJaegerTarsiConjecture.lean#L62-L65` | Paper | Alon–Jaeger–Tarsi 猜想 |
| 35 | ROW-2026-0382 | `alon_jaeger_tarsi_conjecture.variants.prime_field` | `FormalConjectures/Paper/AlonJaegerTarsiConjecture.lean#L74-L78` | Paper | Alon–Jaeger–Tarsi 素域情形 |
| 36 | ROW-2026-0383 | `alon_jaeger_tarsi_conjecture.variants.f5` | `FormalConjectures/Paper/AlonJaegerTarsiConjecture.lean#L86-L89` | Paper | Alon–Jaeger–Tarsi F5 情形 |
| 37 | ROW-2026-0384 | `auslander_reiten.variants.commutative` | `FormalConjectures/Paper/AuslanderReiten.lean#L129-L133` | Paper | 交换 Noether 环 Auslander–Reiten 猜想 |
| 38 | ROW-2026-0385 | `auslander_reiten.variants.local_free` | `FormalConjectures/Paper/AuslanderReiten.lean#L140-L144` | Paper | 局部环 Auslander–Reiten 猜想 |
| 39 | ROW-2026-0386 | `barany_larman_colored_tverberg_conjecture` | `FormalConjectures/Paper/BaranyLarmanColoredTverbergConjecture.lean#L65-L68` | Paper | Bárány–Larman 彩色 Tverberg 猜想 |
| 40 | ROW-2026-0387 | `HasGδSingletons.lindelof_card` | `FormalConjectures/Paper/CardinalityLindelof.lean#L46-L49` | Paper | Lindelöf Tychonoff 空间基数 |
| 41 | ROW-2026-0388 | `problem_10_8` | `FormalConjectures/Books/BugeaudDistributionModuloOne/Problem10_8.lean#L48-L51` | Books | p-adic Littlewood 猜想 |
| 42 | ROW-2026-0389 | `problem_2` | `FormalConjectures/Books/OpenProblemsInTopologyII/Chapter10.lean#L46-L49` | Books | 紧 Hausdorff 序列空间阶一致界 |
| 43 | ROW-2026-0390 | `problem_330` | `FormalConjectures/Books/OpenProblemsInTopologyII/Chapter10.lean#L55-L58` | Books | 序列空间阶超过 2 |
| 44 | ROW-2026-0391 | `kourovka_10_60` | `FormalConjectures/Kourovka/10_60.lean#L42-L46` | Kourovka | Kourovka 10.60 — 正则自同构群中心 |
| 45 | ROW-2026-0392 | `kourovka_10_60.variants.p_group` | `FormalConjectures/Kourovka/10_60.lean#L50-L54` | Kourovka | Kourovka 10.60 — p-群情形 |
| 46 | ROW-2026-0393 | `kourovka_10_77a` | `FormalConjectures/Kourovka/10_77a.lean#L41-L45` | Kourovka | Kourovka 10.77a — 局部有限性 |
| 47 | ROW-2026-0394 | `green_100.variants.higman_isSofic` | `FormalConjectures/GreensOpenProblems/100.lean#L207-L208` | GreensOpenProblems | Higman 群 sofic 性 |
| 48 | ROW-2026-0395 | `green_100.variants.higman_isHyperlinear` | `FormalConjectures/GreensOpenProblems/100.lean#L215-L216` | GreensOpenProblems | Higman 群 hyperlinear 性 |
| 49 | ROW-2026-0396 | `mathoverflow_17560` | `FormalConjectures/Mathoverflow/17560.lean#L34-L36` | Mathoverflow | 2^x 与 3^x 整性 |
| 50 | ROW-2026-0397 | `mathoverflow_210811` | `FormalConjectures/Mathoverflow/210811.lean#L123-L126` | Mathoverflow | 最小 ε-tough 图度数 |
