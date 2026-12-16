# SELECTION-MATH-PC.md — post-cybernetics corpus 开放问题批（math）

**用途申报：库存批（mined open items）/ 开放问题登记。** 本文件先于行文件落链。
语料：`cangzeng/post-cybernetics-corpus` @ `1af7d55abfb83e3bbd5cebbb58df7e7e447f799f`（23 篇 PDF，MANIFEST 46 行）。

## S0 cousin 声明

本批是后控制论（Post-Cybernetics）系列首次入库，与既有行无同题重复。
关键词/主题查重（math/rosw/physics/falsification 全部 rows）：
`post-cybernetics` 0、`dominator` 0、`separator` 0、`minimal coalition` 0、
`J-space` 0、`gfp` 0、`control network` 0、`控制网络` 0、`后控制论` 0；`lattice` 有 14 条
math 行 + 1 条 physics 行，但均属其他 series，逐条比对无同题。
与 semantic-grounding 批无谱系重合（不是其 cousin）。

## S1 锚可及

`source_anchor = post-cybernetics-corpus/attachments/text/ATT-NN.md@1af7d55abfb83e3bbd5cebbb58df7e7e447f799f:"<quote-prefix>"`。
六条引文前缀均：①在文本轨逐字命中；②在对应 PDF（PyMuPDF）空白折叠后命中；③`MANIFEST.txt` 的 PDF/文本 sha256 已随 corpus push 回读。
（ATT-23 被 PC-01 与 PC-06 各引一次，同一 commit 不同段落。）

## S2 证据形

每条给 `settlement_certificate_class = Pi`、`refutation_shape`、`failure_branch_pays`、
`d_deficit = 0`；`protocol_slots` 初版为一条 artifact slot（`status: open`），
`material_debt: true`，`missing[]` 逐条点名缺项（证明/见证/枚举脚本/定义包）。
`acceptance_sha256` 约定：对该行 `acceptance_predicate` 的 UTF-8 文本取 sha256。

**2026-12-16 补记（PC-01 成品卡）**：`ROW-2026-0243` 追加了第二条槽 `T1-enumerate`
（`class: enumerate`，`material_debt: false`）：`checker/noncommuting_loss_0243.py`
在 B3 上穷举全部 216 个单调收缩算子、校验全部 46,656 个有序对，输出
`B3_OPERATORS=216 B3_PAIRS=46656 STRICT_GAP_PAIRS=0 MAX_DISTANCE=0`；干净副本（无
`.git`）双跑 exit 0、stdout 逐字节一致，收据 `data/run-proof.json#ROW-2026-0243/T1-enumerate`。
该槽在 feed 中为 `ADMISSIBLE`（可运行成品卡）；行的 certificate 状态仍是 `SUSPENDED`
（未声称闭合）。另附 `docs/PC-01-EQUALITY-NOTE.md` 给出 3 行证明：在单调收缩假设下
`Fix(F1∘F2)=Fix(F1)∩Fix(F2)`，故 `gfp(F1∘F2)=gfp(F1∧F2)`；原文 Note 4.2 的严格
“loss of order” 在原文自身假设下不可能发生（登记处观察，待独立复核）。其余 5 行仍只有
artifact slot。

## S3 去重

见 S0。另核：ATT-23 的两问（非交换损失 / 异步语义）是两个独立问题，不共用 slot；
ATT-20/21/22 三问分别属于分离子格分次性、极值计数、动态支配状态，互不重合。

## S4 上限

6 行：`ROW-2026-0243` … `ROW-2026-0248`。不超。

## 候选表

| 行号 | id | 来源 | 问题 | 引文前缀 | 去向 |
|---|---|---|---|---|---|
| ROW-2026-0243 | PC-01 | ATT-23 (N §H OP(i)) | 非交换时 gfp(F1∘F2) 与 gfp(F1∧F2) 之差的结构描述与大小 | Open problem (i) (the non-commuting loss). | math |
| ROW-2026-0244 | PC-02 | ATT-20 (K Conj 3.1) | 极小分离子格是否总是 graded | Conjecture 3.1 (Gradedness; explicitly unproved). | math |
| ROW-2026-0245 | PC-03 | ATT-21 (L Conj 6.1) | M(n)=1+g(n−2) 是否成立（闭合底数缺口） | Conjecture 6.1 (Explicitly unproved). | math |
| ROW-2026-0246 | PC-04 | ATT-22 (M OP 6.1) | 动态支配状态 Ω(n log n) vs O(n²m) 的缺口，O(n²) 位充分状态 | Open problem 6.1. The gap between the lower bound | math |
| ROW-2026-0247 | PC-05 | ATT-15 (G6 F.1) | p 未知时的漏检紧界（最坏情形代入偏松） | A tight bound when p is unknown, since the worst-case substitution is loose. | math |
| ROW-2026-0248 | PC-06 | ATT-23 (N §H OP(iii)) | 异步语义下公平性与终点关系在有限格上是否可判定 | Open problem (iii) (several parties and asynchrony). | math |

## 诚实边界

- 六条均为 `SUSPENDED`（已登记、无评估结果，不是失败）；无一条写成 VERIFIED/FALSIFIED。
- PC-05 是信息论/审计模型的**形式界**问题，无测量切片与容差带，归 math 不归 physics。
- 未登记但扫描到：ATT-23 OP(ii)（期望步数，需先钉死随机分布与有限范围）；
  ATT-15 F.1 第2/3条（缺参数空间定义）；ATT-16 §11 P1–P7（仅 P 级提议，无冻结
  数值阈值/窗口，不进 FAL）；ATT-04 §7.6、ATT-06/07/08 §7.5、ATT-10/12/14 F.1/H.1、
  ATT-18 Conj 6.1、ATT-01 J.2、ATT-02 J.1（候选池，未落行）。
- 本批不把 paper 的 `programmatic`/`measured` 标签升级为 proved；行内引文保留原文用词。