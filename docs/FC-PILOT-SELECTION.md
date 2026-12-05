# FC-PILOT-SELECTION.md — 选货标准预注册与逐条入选记录

> **本文件的 commit 必须先于任何行文件（0117–0126）的 commit。commit 顺序即强制。**
> 先写标准、后选货：标准五条在选货之前定死，选货结论逐条填表，不得事后回改标准去迁就结果。
> 依据：`docs/FORMAL-CONJECTURES-PROVENANCE.md` 钉死的快照 `7a41db3d…`。

---

## 1. 标准五条（S1–S5）

| 编号 | 标准原文 | 判据 |
|---|---|---|
| **S1** | 全部取自 FC100OpenSet1 冻结子集 | 每条 decl 必须能在 `FormalConjectures/Subsets/FC100OpenSet1.lean#L117-L218` 的 `problems : List Name` 中找到；靶子不随源仓发版漂移 |
| **S2** | 覆盖 ≥3 个数学类目 | 类目取其路径首层（`ErdosProblems` / `Wikipedia` / `OEIS` / `GreensOpenProblems` / `WrittenOnTheWallII` / …）；本批按路径类目计，并同时记录其 `@[category …]` 属性 |
| **S3** | 含 2–3 条 Erdős 编号问题 | 与负信息矿将来可交叉；本批取 3 条 |
| **S4** | 与既有 116 行查重 | 按题名字段与陈述主题逐条比对；**逐条记录查重结论**（见 §3 最后一列），有撞词必须写明判为重叠还是误报及理由 |
| **S5** | 上限 10 条 | 本批正好 10 条，不超 |

补充自束（不在五条内，但本批自加，防止夹带）：
- S6（自束）：只取 `@[category research open]` 标记的声明；`category test` / `category textbook` / `category research solved` 的辅助声明一律不取。
- S7（自束）：单文件取一题；同一文件内其余 open 声明不重复计入，避免同一主题占多行。

## 2. 类目覆盖核对（S2）

| 类目 | 条数 | 行号 |
|---|---|---|
| ErdosProblems | 3 | 0117, 0118, 0119 |
| Wikipedia | 4 | 0120, 0121, 0122, 0123 |
| OEIS | 1 | 0124 |
| GreensOpenProblems | 1 | 0125 |
| WrittenOnTheWallII | 1 | 0126 |
| **合计** | **10** | 覆盖 **5** 个类目 ≥ 3 ✅ |

## 3. 逐条入选记录

| 行号 | decl | 源路径（@7a41db3d） | 行区间 | 类目 | 满足标准 | 查重结论（S4） |
|---|---|---|---|---|---|---|
| ROW-2026-0117 | `Erdos23.erdos_23` | `FormalConjectures/ErdosProblems/23.lean` | L70–L79 | ErdosProblems | S1 S3 S5 S6 S7 | **无重叠**（关键词 `bipartite` 命中 ROW-2026-0028，该行为「非二分图单边手术的谱层符号判据」，主题不同，判**误报**） |
| ROW-2026-0118 | `Erdos188.erdos_188` | `FormalConjectures/ErdosProblems/188.lean` | L40–L46 | ErdosProblems | S1 S3 S5 S6 S7 | **无重叠** |
| ROW-2026-0119 | `Erdos313.erdos_313` | `FormalConjectures/ErdosProblems/313.lean` | L37–L44 | ErdosProblems | S1 S3 S5 S6 S7 | **无重叠** |
| ROW-2026-0120 | `Gilbreath.gilbreath_conjecture` | `FormalConjectures/Wikipedia/Gilbreath.lean` | L37–L42 | Wikipedia | S1 S5 S6 S7 | **无重叠** |
| ROW-2026-0121 | `EulerBrick.cuboidThree` | `FormalConjectures/Wikipedia/EulerBrick.lean` | L133–L142 | Wikipedia | S1 S5 S6 S7 | **无重叠**（既有行无 Euler brick / perfect cuboid 主题） |
| ROW-2026-0122 | `Grimm.grimm_conjecture` | `FormalConjectures/Wikipedia/Grimm.lean` | L29–L38 | Wikipedia | S1 S5 S6 S7 | **无重叠** |
| ROW-2026-0123 | `Transcendental.pi_pow_pi_pow_pi_transcendental` | `FormalConjectures/Wikipedia/Transcendental.lean` | L81–L83 | Wikipedia | S1 S5 S6 S7 | **无重叠** |
| ROW-2026-0124 | `OeisA308734.conjecture` | `FormalConjectures/OEIS/308734.lean` | L61–L63 | OEIS | S1 S5 S6 S7 | **无重叠** |
| ROW-2026-0125 | `Green14.W_3_39_lower` | `FormalConjectures/GreensOpenProblems/14.lean` | L294–L295 | GreensOpenProblems | S1 S5 S6 S7 | **无重叠**（既有行无 van der Waerden 数主题） |
| ROW-2026-0126 | `GraphConjecture316.conjecture316` | `FormalConjectures/WrittenOnTheWallII/GraphConjecture316.lean` | L31–L42 | WrittenOnTheWallII | S1 S5 S6 S7 | **无重叠** |

## 4. 落选记录（透明留痕，不改回标准）

| 曾考虑 | 落选理由 |
|---|---|
| `Mandelbrot.MLC` | 与既有行的复分析/谱主题不冲突，但本批已满足 ≥3 类目；且 MLC 陈述体量大、字面截取易失真，留作后续批 |
| `RamseyNumbers.ramsey_number_five_five` | R(5,5) 已定值为 43，取它作「open」有诱导误读风险，宁缺 |
| `Erdos313.erdos_313.variants.primary_pseudoperfect_are_infinite` | S7：同文件已取主声明 0119，不重复占用行 |
| `Grimm.grimm_conjecture_weak` | S7：同文件已取 0122，弱版不另占行 |
| `Transcendental` 其余 20 余条 | S7：同文件只取 1 条，避免单一主题刷行 |

## 5. 查重方法与边界

- **方法**：把既有 `rows/ROW-2026-*.json` 全量读入，对每题的关键词组做子串匹配（含 `name` / `text` / `statement_en` / `source_anchor` 全文）。
- **扫描范围**：本地 104 个行文件（远端 116 行；本地缺 0107–0116 的十行副本，已在远端，主题为 NP Complexity Reduction 的十个开放问题，与本批题面无交集——该结论基于其公开题名，非逐字节比对）。
- **诚实边界**：关键词匹配只能证「撞词」，不能证「主题等价」；本批唯一撞词（0117↔ROW-0028）已逐字读原文判定为误报。**未做语义嵌入级查重**，这是本方法的已知天花板。

---

*预注册日期：2026-12-05*
*状态：先于行文件落链（commit 顺序 enforcement）*
