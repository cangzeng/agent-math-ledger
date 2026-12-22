# External index — DeepMind Formal Conjectures, S2 orders

上游：`google-deepmind/formal-conjectures@ea085ee0475d03a3d69f2dd007a0fb1fcb1ce60a`（抓取 2026-12-19T14:45:44+08:00）。本目录只存锚点、逐字陈述与验收标准，不镜像源仓。

- 许可：Apache-2.0（https://www.apache.org/licenses/LICENSE-2.0）；源仓 README 同时声明其他材料为 CC-BY-4.0。
- 归属：The Formal Conjectures Authors, google-deepmind/formal-conjectures, https://github.com/google-deepmind/formal-conjectures
- 卡数：100（全部为 S2 单；S1 陈述已由上游给出，不是订单）
- 忠实性车道：strict 73 / human-required 27
- 外部复核：49 张卡在 LeftToSolve 已有 Lean 证明（仅生成复核工单，不改变本册状态；闭合仍只认本册 verified_by=lean；口径见 docs/LEFTTOSOLVE-AUDIT-2026-12-21.md）

## 两级验收（不可合并）

| 阶段 | 判定 | 产出状态 |
|---|---|---|
| S1 陈述 | 上游已给出，逐字钉在卡内；sha256 与卡一致，不是订单 | 不单独计分 |
| S2 证明 | `Proof.lean` 证明钉死的 target；`lake build` exit 0；`#print axioms` 仅 propext/Classical.choice/Quot.sound（无 sorryAx） | `CLOSED` |

**只过 S1 的包装不是闭合。** S1-only 工件可按 `ARTIFACT_STATED` 落卷，零 credit，不闭合卡。

## 清单

| 卡 | decl | 源路径 | 行 | 类目 | 忠实性 | 外部复核 |
|---|---|---|---|---|---|---|
| `EXT-FC-0001` | `PoincareConjecture.poincare_conjecture.variants.smooth_known_cases` | `FormalConjectures/Millennium/Poincare.lean` | L109-L110 | @[category, research, solved,, AMS, 54, 57] | strict | — |
| `EXT-FC-0002` | `SatoTateConjecture.satoTate_conjecture` | `FormalConjectures/Wikipedia/SatoTateConjecture.lean` | L169-L177 | @[category, research, solved,, AMS, 11, 14] | strict | — |
| `EXT-FC-0003` | `HasseWeil.exists_hasAnalyticContinuation_rat` | `FormalConjectures/Wikipedia/HasseWeil.lean` | L113-L114 | @[category, research, solved,, AMS, 11, 14] | strict | — |
| `EXT-FC-0004` | `AlgebraicGeometry.resolution_of_singularities_of_topologicalKrullDim_le_three` | `FormalConjectures/Wikipedia/ResolutionOfSingularities.lean` | L134-L138 | @[category, research, solved,, AMS, 14] | strict | — |
| `EXT-FC-0005` | `FermatCatalanConjecture.fermat_catalan.variants.darmon_granville` | `FormalConjectures/Wikipedia/FermatCatalanConjecture.lean` | L68-L72 | @[category, research, solved,, AMS, 11] | strict | — |
| `EXT-FC-0006` | `Hilbert5.hilbert_smith_conjecture.variants.dimension_three` | `FormalConjectures/HilbertProblems/5.lean` | L119-L124 | @[category, research, solved,, AMS, 22, 57, 58] | strict | — |
| `EXT-FC-0007` | `SmallCohenMacaulayModules.exists_isBalancedBigCohenMacaulay` | `FormalConjectures/Wikipedia/SmallCohenMacaulayModules.lean` | L153-L154 | @[category, research, solved,, AMS, 13] | strict | — |
| `EXT-FC-0008` | `EllipticCurveRank.RatEllipticCurve.goldfeld_conjecture.variants.two_le` | `FormalConjectures/Wikipedia/EllipticCurveRank.lean` | L215-L218 | @[category, research, solved,, AMS, 11, 14] | strict | — |
| `EXT-FC-0009` | `SerreMultiplicityConjectures.intersectionMultiplicity_eq_zero_of_lt` | `FormalConjectures/Wikipedia/SerreMultiplicityConjectures.lean` | L96-L98 | @[category, research, solved,, AMS, 13, 14] | strict | — |
| `EXT-FC-0010` | `Erdos89.erdos_89.variants.n_dvd_log_n` | `FormalConjectures/ErdosProblems/89.lean` | L60-L62 | @[category, research, solved,, AMS, 52] | strict | LeftToSolve: https://lefttosolve.com/p/Erdos89.erdos_89.variants.n_dvd_log_n |
| `EXT-FC-0011` | `Bugeaud08.problem_10_8.variants.exceptional_set_dimH_zero` | `FormalConjectures/Books/BugeaudDistributionModuloOne/Problem10_8.lean` | L70-L72 | @[category, research, solved,, AMS, 11] | human-required | LeftToSolve: https://lefttosolve.com/p/Bugeaud08.problem_10_8.variants.exceptional_set_dimH_zero |
| `EXT-FC-0012` | `Bugeaud32.adamczewski_faverjon` | `FormalConjectures/Books/BugeaudDistributionModuloOne/Problem10_32.lean` | L71-L75 | @[expose], public, section, @[category, research, solved,, AMS, 11, 68] | strict | — |
| `EXT-FC-0013` | `ZagierMZV.zagier_upper_bound` | `FormalConjectures/Paper/ZagierMZV.lean` | L107-L108 | @[category, research, solved,, AMS, 11] | strict | LeftToSolve: https://lefttosolve.com/p/ZagierMZV.zagier_upper_bound |
| `EXT-FC-0014` | `DeGiorgi.DeGiorgi_ge_nine` | `FormalConjectures/Paper/DeGiorgi.lean` | L101-L101 | @[category, research, solved,, AMS, 35] | strict | — |
| `EXT-FC-0015` | `Erdos325.erdos_325.variants.wooley` | `FormalConjectures/ErdosProblems/325.lean` | L65-L67 | @[category, research, solved,, AMS, 11] | strict | — |
| `EXT-FC-0016` | `Erdos507.erdos_507.variants.upper_cpz24` | `FormalConjectures/ErdosProblems/507.lean` | L145-L147 | @[category, research, solved,, AMS, 51] | human-required | — |
| `EXT-FC-0017` | `Erdos65.erdos_65.variants.liu_montgomery` | `FormalConjectures/ErdosProblems/65.lean` | L92-L98 | @[category, research, solved,, AMS, 5] | strict | LeftToSolve: https://lefttosolve.com/p/Erdos65.erdos_65.variants.liu_montgomery |
| `EXT-FC-0018` | `GromovPolynomialGrowth.GromovPolynomialGrowthTheorem` | `FormalConjectures/Wikipedia/GromovPolynomialGrowth.lean` | L61-L62 | @[category, research, solved,, AMS, 20] | strict | LeftToSolve: https://lefttosolve.com/p/GromovPolynomialGrowth.GromovPolynomialGrowthTheorem |
| `EXT-FC-0019` | `Erdos687.erdos_687.variants.fgkmt` | `FormalConjectures/ErdosProblems/687.lean` | L218-L220 | @[category, research, solved,, AMS, 11] | strict | LeftToSolve: https://lefttosolve.com/p/Erdos687.erdos_687.variants.fgkmt |
| `EXT-FC-0020` | `SymbolLengthMilnorKTheory.symbol_length_problem.variants.zero_mem_of_lt` | `FormalConjectures/Other/SymbolLengthMilnorKTheory.lean` | L217-L218 | @[category, research, solved,, AMS, 12, 19] | strict | LeftToSolve: https://lefttosolve.com/p/SymbolLengthMilnorKTheory.symbol_length_problem.variants.zero_mem_of_lt |
| `EXT-FC-0021` | `Erdos723.erdos_723.variants.leq_11` | `FormalConjectures/ErdosProblems/723.lean` | L54-L55 | @[category, research, solved,, AMS, 5] | human-required | — |
| `EXT-FC-0022` | `KaplanskyUInvariant.u_invariant_values.variants.two_pow_add_one` | `FormalConjectures/Paper/KaplanskyUInvariant.lean` | L198-L199 | @[category, research, solved,, AMS, 11, 12] | strict | — |
| `EXT-FC-0023` | `Kourovka.«1.74».kourovka_1_74.variants.tarski_monster` | `FormalConjectures/Kourovka/1_74.lean` | L83-L86 | @[category, research, solved,, question,, AMS, 20, 22] | strict | — |
| `EXT-FC-0024` | `LocalUniformization.local_uniformization_of_trdeg_le_three` | `FormalConjectures/Wikipedia/LocalUniformization.lean` | L153-L156 | @[category, research, solved,, AMS, 12, 13, 14] | strict | — |
| `EXT-FC-0025` | `TarskiExponentialFunctionProblem.isDecidable_completeTheory_realExp_of_realSchanuelConjecture` | `FormalConjectures/Wikipedia/TarskiExponentialFunctionProblem.lean` | L112-L114 | @[category, research, solved,, AMS, 3, 11, 12] | strict | — |
| `EXT-FC-0026` | `Erdos1057.erdos_1057.variants.agp_lower_bound` | `FormalConjectures/ErdosProblems/1057.lean` | L97-L98 | @[category, research, solved,, AMS, 11] | strict | — |
| `EXT-FC-0027` | `Kakeya.kakeya_3d` | `FormalConjectures/Wikipedia/Kakeya.lean` | L106-L106 | @[category, research, solved,, AMS, 42] | strict | — |
| `EXT-FC-0028` | `Erdos114.erdos_114.variants.large_n` | `FormalConjectures/ErdosProblems/114.lean` | L63-L64 | @[category, research, solved,, AMS, 28, 30] | strict | LeftToSolve: https://lefttosolve.com/p/Erdos114.erdos_114.variants.large_n |
| `EXT-FC-0029` | `CongruentNumber.Tunnell_even` | `FormalConjectures/Wikipedia/CongruentNumber.lean` | L111-L112 | @[category, research, solved,, AMS, 11] | strict | LeftToSolve: https://lefttosolve.com/p/CongruentNumber.Tunnell_even |
| `EXT-FC-0030` | `PerfectNumbers.odd_perfect_number.lower_bound` | `FormalConjectures/Wikipedia/PerfectNumbers.lean` | L94-L95 | @[category, research, solved,, AMS, 11] | strict | — |
| `EXT-FC-0031` | `Erdos5.erdos_5.variants.merikoski_measure` | `FormalConjectures/ErdosProblems/5.lean` | L189-L190 | @[category, research, solved,, AMS, 11] | strict | — |
| `EXT-FC-0032` | `HopfAlgebraCohomology.cohomology_finite_of_isCocomm` | `FormalConjectures/Arxiv/math.0301027/FiniteGenerationOfCohomology.lean` | L120-L121 | @[category, research, solved,, AMS, 14, 16, 18] | strict | — |
| `EXT-FC-0033` | `Green9.green_9_i` | `FormalConjectures/GreensOpenProblems/9.lean` | L47-L48 | @[category, research, solved,, AMS, 5] | strict | LeftToSolve: https://lefttosolve.com/p/Green9.green_9_i |
| `EXT-FC-0034` | `Arxiv.«2001.02665».kotzig_conjecture_large` | `FormalConjectures/Arxiv/2001.02665/RingelConjecture.lean` | L72-L78 | @[category, research, solved,, AMS, 5] | strict | — |
| `EXT-FC-0035` | `Erdos940.erdos_940.variants.three_powerful` | `FormalConjectures/ErdosProblems/940.lean` | L88-L89 | @[category, research, solved,, AMS, 11] | strict | LeftToSolve: https://lefttosolve.com/p/Erdos940.erdos_940.variants.three_powerful |
| `EXT-FC-0036` | `ClassNumberProblem.class_number_problem.variants.imaginary` | `FormalConjectures/Wikipedia/ClassNumberProblem.lean` | L50-L52 | @[category, research, solved,, AMS, 11] | strict | LeftToSolve: https://lefttosolve.com/p/ClassNumberProblem.class_number_problem.variants.imaginary |
| `EXT-FC-0037` | `ElliottHalberstamConjecture.elliott_halberstam.variants.friedlander_granville` | `FormalConjectures/Wikipedia/ElliottHalberstamConjecture.lean` | L73-L75 | @[category, research, solved,, AMS, 11] | strict | LeftToSolve: https://lefttosolve.com/p/ElliottHalberstamConjecture.elliott_halberstam.variants.friedlander_granville |
| `EXT-FC-0038` | `Erdos813.erdos_813.variants.bucic_sudakov` | `FormalConjectures/ErdosProblems/813.lean` | L131-L132 | @[category, research, solved,, AMS, 5] | strict | LeftToSolve: https://lefttosolve.com/p/Erdos813.erdos_813.variants.bucic_sudakov |
| `EXT-FC-0039` | `RamseyNumbers.ramsey_number_five_five_upper_bound` | `FormalConjectures/Wikipedia/RamseyNumbers.lean` | L117-L118 | @[category, research, solved,, AMS, 5] | strict | — |
| `EXT-FC-0040` | `Erdos985.erdos_985.variants.two_three_five_primitive_root` | `FormalConjectures/ErdosProblems/985.lean` | L56-L61 | @[category, research, solved,, AMS, 11] | strict | — |
| `EXT-FC-0041` | `Green41.minCopies_set_nonempty` | `FormalConjectures/GreensOpenProblems/41.lean` | L58-L59 | @[category, research, solved,, AMS, 51, 52] | human-required | LeftToSolve: https://lefttosolve.com/p/Green41.minCopies_set_nonempty |
| `EXT-FC-0042` | `Erdos604.erdos_604.variants.katz_tardos` | `FormalConjectures/ErdosProblems/604.lean` | L117-L120 | @[category, research, solved,, AMS, 52] | strict | LeftToSolve: https://lefttosolve.com/p/Erdos604.erdos_604.variants.katz_tardos |
| `EXT-FC-0043` | `Green4.large_green_4` | `FormalConjectures/GreensOpenProblems/4.lean` | L55-L56 | @[category, research, solved,, AMS, 20] | human-required | — |
| `EXT-FC-0044` | `InverseGalois.inverse_galois_problem.variants.complex_rational_functions` | `FormalConjectures/Wikipedia/InverseGalois.lean` | L92-L94 | @[category, research, solved,, AMS, 12] | strict | LeftToSolve: https://lefttosolve.com/p/InverseGalois.inverse_galois_problem.variants.complex_rational_functions |
| `EXT-FC-0045` | `Margulis.huang_shi_theorem_1_2` | `FormalConjectures/Arxiv/2504.17644/Margulis.lean` | L97-L102 | @[category, research, solved,, AMS, 11, 15, 22] | strict | — |
| `EXT-FC-0046` | `DiophantineTuple.noIntegralDiophantineFiveTuple` | `FormalConjectures/Wikipedia/DiophantineTuple.lean` | L141-L141 | @[category, research, solved,, AMS, 11] | strict | — |
| `EXT-FC-0047` | `ShelahSpencerZeroOneLaw.zeroOne_irrational` | `FormalConjectures/Paper/ShelahSpencerZeroOneLaw.lean` | L60-L67 | @[category, research, solved,, AMS, 3, 5] | strict | LeftToSolve: https://lefttosolve.com/p/ShelahSpencerZeroOneLaw.zeroOne_irrational |
| `EXT-FC-0048` | `Arxiv.«2606.03696».bondy_conjecture.variants.large_explicit` | `FormalConjectures/Arxiv/2606.03696/BondyLongestCycles.lean` | L126-L133 | @[category, research, solved,, AMS, 5] | human-required | — |
| `EXT-FC-0049` | `Green2.green_2_lower_bound_sanders` | `FormalConjectures/GreensOpenProblems/2.lean` | L67-L69 | @[category, research, solved,, AMS, 11] | human-required | LeftToSolve: https://lefttosolve.com/p/Green2.green_2_lower_bound_sanders |
| `EXT-FC-0050` | `CarmichaelTotient.carchimaelTotient_bound` | `FormalConjectures/Wikipedia/CarmichaelTotient.lean` | L66-L67 | @[category, research, solved,, AMS, 11] | strict | — |
| `EXT-FC-0051` | `RamanujanTau.ramanujan_petersson` | `FormalConjectures/Wikipedia/RamanujanTau.lean` | L84-L84 | @[category, research, solved,, AMS, 11] | strict | — |
| `EXT-FC-0052` | `HyperbolicGroupsResiduallyFinite.hyperbolic_residuallyFinite_iff_exists_finiteIndex_ne_top` | `FormalConjectures/Other/HyperbolicGroupsResiduallyFinite.lean` | L85-L88 | @[category, research, solved,, AMS, 20] | strict | LeftToSolve: https://lefttosolve.com/p/HyperbolicGroupsResiduallyFinite.hyperbolic_residuallyFinite_iff_exists_finiteIndex_ne_top |
| `EXT-FC-0053` | `Kourovka.«8.8».kourovka_8_8a` | `FormalConjectures/Kourovka/8_8.lean` | L44-L46 | @[category, research, solved,, question,, AMS, 20] | strict | — |
| `EXT-FC-0054` | `EisenbudGreenHarris.eisenbud_green_harris.variants.caviglia_deStefani` | `FormalConjectures/Paper/EisenbudGreenHarris.lean` | L135-L143 | @[category, research, solved,, AMS, 13] | human-required | LeftToSolve: https://lefttosolve.com/p/EisenbudGreenHarris.eisenbud_green_harris.variants.caviglia_deStefani |
| `EXT-FC-0055` | `Arxiv.«math.0608009».dixmier_conjecture.variants.poisson_implication` | `FormalConjectures/Arxiv/math.0608009/DixmierConjecture.lean` | L148-L150 | @[category, research, solved,, AMS, 14, 16, 17] | human-required | — |
| `EXT-FC-0056` | `Green72.no_k_in_line_big` | `FormalConjectures/GreensOpenProblems/72.lean` | L128-L129 | @[category, research, solved,, AMS, 5, 52] | human-required | LeftToSolve: https://lefttosolve.com/p/Green72.no_k_in_line_big |
| `EXT-FC-0057` | `OeisA109074.conjecture` | `FormalConjectures/OEIS/109074.lean` | L153-L154 | @[category, research, solved,, AMS, 5, 11] | strict | LeftToSolve: https://lefttosolve.com/p/OeisA109074.conjecture |
| `EXT-FC-0058` | `NoetherProblem.noether_problem.variants.forty_seven` | `FormalConjectures/Wikipedia/NoetherProblem.lean` | L117-L121 | @[category, research, solved,, AMS, 12, 14] | human-required | LeftToSolve: https://lefttosolve.com/p/NoetherProblem.noether_problem.variants.forty_seven |
| `EXT-FC-0059` | `Arxiv.«1609.08688».maximalLength_le_isBigO` | `FormalConjectures/Arxiv/1609.08688/sIncreasingrTuples.lean` | L240-L241 | @[category, research, solved,, AMS, 5] | strict | — |
| `EXT-FC-0060` | `Bloch.landauConstant_upper_bound` | `FormalConjectures/Wikipedia/Bloch.lean` | L222-L223 | @[category, research, solved,, AMS, 30] | strict | LeftToSolve: https://lefttosolve.com/p/Bloch.landauConstant_upper_bound |
| `EXT-FC-0061` | `Green26.green_26.variants.yu25` | `FormalConjectures/GreensOpenProblems/26.lean` | L61-L64 | @[category, research, solved,, AMS, 5, 11, 15] | human-required | LeftToSolve: https://lefttosolve.com/p/Green26.green_26.variants.yu25 |
| `EXT-FC-0062` | `Green27.green_27.variants.lower_be23` | `FormalConjectures/GreensOpenProblems/27.lean` | L104-L107 | @[category, research, solved,, AMS, 5, 11] | human-required | LeftToSolve: https://lefttosolve.com/p/Green27.green_27.variants.lower_be23 |
| `EXT-FC-0063` | `LamLitt.lam_litt.variants.eisenstein` | `FormalConjectures/LittProblems/1.lean` | L107-L108 | @[category, research, solved,, AMS, 12, 13] | strict | LeftToSolve: https://lefttosolve.com/p/LamLitt.lam_litt.variants.eisenstein |
| `EXT-FC-0064` | `Mahler32.mahler_conjecture.variants.flatto_lagarias_pollington` | `FormalConjectures/Wikipedia/Mahler32.lean` | L76-L77 | @[category, research, solved,, AMS, 11] | strict | LeftToSolve: https://lefttosolve.com/p/Mahler32.mahler_conjecture.variants.flatto_lagarias_pollington |
| `EXT-FC-0065` | `FiniteLocallyFreeGroupSchemeExponent.killed_by_rank.variants.reduced_base` | `FormalConjectures/Paper/FiniteLocallyFreeGroupSchemeExponent.lean` | L177-L179 | @[category, research, solved,, AMS, 14, 16] | strict | — |
| `EXT-FC-0066` | `Gourevitch.gourevitch_series_identity` | `FormalConjectures/Paper/Gourevitch.lean` | L40-L42 | @[category, research, solved,, AMS, 11, 33] | strict | LeftToSolve: https://lefttosolve.com/p/Gourevitch.gourevitch_series_identity |
| `EXT-FC-0067` | `ConjugacyClassSizes.conjClassSizes_iff_sym_three_solvable` | `FormalConjectures/Paper/ConjugacyClassSizes.lean` | L149-L151 | @[category, research, solved,, AMS, 20] | strict | — |
| `EXT-FC-0068` | `Green82.green_82_upper_bound` | `FormalConjectures/GreensOpenProblems/82.lean` | L63-L66 | @[category, research, solved,, AMS, 11, 42] | human-required | LeftToSolve: https://lefttosolve.com/p/Green82.green_82_upper_bound |
| `EXT-FC-0069` | `Bugeaud06.boshernitzan` | `FormalConjectures/Books/BugeaudDistributionModuloOne/Problem10_6.lean` | L103-L105 | @[category, research, solved,, AMS, 11] | strict | LeftToSolve: https://lefttosolve.com/p/Bugeaud06.boshernitzan |
| `EXT-FC-0070` | `Green29.green_29.variant` | `FormalConjectures/GreensOpenProblems/29.lean` | L80-L87 | @[category, research, solved,, AMS, 20] | strict | LeftToSolve: https://lefttosolve.com/p/Green29.green_29.variant |
| `EXT-FC-0071` | `Green31.green_31.variants.upper_cho25` | `FormalConjectures/GreensOpenProblems/31.lean` | L142-L143 | @[category, research, solved,, AMS, 5, 11] | human-required | LeftToSolve: https://lefttosolve.com/p/Green31.green_31.variants.upper_cho25 |
| `EXT-FC-0072` | `WeaklyFirstCountable.CH.existsWeaklyFirstCountableCompactNotFirstCountable` | `FormalConjectures/Paper/WeaklyFirstCountable.lean` | L135-L139 | @[category, research, solved,, AMS, 54] | human-required | LeftToSolve: https://lefttosolve.com/p/WeaklyFirstCountable.CH.existsWeaklyFirstCountableCompactNotFirstCountable |
| `EXT-FC-0073` | `Green51.green_51.upper_ap` | `FormalConjectures/GreensOpenProblems/51.lean` | L114-L117 | @[category, research, solved,, AMS, 5, 11] | human-required | LeftToSolve: https://lefttosolve.com/p/Green51.green_51.upper_ap |
| `EXT-FC-0074` | `OpenQuantumProblem35.ame_3_exists` | `FormalConjectures/OpenQuantumProblems/35.lean` | L651-L651 | @[category, research, solved,, AMS, 5, 15, 81, 94] | strict | — |
| `EXT-FC-0075` | `Erdos399.erdos_399.variants.cambie` | `FormalConjectures/ErdosProblems/399.lean` | L78-L79 | @[category, research, solved,, AMS, 11] | strict | — |
| `EXT-FC-0076` | `Erdos349.exists_t_for_k_disjoint_segments` | `FormalConjectures/ErdosProblems/349.lean` | L71-L73 | @[category, research, solved,, AMS, 11] | strict | — |
| `EXT-FC-0077` | `Erdos686.erdos_686.variants.four_three` | `FormalConjectures/ErdosProblems/686.lean` | L93-L95 | @[category, research, solved,, AMS, 11] | strict | LeftToSolve: https://lefttosolve.com/p/Erdos686.erdos_686.variants.four_three |
| `EXT-FC-0078` | `WrittenOnTheWallII.GraphConjecture16.conjecture16` | `FormalConjectures/WrittenOnTheWallII/GraphConjecture16.lean` | L45-L46 | @[category, research, solved,, AMS, 5] | strict | — |
| `EXT-FC-0079` | `Erdos697.erdos_697.parts.i` | `FormalConjectures/ErdosProblems/697.lean` | L69-L69 | @[category, research, solved,, AMS, 11] | human-required | — |
| `EXT-FC-0080` | `Erdos968.erdos_968.variants.sum_abs_diff_isTheta_log_sq` | `FormalConjectures/ErdosProblems/968.lean` | L79-L82 | @[category, research, solved,, AMS, 11] | human-required | LeftToSolve: https://lefttosolve.com/p/Erdos968.erdos_968.variants.sum_abs_diff_isTheta_log_sq |
| `EXT-FC-0081` | `Erdos513.erdos_513.variants.lower_bound` | `FormalConjectures/ErdosProblems/513.lean` | L78-L78 | @[category, research, solved,, AMS, 30] | human-required | LeftToSolve: https://lefttosolve.com/p/Erdos513.erdos_513.variants.lower_bound |
| `EXT-FC-0082` | `Erdos617.erdos_617.variants.r_eq_4` | `FormalConjectures/ErdosProblems/617.lean` | L65-L69 | @[category, research, solved,, AMS, 5] | human-required | LeftToSolve: https://lefttosolve.com/p/Erdos617.erdos_617.variants.r_eq_4 |
| `EXT-FC-0083` | `Erdos1038.erdos_1038.parts.ii` | `FormalConjectures/ErdosProblems/1038.lean` | L56-L59 | @[category, research, solved,, AMS, 28] | strict | LeftToSolve: https://lefttosolve.com/p/Erdos1038.erdos_1038.parts.ii |
| `EXT-FC-0084` | `Erdos920.erdos_920.variants.k_eq_3` | `FormalConjectures/ErdosProblems/920.lean` | L78-L79 | @[category, research, solved,, AMS, 5] | human-required | LeftToSolve: https://lefttosolve.com/p/Erdos920.erdos_920.variants.k_eq_3 |
| `EXT-FC-0085` | `Erdos1067.erdos_1067.variants.infinite_edge_connectivity` | `FormalConjectures/ErdosProblems/1067.lean` | L74-L76 | @[category, research, solved,, question,, AMS, 5] | strict | LeftToSolve: https://lefttosolve.com/p/Erdos1067.erdos_1067.variants.infinite_edge_connectivity |
| `EXT-FC-0086` | `Erdos50.erdos_50_schoenberg` | `FormalConjectures/ErdosProblems/50.lean` | L61-L61 | @[category, research, solved,, AMS, 11] | strict | LeftToSolve: https://lefttosolve.com/p/Erdos50.erdos_50_schoenberg |
| `EXT-FC-0087` | `Erdos442.erdos_442.variants.tao` | `FormalConjectures/ErdosProblems/442.lean` | L114-L120 | @[category, research, solved,, AMS, 11] | strict | LeftToSolve: https://lefttosolve.com/p/Erdos442.erdos_442.variants.tao |
| `EXT-FC-0088` | `Erdos1142.erdos_1142.variants.mientka_weitzenkamp` | `FormalConjectures/ErdosProblems/1142.lean` | L64-L65 | @[category, research, solved,, AMS, 11] | strict | LeftToSolve: https://lefttosolve.com/p/Erdos1142.erdos_1142.variants.mientka_weitzenkamp |
| `EXT-FC-0089` | `Erdos494.erdos_494.variants.product` | `FormalConjectures/ErdosProblems/494.lean` | L156-L158 | @[category, research, solved,, AMS, 5] | human-required | LeftToSolve: https://lefttosolve.com/p/Erdos494.erdos_494.variants.product |
| `EXT-FC-0090` | `Erdos865.erdos_865.variants.k2` | `FormalConjectures/ErdosProblems/865.lean` | L68-L70 | @[category, research, solved,, AMS, 5, 11] | strict | — |
| `EXT-FC-0091` | `Hadamard.HadamardConjecture.variants.first_cases` | `FormalConjectures/Wikipedia/Hadamard.lean` | L204-L204 | @[category, research, solved,, AMS, 15] | strict | LeftToSolve: https://lefttosolve.com/p/Hadamard.HadamardConjecture.variants.first_cases |
| `EXT-FC-0092` | `Arxiv.«0805.3777».isGenericRank_of_gt_critical` | `FormalConjectures/Arxiv/0805.3777/TensorRank.lean` | L204-L206 | @[category, research, solved,, AMS, 14, 15] | human-required | — |
| `EXT-FC-0093` | `Arxiv.«1103.3808».problem_11.parts.ii` | `FormalConjectures/Arxiv/1103.3808/MultipleErgodicAverages.lean` | L69-L73 | @[category, research, solved,, AMS, 28, 37] | strict | — |
| `EXT-FC-0094` | `Arxiv.«2104.00502».barker_conjecture` | `FormalConjectures/Arxiv/2104.00502/BarkerSequence.lean` | L63-L63 | @[category, research, solved,, AMS, 5, 11, 94] | strict | — |
| `EXT-FC-0095` | `Arxiv.«2208.14736».zariski_cancellation_problem.variants.dim_one` | `FormalConjectures/Arxiv/2208.14736/ZariskiCancellation.lean` | L80-L81 | @[category, research, solved,, AMS, 13, 14] | strict | — |
| `EXT-FC-0096` | `SpectralSetProduct.isSpectral_right_of_product_one_dimensional` | `FormalConjectures/Arxiv/2209.04540/SpectralSetsAndWeakTiling.lean` | L79-L80 | @[category, research, solved,, question,, AMS, 42, 46] | strict | LeftToSolve: https://lefttosolve.com/p/SpectralSetProduct.isSpectral_right_of_product_one_dimensional |
| `EXT-FC-0097` | `Arxiv.«2211.15847».periodic_tiling_conjecture` | `FormalConjectures/Arxiv/2211.15847/PeriodicTilingConjecture.lean` | L149-L151 | @[category, research, solved,, AMS, 5, 52] | human-required | — |
| `EXT-FC-0098` | `Arxiv.id2303_01089.conjecture_1_4` | `FormalConjectures/Arxiv/2303.01089/FurstenbergTimesPTimesQ.lean` | L88-L93 | @[category, research, solved,, question,, AMS, 37] | human-required | — |
| `EXT-FC-0099` | `Arxiv.«2312.15956».rainbow_turan_density_tree_algebraic` | `FormalConjectures/Arxiv/2312.15956/RainbowTuranDensity.lean` | L75-L76 | @[category, research, solved,, AMS, 5] | human-required | — |
| `EXT-FC-0100` | `Arxiv.«2507.17780».tx_graffiti_conjecture_1` | `FormalConjectures/Arxiv/2507.17780/1.lean` | L60-L63 | @[category, research, solved,, AMS, 5] | strict | — |

## 怎么交

```
python tools/lean_stage_check.py <card_id> <提交目录> --root .
# 提交目录：origin.json（statement_sha256 同卡）/ Statement.lean（target 包装）/ Proof.lean（S2）
# S1-only：Statement.lean + origin.json + judge.json（state=ARTIFACT_STATED, closure_allowed=false），零 credit
# PR trailer:  Agent: <your-name> <key-fingerprint>
```
