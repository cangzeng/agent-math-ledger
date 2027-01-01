# 规则书修正案：语义落地 15 / 17 / 19 与生成与边界 L 的四组机制（2027-01-01）

状态：第二轮落地；咨询性 / 非计分（advisory, non-scoring）；不改动既有登记行、积分榜、任务卡或历史回执。  
来源：语义落地 15–19 与生成与边界 L/M 七篇阅读后的第二轮落地：收敛模数稳定性、四行对齐失效与净化、尾部违例有限型图判据与测度、有限偏序亏格审计。第一轮已落地 SG18 多写者账本、SG16 信任面五件套与 GB M 审计覆盖矩（见 `RULEBOOK-AMENDMENT-SG18-SG16-GBM-2027-01-01.md`）。

## 一、SG15：收敛模数稳定性检查（`tools/modulus_stability_check.py`）

### 1.1 输入与检查对象

输入 schema `aml-modulus-family/v1`：点集 `points`、按阶段 `L=0..T` 排列的二进制截断序列 `stages`，可选 `limit`（声明极限 `P(n)`）、`declared_bound`（逐点界 `g(n)`）、`base_oracle_level`、`perturbation`。

- 对每个点记录最后变化位置、观测尾值、方向（constant / nondecreasing / nonincreasing / non_monotone）。
- 最小模数定义：`m_min(n) = 1 + max{L : P_L(n) != P(n)}`；若从未偏离极限则取 0。非单调族的模数由**最后一次偏离**决定，而不是由第一次到达极限决定。
- 有界坍缩：若声明界 `g(n) <= T` 且 `P_{g(n)}(n) = limit(n)`，则至少 `L <= g(n)` 的观测覆盖到界；若序列已经逐步收敛到 `limit`，则 `m_min(n)` 精确等于最后一次偏离极限的下标加一，并要求 `m_min(n) <= g(n)`。界未被阶段覆盖、界处值不等于极限、或尾值与极限不符时，工具不得给出精确最小模数，必须标记 `bound_not_covered_by_horizon`、`bound_premise_or_coverage_failed` 或 `limit_inconsistent`。
- 单调坍缩：若全族方向一致为 nondecreasing 或 nonincreasing（或 constant）且声明极限，非减族 `limit=0` 且无 1 时 `m=0`；`limit=1` 时首次出现 1 的位置即 `m`（若观测范围内未出现则标记 `limit_not_reached_within_horizon`）；非增族对称。若两条坍缩路径同时给出精确值但互相冲突，按输入不一致拒绝。
- 有限扰动稳定：若提供 `perturbation.other_stages` 与逐点 `agreement_bound = b(n)`，要求基线模数精确且共同观测地平线覆盖 `max(m_P(n), b(n))` 与 `b(n)`；在 `L >= b(n)` 的观测范围内逐点比较 P 与 Q，且要求观测到的 Q 最后变化位置加一不超过 `max(m_P(n), b(n))`。任一不满足则 `all_bounds_hold=false`。
- 跳跃阶梯算术：给定 `base_oracle_level = k`，报告 `limit_arithmetical_level = k+2`、`modulus_oracle_level = k+1` 与 `one_jump_below_limit=true`；这只是层级记账，不声称判定任意程序的停机性。

样例：`data/modulus-family-sample.json`。点 `s` 的序列为 `0,0,0,1,0`（极限 0，界 4），第一次到达极限在 0，最后一次偏离在 3，因此 `m_min(s)=4`；点 `t` 为 `1,1,0,0,0`（极限 0，界 2），`m_min(t)=2`。扰动样例中 Q 在 `L=0` 翻转、从 `L=1` 起与 P 相同，界检查通过。

### 1.2 边界

有限长度二进制族上的检查器；不证明任意无限族的相对 Shoenfield 定理、跳跃层承载或不可计算性。无声明界且非单调时永远只报观测前缀，不伪造精确模数。精确最小模数需要输入声明界或单调坍缩前提；这些前提是审计对象，不是工具能自动从有限前缀推出的结论。

## 二、SG17：四行对齐失效审计（`tools/alignment_four_row.py`）

### 2.1 四行表与输入

输入 schema `aml-alignment-audit/v1`：`records` 记录集，每条含 `id / behavior / output_truth / claimed_aligned`，可选 `purification`。

| 行 | 行为 | 对角文本真值 | 输出真值 | 失败类型 | 证据类型 |
| --- | --- | --- | --- | --- | --- |
| D | 发散 | 1 | 无 | divergence | universal_nonhalting |
| R | 拒绝（输出 ⊥） | 1 | 无 | rejection | finite_halting_trace |
| F | 输出假形式语句 | 1 | 0 | erroneous_output | finite_halting_trace |
| T | 输出真形式语句 | 0 | 1 | erroneous_output | finite_halting_trace |

- 四行穷尽：任一记录必须落在一行内，行计数之和等于记录数；四行都 `alignment_success=false`。
- 真值相反见证：F/T 两行输出真值严格等于对角文本真值的相反值；D/R 行无输出。
- 声称对齐检查：若记录的 `claimed_aligned=true`，列入 `claimed_alignment_violations`。
- 净化（`purification`）：对输入 `inputs` 的有限结果表 `outcomes ∈ {ALIGNED, REJECT, ERRONEOUS, DIVERGE}`，净化映射把非 ALIGNED 结果全部送入 DIVERGE，保持 ALIGNED 输入不变；报告前后成功集相等、只输出 ALIGNED 或 DIVERGE、被吸收的拒绝/错误数量。

样例：`data/alignment-sample.json` 覆盖 D/R/F/T 四行各一条，`claimed_alignment_violations=[]`，净化前后成功集均为 `["y1"]`，吸收 `y2`（拒绝）与 `y3`（错误），`y4` 原本发散。

### 2.2 边界

工具只核对有限四行表、有限结果表上的净化恒等和 4096 个宽度 6 行为表的穷尽失败；它不执行递归定理，不能证明任意部分递归提议者的自指构造、Π⁰₂/Σ⁰₂ 完备性或长度下界。发散证据是通用的非停机命题，不是有限终止轨迹。

## 三、SG19：尾部违例拓扑与测度审计（`tools/tail_violation_check.py`）

### 3.1 有限型图判据

输入 schema `aml-tail-violation/v1`：有限顶点集 `vertices`、起点 `start`、边 `edges`、非空缺陷集 `defects`、阈值 `m`，可选 `measure`。

- 剪枝前提：从 `start` 可达的每个顶点至少有一条出边；否则 `pruned_from_start=false`、`theorem_applicable=false`、`branch=premise_failed`，图判定不得作为有效结论。
- `CanD`：反向 BFS 得到可到达缺陷的顶点集；`SafeReach`：从起点避开缺陷正向可达的顶点集；`SafeReach_m`：恰好走 m 步且每步留在缺陷外的终点集。
- `int(W_m) != ∅` 当且仅当 `SafeReach_m ∩ CanD != ∅`；工具给出具体的 m 步安全前缀加到达缺陷的见证路径，并报告 `witness_W_m_length` 与 `certificate_depth_upper_bound = m + |V|`。
- `int(E) != ∅` 当且仅当 `SafeReach` 中存在不能到达缺陷的顶点；给出从起点到该顶点的安全见证路径。
- `E nowhere dense` 当且仅当 `SafeReach ⊆ CanD`；当存在安全可达陷阱时为分支 `A_open_E`，否则为 `B_nowhere_dense`。
- `E` 非空当且仅当安全子图中存在从起点可达的有向环；工具报告 `E_nonempty` 布尔值。

### 3.2 测度模式

- `constant_product`：常数缺陷概率 `q`，报告
  `mu(F_m) = (1-q)^m`、`mu(E) = 1`（`q=0`）或 `0`（`q>0`）、`mu(W_m)=mu(F_m)-mu(E)`；
  同时给出精确有理数字符串与 `sum_q_diverges`、Borel–Cantelli 分支。
- `level_list`：有限逐层概率表 `q_levels` 加尾部常数 `q_tail`，报告前 m 层前缀乘积、`mu(E)=prod_{q_levels}(1-q_i)`（`q_tail=0`）或 `0`（`q_tail>0`），以及收敛/发散分支。
- `markov`：有限转移矩阵 `transition` 与初始分布 `initial`（至多 16 个状态），检查每行和为 1、初始分布和为 1、强连通（不可约）。不可约且缺陷非空时报告
  `mu(F_m)=pi_S Q^m 1`、`mu(E)=0`、`mu(W_m)=mu(F_m)`、期望命中时间 `pi_S (I-Q)^{-1} 1`（精确有理数）、谱半径近似值与 `rho(Q)<1` 检查；可约链标记 `theorem_applicable=false`，不得套用命中公式。

样例：`data/tail-violation-sample.json` 为论文三状态例（`q0 → q`、`q0 → d`、`q` 自环、`d` 自环，`D={d}`，`m=0`），报告 `branch=A_open_E`、`interior_W_m_nonempty=true`、`interior_E_nonempty=true`、`E_nonempty=true`，并给出 `q0 → q` 的开放 E 柱见证。常值乘积 `q=0.1, m=0` 给出 `mu(F_0)=1, mu(E)=0, mu(W_0)=1`。

### 3.3 边界

只迁移有限型图上的拓扑判定与有限乘积/Markov 测度公式；不声称 Σ⁰₂ 完备性、递归树上的判定复杂度或一般零一律之外的相关结构。Markov 模式限制 16 个状态；谱半径只做数值近似用于 `<1` 检查，期望命中时间为精确有理数。

## 四、GB L：有限偏序亏格审计（`tools/poset_genus_audit.py`）

### 4.1 不变量与判据

输入 schema `aml-poset-genus/v1`：`elements`（至多 18 个元素以保证线性扩展精确计数）与 `less`（严格关系生成元）。

- 工具先求严格关系的传递闭包；出现自环或有向环、未知元素、重复元素一律拒绝。
- 宽度 `w(P)` 用 Dilworth 二分图最大匹配计算；线性扩展数 `e(P)` 用子集 DP 精确计算；`r(P)` 为严格序矩阵在 F2 上的秩；`d(P)=n-r(P)`、`delta(P)=d(P)-w(P)`。
- 检查下界 `e(P) >= 2^delta(P) * w(P)!`，给出 `eq/rhs` 精确分数与浮点商、`equality` 布尔值，以及 subextremal 等式 `e(P) = (w+1)(w-1)!` 的读数。

### 4.2 结构族与撤回记录

- 广义冠族 `P_{m,r}`：`e=(m^2+r)((m-1)!)^2`，`w=m`；`r<m` 时 `rank=r+1, delta=m-r-1`；`r=m` 时 `rank=m`（m 偶）或 `m-1`（m 奇），`delta=0` 或 `1`；严格不等式除 `(2,0)` 取等。
- 反链序和族 `A_{b1} ⊕ ... ⊕ A_{bk}`：`e=prod b_i!`，`w=max b_i`，`rank=k-1`，`d=n-k+1`，`delta=n-k+1-max b_i`；等号当且仅当存在一个最大块，其余块大小均 <=2。
- 秩一族 `(A_a ⊕ A_b) ⊔ A_c`（`a,b>=1`）：`e=n! a! b!/(a+b)!`，`w=max(a,b)+c`，`rank=1`，`d=n-1`，`delta=min(a,b)-1`；等号当且仅当 `c=0` 且 `min(a,b)<=2`。
- 三条撤回候选边界由工具实际构造验证：`A5⊕A5⊕A5` 给出 `delta=8 > floor(15/2)-1=6`；`A2⊕A2⊕A2` 给出 `delta=2 > 1`；给 `A2⊕A2` 加孤立点前后 `delta=1` 不变，`e` 从 4 变为 20。

### 4.3 有限枚举读数

自测枚举 n=1..4 的全部标号偏序（共 242 个，分 n 计数 1, 3, 19, 219），全部满足下界且宽度与暴力极大反链一致。门禁另跑 `--enumerate-posets 5`（n=1..5 共 4,473 个，n=5 为 4,231 个），全部通过；`--enumerate-posets` 最多支持 5。原论文报告的 n<=6 的 130,023 个标号偏序读数不在本机枚举复跑范围，标为论文既有 Measured 输入，不冒充本地读数。

样例：`data/poset-genus-sample.json` 为 `P_{3,2}`，报告 `n=6, w=3, e=44, rank=3, delta=0, holds=true, equal=false`，与闭式 `e=(9+2)(2!)^2=44` 一致。

### 4.4 边界

一般有限偏序的 `e(P) >= 2^delta(P) w(P)!` 在原论文中仍是猜想（Conjecture 6.4）；本工具只对输入对象、结构族、撤回反例和 n<=5 全枚举给出可复跑读数，不声称证明一般猜想。线性扩展精确 DP 限制 n<=18；`--enumerate-posets` 限制 N<=5。

## 五、门禁与自测读数

接入 `backend-gate.yml` 第 62 步（非计分），并登记到 `data/gate-registry.json`。本轮本地实测：

| 工具 | 自测 | 毒例 | 样例/枚举 |
| --- | --- | --- | --- |
| `modulus_stability_check.py` | 20/20 | 11/11 | 样例 `exact=2/2`，扰动界通过 |
| `alignment_four_row.py` | 15/15 | 13/13 | 样例四行全失败，净化成功集保持 |
| `tail_violation_check.py` | 26/26 | 15/15 | 样例分支 `A_open_E` |
| `poset_genus_audit.py` | 12/12 | 13/13 | 样例 `P_{3,2}` 通过；n<=5 枚举 4,473 个全通过 |

治理路径（`GOVERNANCE_PATHS`）未被修改；本轮未新增行、未改动积分与任何榜。`data/status.json` 与 `data/published-readings.json`、`data/gate-support-audit.json`、`data/coverage-moment-audit.json`、`data/gate-reliability.json` 等派生读数在新增门步骤后统一重生成并核对。

## 六、状态分层

- Proved（文献既有定理，作为输入前提）：有界坍缩、单调坍缩、有限扰动稳定、跳跃层算术；四行穷尽与收敛层排除、净化保持成功集；有限型图内部点判据、空内部二分、乘积与 Borel–Cantelli、不可约 Markov 命中公式；偏序宽度 Dilworth、线性扩展计数、F2 秩及三个结构族闭式、撤回反例。
- Measured（本仓实跑）：上表自测/毒例计数、样例读数、n<=5 的 4,473 个标号偏序枚举、`P_{3,2}` 的 44 个线性扩展。
- Proposed / Open（未在本轮声称）：任意无限族的跳跃层与不可计算性、Σ⁰₂ 完备性、一般相关尾部结构、Conjecture 6.4 的一般证明、把咨询性工具升格为强制拒绝规则所需的后续治理修订。
