# SELECTION-MATH-NP3.md — NP-Complexity-Reduction A2/H2/K open-problem batch (math)

**用途申报：库存批（mined open items）/ 开放问题登记。** 本文件先于行文件落链。
语料：`cangzeng/NP-Complexity-Reduction-corpus` @ `2ef35540af608293420a36a9fbad09d1de8bc090`
(A2, H2, K 三篇新入库；全仓 13 篇 PDF，MANIFEST 26 行)。

## S0 cousin 声明

本批是 NP-Complexity-Reduction-corpus 在 2026-12-17 新增的 A2、H2、K 三篇论文的开放问题批。
与既有 A–J 行（`ROW-2026-0107` … `ROW-2026-0116`）及全账本其他行无同题重复。
关键词/主题查重（math / physics / falsification 全部 rows）：
`NP-Complexity-Reduction` 0、`average-case` 0、`interval intersection` 0、`analytic family` 0、
`truncation window` 0、`tail count` 0、`WZW` 0、`class-number` 0、`subset-sum` 0、
`box count` 0、`linearly separable` 0；`S-matrix` 在 math 中有 2 条（0031 / 0139），
均与 H2 的酉有理 CFT 截断窗口无关，逐条比对后不构成同题。
A2 与旧 A（ROW-2026-0107）、H2 与旧 H（ROW-2026-0114）有谱系关系，但新问均为独立切口，不重复开旧行。

## S1 锚可及

`source_anchor = NP-Complexity-Reduction-corpus/attachments/text/ATT-<L>.md@2ef35540af608293420a36a9fbad09d1de8bc090:"<quote-prefix>"`。
十一条引文前缀均：①在文本轨逐字命中（raw substring）；②在对应 PDF（PyMuPDF）空白折叠后命中；
③`MANIFEST.txt` 的 PDF/文本 sha256 已通过提交 blob 回读验算。
A2 的三问引自 Appendix F 的 `Open problems` 三条（F1–F3）；H2 引自 Appendix E 的四条；
K 引自 Appendix E 的四条。

## S2 证据形

每条给 `settlement_certificate_class = Pi`、`refutation_shape`、`failure_branch_pays`、
`d_deficit = 0`；`protocol_slots` 初版为一条 artifact slot（`status: open`），
`material_debt: true`，`missing[]` 逐条点名缺项（证明/见证/定义包/枚举脚本）。
`acceptance_sha256` 约定：对该行 `acceptance_predicate` 的 UTF-8 文本取 sha256。
本批未生成可运行 checker；研究级开放问题的完成品需独立证明或枚举/SAT/ILP 证书，故全部为半成品下限，不冒充 ADMISSIBLE。

## S3 分类与分流

十一条全归 **math**（结构与数论/组合/算法可判定问题，核验为精确有理数或有限枚举，不依赖未观测外部测量）。
**0 physics**：无“量化边界 + 方向判定 + 冻结输入切片 + 容差带”；H2 虽以酉有理 CFT 为背景，
但其四问均要求数学量（尾计数、谱间距条件、κ 的逐模型值、S_{00}^{(n)} 显式公式），无测量切片。
**0 falsification**：无未来未观测数据押注，也无预先冻结的阈值/通道/窗口。

## S4 上限

11 行：`ROW-2026-0249` … `ROW-2026-0259`。不超。

## 候选表

| 行号 | id | 来源 | 问题 | 引文前缀 | 去向 |
|---|---|---|---|---|---|
| ROW-2026-0249 | NP3-01 | ATT-A2 (Appendix F, F1) | 三个接口的平均情形紧值 | `F1: what are the average-case tight values of the three interfaces?` | math |
| ROW-2026-0250 | NP3-02 | ATT-A2 (Appendix F, F2) | 有界参数解析族中有限观测的最优识别方案 | `the optimal identification scheme from finite observation inside a bounded-parameter` | math |
| ROW-2026-0251 | NP3-03 | ATT-A2 (Appendix F, F3) | 无指定方向的区间交查询下 M+ 紧值是否仍 Θ(log N) | `F3: if the query type is interval intersection without a specified side, is` | math |
| ROW-2026-0252 | NP3-04 | ATT-H2 (Appendix E, 1) | 用尾项数替换 N 所需的尾计数 | `number of tail terms requires a tail count.` | math |
| ROW-2026-0253 | NP3-05 | ATT-H2 (Appendix E, 2) | 谱间距因子所需的等距/近等距谱条件 | `requires an equidistant or nearly equidistant spectrum.` | math |
| ROW-2026-0254 | NP3-06 | ATT-H2 (Appendix E, 3) | 一般 WZW 模型的显式 κ | `explicit value of κ for a general Wess–Zumino–Witten model requires a model-by-model` | math |
| ROW-2026-0255 | NP3-07 | ATT-H2 (Appendix E, 4) | 族情形 Δ*(n, ε) 的渐近与 S_{00}^{(n)} 显式公式 | `the asymptotics of ∆∗(n, ε) in the family case requires an explicit` | math |
| ROW-2026-0256 | NP3-08 | ATT-K (Appendix E, 1) | d ≥ 4, B = 1 时可达到的最大分离族规模 | `The attainable maximum at d ≥4 and B = 1: enumeration has not been carried` | math |
| ROW-2026-0257 | NP3-09 | ATT-K (Appendix E, 2) | 超出盒计数的分离充分条件 | `beyond the box count: the structural information is not used, and no refinement is given` | math |
| ROW-2026-0258 | NP3-10 | ATT-K (Appendix E, 3) | 比除数上和更紧的类数界 | `Class-number bounds sharper than` | math |
| ROW-2026-0259 | NP3-11 | ATT-K (Appendix E, 4) | 三个通道的共同抽象（如范畴化表述） | `A common abstraction of the three channels, for instance a categorical` | math |

## 诚实边界

- 十一条均为 `SUSPENDED`（已登记、无评估结果，不是失败）；无一条写成 VERIFIED/FALSIFIED。
- 所有行 `material_debt: true`：缺证明或有限见证、缺定义包/固定有限实例、缺独立重算脚本。
- 未把论文内的 proved/measured 标签升级；行内引文保留原文用词，中文为登记处译写。
- 未登记候选：论文正文里其他非 `Open problems` 段的旁注、猜想或数值校验项，未作为新开放问题落行。