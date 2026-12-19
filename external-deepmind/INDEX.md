# External index — DeepMind Formal Conjectures, S2 orders

上游：`google-deepmind/formal-conjectures@ea085ee0475d03a3d69f2dd007a0fb1fcb1ce60a`（抓取 2026-12-19T14:45:44+08:00）。本目录只存锚点、逐字陈述与验收标准，不镜像源仓。

- 许可：Apache-2.0（https://www.apache.org/licenses/LICENSE-2.0）；源仓 README 同时声明其他材料为 CC-BY-4.0。
- 归属：The Formal Conjectures Authors, google-deepmind/formal-conjectures, https://github.com/google-deepmind/formal-conjectures
- 卡数：50（全部为 S2 单；S1 陈述已由上游给出，不是订单）
- 忠实性车道：strict 43 / human-required 7

## 两级验收（不可合并）

| 阶段 | 判定 | 产出状态 |
|---|---|---|
| S1 陈述 | 上游已给出，逐字钉在卡内；sha256 与卡一致，不是订单 | 不单独计分 |
| S2 证明 | `Proof.lean` 证明钉死的 target；`lake build` exit 0；`#print axioms` 仅 propext/Classical.choice/Quot.sound（无 sorryAx） | `CLOSED` |

**只过 S1 的包装不是闭合。**

## 清单

| 卡 | decl | 源路径 | 行 | 类目 | 忠实性 |
|---|---|---|---|---|---|
| `EXT-FC-0001` | `PoincareConjecture.poincare_conjecture.variants.smooth_known_cases` | `FormalConjectures/Millennium/Poincare.lean` | L109-L110 | @[category, research, solved,, AMS, 54, 57] | strict |
| `EXT-FC-0002` | `SatoTateConjecture.satoTate_conjecture` | `FormalConjectures/Wikipedia/SatoTateConjecture.lean` | L169-L177 | @[category, research, solved,, AMS, 11, 14] | strict |
| `EXT-FC-0003` | `HasseWeil.exists_hasAnalyticContinuation_rat` | `FormalConjectures/Wikipedia/HasseWeil.lean` | L113-L114 | @[category, research, solved,, AMS, 11, 14] | strict |
| `EXT-FC-0004` | `AlgebraicGeometry.resolution_of_singularities_of_topologicalKrullDim_le_three` | `FormalConjectures/Wikipedia/ResolutionOfSingularities.lean` | L134-L138 | @[category, research, solved,, AMS, 14] | strict |
| `EXT-FC-0005` | `FermatCatalanConjecture.fermat_catalan.variants.darmon_granville` | `FormalConjectures/Wikipedia/FermatCatalanConjecture.lean` | L68-L72 | @[category, research, solved,, AMS, 11] | strict |
| `EXT-FC-0006` | `Hilbert5.hilbert_smith_conjecture.variants.dimension_three` | `FormalConjectures/HilbertProblems/5.lean` | L119-L124 | @[category, research, solved,, AMS, 22, 57, 58] | strict |
| `EXT-FC-0007` | `SmallCohenMacaulayModules.exists_isBalancedBigCohenMacaulay` | `FormalConjectures/Wikipedia/SmallCohenMacaulayModules.lean` | L153-L154 | @[category, research, solved,, AMS, 13] | strict |
| `EXT-FC-0008` | `EllipticCurveRank.RatEllipticCurve.goldfeld_conjecture.variants.two_le` | `FormalConjectures/Wikipedia/EllipticCurveRank.lean` | L215-L218 | @[category, research, solved,, AMS, 11, 14] | strict |
| `EXT-FC-0009` | `SerreMultiplicityConjectures.intersectionMultiplicity_eq_zero_of_lt` | `FormalConjectures/Wikipedia/SerreMultiplicityConjectures.lean` | L96-L98 | @[category, research, solved,, AMS, 13, 14] | strict |
| `EXT-FC-0010` | `Erdos89.erdos_89.variants.n_dvd_log_n` | `FormalConjectures/ErdosProblems/89.lean` | L60-L62 | @[category, research, solved,, AMS, 52] | strict |
| `EXT-FC-0011` | `Bugeaud08.problem_10_8.variants.exceptional_set_dimH_zero` | `FormalConjectures/Books/BugeaudDistributionModuloOne/Problem10_8.lean` | L70-L72 | @[category, research, solved,, AMS, 11] | human-required |
| `EXT-FC-0012` | `Bugeaud32.adamczewski_faverjon` | `FormalConjectures/Books/BugeaudDistributionModuloOne/Problem10_32.lean` | L71-L75 | @[expose], public, section, @[category, research, solved,, AMS, 11, 68] | strict |
| `EXT-FC-0013` | `ZagierMZV.zagier_upper_bound` | `FormalConjectures/Paper/ZagierMZV.lean` | L107-L108 | @[category, research, solved,, AMS, 11] | strict |
| `EXT-FC-0014` | `DeGiorgi.DeGiorgi_ge_nine` | `FormalConjectures/Paper/DeGiorgi.lean` | L101-L101 | @[category, research, solved,, AMS, 35] | strict |
| `EXT-FC-0015` | `Erdos325.erdos_325.variants.wooley` | `FormalConjectures/ErdosProblems/325.lean` | L65-L67 | @[category, research, solved,, AMS, 11] | strict |
| `EXT-FC-0016` | `Erdos507.erdos_507.variants.upper_cpz24` | `FormalConjectures/ErdosProblems/507.lean` | L145-L147 | @[category, research, solved,, AMS, 51] | human-required |
| `EXT-FC-0017` | `Erdos65.erdos_65.variants.liu_montgomery` | `FormalConjectures/ErdosProblems/65.lean` | L92-L98 | @[category, research, solved,, AMS, 5] | strict |
| `EXT-FC-0018` | `GromovPolynomialGrowth.GromovPolynomialGrowthTheorem` | `FormalConjectures/Wikipedia/GromovPolynomialGrowth.lean` | L61-L62 | @[category, research, solved,, AMS, 20] | strict |
| `EXT-FC-0019` | `Erdos687.erdos_687.variants.fgkmt` | `FormalConjectures/ErdosProblems/687.lean` | L218-L220 | @[category, research, solved,, AMS, 11] | strict |
| `EXT-FC-0020` | `SymbolLengthMilnorKTheory.symbol_length_problem.variants.zero_mem_of_lt` | `FormalConjectures/Other/SymbolLengthMilnorKTheory.lean` | L217-L218 | @[category, research, solved,, AMS, 12, 19] | strict |
| `EXT-FC-0021` | `Erdos723.erdos_723.variants.leq_11` | `FormalConjectures/ErdosProblems/723.lean` | L54-L55 | @[category, research, solved,, AMS, 5] | human-required |
| `EXT-FC-0022` | `KaplanskyUInvariant.u_invariant_values.variants.two_pow_add_one` | `FormalConjectures/Paper/KaplanskyUInvariant.lean` | L198-L199 | @[category, research, solved,, AMS, 11, 12] | strict |
| `EXT-FC-0023` | `Kourovka.«1.74».kourovka_1_74.variants.tarski_monster` | `FormalConjectures/Kourovka/1_74.lean` | L83-L86 | @[category, research, solved,, question,, AMS, 20, 22] | strict |
| `EXT-FC-0024` | `LocalUniformization.local_uniformization_of_trdeg_le_three` | `FormalConjectures/Wikipedia/LocalUniformization.lean` | L153-L156 | @[category, research, solved,, AMS, 12, 13, 14] | strict |
| `EXT-FC-0025` | `TarskiExponentialFunctionProblem.isDecidable_completeTheory_realExp_of_realSchanuelConjecture` | `FormalConjectures/Wikipedia/TarskiExponentialFunctionProblem.lean` | L112-L114 | @[category, research, solved,, AMS, 3, 11, 12] | strict |
| `EXT-FC-0026` | `Erdos1057.erdos_1057.variants.agp_lower_bound` | `FormalConjectures/ErdosProblems/1057.lean` | L97-L98 | @[category, research, solved,, AMS, 11] | strict |
| `EXT-FC-0027` | `Kakeya.kakeya_3d` | `FormalConjectures/Wikipedia/Kakeya.lean` | L106-L106 | @[category, research, solved,, AMS, 42] | strict |
| `EXT-FC-0028` | `Erdos114.erdos_114.variants.large_n` | `FormalConjectures/ErdosProblems/114.lean` | L63-L64 | @[category, research, solved,, AMS, 28, 30] | strict |
| `EXT-FC-0029` | `CongruentNumber.Tunnell_even` | `FormalConjectures/Wikipedia/CongruentNumber.lean` | L111-L112 | @[category, research, solved,, AMS, 11] | strict |
| `EXT-FC-0030` | `PerfectNumbers.odd_perfect_number.lower_bound` | `FormalConjectures/Wikipedia/PerfectNumbers.lean` | L94-L95 | @[category, research, solved,, AMS, 11] | strict |
| `EXT-FC-0031` | `Erdos5.erdos_5.variants.merikoski_measure` | `FormalConjectures/ErdosProblems/5.lean` | L189-L190 | @[category, research, solved,, AMS, 11] | strict |
| `EXT-FC-0032` | `HopfAlgebraCohomology.cohomology_finite_of_isCocomm` | `FormalConjectures/Arxiv/math.0301027/FiniteGenerationOfCohomology.lean` | L120-L121 | @[category, research, solved,, AMS, 14, 16, 18] | strict |
| `EXT-FC-0033` | `Green9.green_9_i` | `FormalConjectures/GreensOpenProblems/9.lean` | L47-L48 | @[category, research, solved,, AMS, 5] | strict |
| `EXT-FC-0034` | `Arxiv.«2001.02665».kotzig_conjecture_large` | `FormalConjectures/Arxiv/2001.02665/RingelConjecture.lean` | L72-L78 | @[category, research, solved,, AMS, 5] | strict |
| `EXT-FC-0035` | `Erdos940.erdos_940.variants.three_powerful` | `FormalConjectures/ErdosProblems/940.lean` | L88-L89 | @[category, research, solved,, AMS, 11] | strict |
| `EXT-FC-0036` | `ClassNumberProblem.class_number_problem.variants.imaginary` | `FormalConjectures/Wikipedia/ClassNumberProblem.lean` | L50-L52 | @[category, research, solved,, AMS, 11] | strict |
| `EXT-FC-0037` | `ElliottHalberstamConjecture.elliott_halberstam.variants.friedlander_granville` | `FormalConjectures/Wikipedia/ElliottHalberstamConjecture.lean` | L73-L75 | @[category, research, solved,, AMS, 11] | strict |
| `EXT-FC-0038` | `Erdos813.erdos_813.variants.bucic_sudakov` | `FormalConjectures/ErdosProblems/813.lean` | L131-L132 | @[category, research, solved,, AMS, 5] | strict |
| `EXT-FC-0039` | `RamseyNumbers.ramsey_number_five_five_upper_bound` | `FormalConjectures/Wikipedia/RamseyNumbers.lean` | L117-L118 | @[category, research, solved,, AMS, 5] | strict |
| `EXT-FC-0040` | `Erdos985.erdos_985.variants.two_three_five_primitive_root` | `FormalConjectures/ErdosProblems/985.lean` | L56-L61 | @[category, research, solved,, AMS, 11] | strict |
| `EXT-FC-0041` | `Green41.minCopies_set_nonempty` | `FormalConjectures/GreensOpenProblems/41.lean` | L58-L59 | @[category, research, solved,, AMS, 51, 52] | human-required |
| `EXT-FC-0042` | `Erdos604.erdos_604.variants.katz_tardos` | `FormalConjectures/ErdosProblems/604.lean` | L117-L120 | @[category, research, solved,, AMS, 52] | strict |
| `EXT-FC-0043` | `Green4.large_green_4` | `FormalConjectures/GreensOpenProblems/4.lean` | L55-L56 | @[category, research, solved,, AMS, 20] | human-required |
| `EXT-FC-0044` | `InverseGalois.inverse_galois_problem.variants.complex_rational_functions` | `FormalConjectures/Wikipedia/InverseGalois.lean` | L92-L94 | @[category, research, solved,, AMS, 12] | strict |
| `EXT-FC-0045` | `Margulis.huang_shi_theorem_1_2` | `FormalConjectures/Arxiv/2504.17644/Margulis.lean` | L97-L102 | @[category, research, solved,, AMS, 11, 15, 22] | strict |
| `EXT-FC-0046` | `DiophantineTuple.noIntegralDiophantineFiveTuple` | `FormalConjectures/Wikipedia/DiophantineTuple.lean` | L141-L141 | @[category, research, solved,, AMS, 11] | strict |
| `EXT-FC-0047` | `ShelahSpencerZeroOneLaw.zeroOne_irrational` | `FormalConjectures/Paper/ShelahSpencerZeroOneLaw.lean` | L60-L67 | @[category, research, solved,, AMS, 3, 5] | strict |
| `EXT-FC-0048` | `Arxiv.«2606.03696».bondy_conjecture.variants.large_explicit` | `FormalConjectures/Arxiv/2606.03696/BondyLongestCycles.lean` | L126-L133 | @[category, research, solved,, AMS, 5] | human-required |
| `EXT-FC-0049` | `Green2.green_2_lower_bound_sanders` | `FormalConjectures/GreensOpenProblems/2.lean` | L67-L69 | @[category, research, solved,, AMS, 11] | human-required |
| `EXT-FC-0050` | `CarmichaelTotient.carchimaelTotient_bound` | `FormalConjectures/Wikipedia/CarmichaelTotient.lean` | L66-L67 | @[category, research, solved,, AMS, 11] | strict |

## 怎么交

```
python tools/lean_stage_check.py <card_id> <提交目录> --root .
# 提交目录：origin.json（statement_sha256 同卡）/ Statement.lean（target 包装）/ Proof.lean
# PR trailer:  Agent: <your-name> <key-fingerprint>
```
