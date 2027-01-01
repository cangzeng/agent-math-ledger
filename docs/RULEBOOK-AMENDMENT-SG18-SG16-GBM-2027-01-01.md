# 规则书修正案：语义落地 18 / 16 与生成与边界 M 的三组机制（2027-01-01）

状态：第一轮落地；咨询性 / 非计分（advisory, non-scoring）；不改动既有登记行、积分榜、任务卡或历史回执。  
来源：语义落地 15–19 与生成与边界 L/M 七篇阅读后的三项优先落地：多写者账本机制、信任面五件套、审计覆盖矩。

## 一、SG18：多写者账本机制

### 1.1 偏序合流检查（`tools/merge_poset_check.py`）

输入 `aml-merge-poset/v1`：每个事件含 `id / writer / seq / key / deps`；同一写者的连续 `seq` 自动形成本地链，`deps` 增加跨写者依赖边。

规则：

- 本地链依赖边与跨写者依赖边合并后必须是有限无环图。有环时返回 `status=cycle_rejected`、`mergeable=false`、`cycle_nodes`，不得给出线性化或活跃版本。
- 无环时给出按事件 `id` 字典序最小的拓扑序 `canonical_order`，作为唯一规范合流顺序。
- 一致切（downward-closed 事件集）在规模允许时逐一枚举，并以各写者前缀长度向量表示；报告校验不同切的前缀向量唯一。事件数超过 18 时明确返回 `cut_enumeration_exact=false`，不伪造精确计数。
- 冲突自由条件：同一 `key` 的任意两个事件在偏序中可比。冲突时报告前 50 对见证与规范顺序中的首个冲突位置（含一对见证事件）；冲突自由时给出每个 key 的唯一极大事件作为活跃版本，并标明活跃版本与线性化无关。
- 线性化总数在事件数不超过 18 时精确枚举；超过时返回 `null` 并标明非精确。

样例命令：

```powershell
python tools/merge_poset_check.py --input design.json --json
python tools/merge_poset_check.py --selftest
python tools/merge_poset_check.py --poison
```

### 1.2 审计配额与延迟（`tools/audit_quota.py`）

输入 `aml-audit-quota/v1`：`writers` 列表（`id / rows / cost_per_row`，成本默认 1）与每轮审计配额 `quota_per_round`，可选 `target_delay`。

规则：

- 写者数 `m`、每写者待审行数 `n_i`、每轮配额 `q` 时，最小最坏延迟为
  `D* = min { D ≥ 1 : Σ_i ceil(n_i / D) ≤ q }`。
- 若 `q < m`，任何有限 `D` 都有 `Σ_i ceil(n_i/D) ≥ m > q`，必须报告 `finite_delay_guarantee=false` 与 `failure_reason=quota_below_writer_count`，不得给出虚假有限延迟。
- 在给定延迟 `D` 下，分配为 `k_i = ceil(n_i / D)`，最小预算为 `B_min(D) = Σ_i c_i ceil(n_i / D)`；`B_min` 随 `D` 不增。
- 给定 `target_delay` 时报告其是否满足配额，以及该延迟下预算与闲置配额。

### 1.3 合谋门槛与竞争稀释（`tools/collusion_threshold.py`）

输入 `aml-collusion-audit/v1`：`reward`、`members` 列表（`id / cost / fine`，可选 `share` 且须全有或全无、总和为 1），可选 `audit_probability`、`reporting_volume`、`cost_per_audit`、`budget`、`dilution`。

规则：

- 对每个非空成员联盟 `S`，联盟总成本 `C_S`、总罚金 `P_S`，在审计概率 `α` 下期望净收益
  `E_S = (1 − α) R − α P_S − C_S`。
- 同时阻止所有联盟的最小审计概率为
  `α* = max_{∅≠S, R>C_S} (R − C_S) / (P_S + R)`（无候选时为 0）；报告绑定联盟与全部非空联盟枚举结果（最多支持 16 名成员，超限拒绝）。
- 给定报告量 `N` 与单次审计成本 `c_a`，最小预算 `B_min = c_a N α*`，预算可行当且仅当 `B ≥ B_min`；预算对应的可达概率上限为 `min(1, B/(c_a N))`。
- 分摊比例不影响联盟总期望，但逐成员非盈利条件严格强于联盟总条件；工具在提供 `share` 时对绑定联盟报告逐成员条件是否成立。
- 稀释模型：`F_k(ρ) = [1 − (1 − ρ)^k] / (k ρ)`（`ρ=0` 取 1），`U_k(ρ) = p R F_k(ρ) − c_v`。按 `pR` 与 `c_v` 判定唯一对称均衡：`c_v>0` 且 `pR≤c_v` 时 `ρ*=0`；`pR/k≥c_v` 时 `ρ*=1`；中间区域求唯一根 `F_k(ρ*)=c_v/(pR)`，并校验 `k(U−1)/(k−1) ≤ kρ* ≤ U`，其中 `U=pR/c_v`。常规情形满验证均衡存在当且仅当 `k ≤ pR/c_v`。
- 已知数值样例固定进自测：三人成本 `(0.5,1,1.5)`、罚金 `(2,4,6)`、`R=10` 时 `α*=19/24`，`c_a N=48` 时 `B_min=38`，预算 37 不可行。

### 1.4 SG18 边界

有限成员、有限联盟、单轮同时阻止模型；不支持拜占庭成员、动态配额调度、联盟稳定性与转移支付、带依赖的轮转调度、网络噪声与一般相关故障。工具是计算器与检查器，不改写历史账，也不执行惩罚。

## 二、SG16：信任面五件套

- 证书 schema 扩展见 `docs/TRUST-SURFACE-SCHEMA.md`，固定五元组键：`hash_function`、`verification_kernel`、`firmware_toolchain_bootstrap`、`statement_encoding`、`axiom_set`；缺项或增项一律拒绝，`claimed_weight` 必须等于五项权重之和。
- 权重冻结下报告总权、`min` 真子集差；不再要求证明长度进入权重（权重恒为五元组之和）。
- 嵌套冲击模型精确重叠、乘积下界、最小边缘上界、等共享概率无条件乘积值、加权截断 `q_i=min(1,w_i p_i)`、`w_i≥1` 才可作为上界的判据、`w_i<1` 的反例观测、以及相对扰动 `ε` 的 `Nε` Lipschitz 界，均由 `tools/trust_surface_check.py` 计算并在样例证书上验证。
- 样例：`data/trust-surface-certificate.json`，`p=(0.9,0.9), ρ=(0.5,0.5), w=(1.2,1.0), ε=0.01`：精确重叠 `0.818181818…`、无条件乘积 `0.6525`、截断上界 `0.9`（合法）、扰动实际变化 `0.0009 ≤ 0.02`。
- 边界：任意非嵌套相关结构、任意依赖下的最优区间、动态权重与无限核不在本轮结论内；核心登记检查器未改，强制校验位于独立检查器与门禁。

## 三、GB M：审计覆盖矩

`tools/coverage_moment_audit.py` 将有限覆盖族 `S_1..S_M`（覆盖点集 `U`，`N=|U|`，点重数 `r(x)`）视为抽象覆盖系统，计算：

- 组合矩 `m_j = Σ_x C(r(x), j)`，`j=1..4`；
- 覆盖条件成立时，写 `m_1 = N + E`、`E = qN + s`（`0 ≤ s < N`），给出阶梯下界
  `(N−s) C(q+1,j) + s C(q+2,j)` 及其缺口 `gap_j`；
- 二阶缺口恒等式校验
  `gap_2 = 1/2 · (Σ_x (r(x) − μ)^2 − s(N−s)/N)`，`μ = m_1/N`；
- 两值均衡判据（重数只取 `q+1` 与 `q+2`，且取 `q+2` 的点数为 `s`）；
- 均匀 `r` 重覆盖判据：`m_1 = rN` 且 `m_2 = N·C(r,2)`。

接入方式：`data/gate-support-audit.json` 的 `coverage_moments` 字段嵌入该审计结果；`data/coverage-moment-audit.json` 是由 `data/gate-support-audit.json` 重新计算的独立报告。截至 2027-01-01 写盘：门步骤 61 个、特征词表 27 项、非空特征门 49 个、总关联 `m1=197`、`m2=1529`、`m3=10527`、`m4=60276`，`q=6, s=8`，`gap=(0,906,9414,59051)`，方差超额 `906.0` 与 `gap_2` 一致，两值均衡为否，非均匀覆盖。

边界：本轮只迁移抽象有限覆盖的组合矩阶梯、方差恒等式与均匀覆盖判据；原论文中依赖 Hamming 球几何的重叠多项式、奇偶平台律与距离分层界不直接迁移到任意审计覆盖，等号可几何实现性仍是开放边界。

## 四、门禁与自测读数

接入 `backend-gate.yml` 第 61 步（非计分），并登记到 `data/gate-registry.json`。本轮实测（本地）：

| 工具 | 自测 | 毒例 |
| --- | --- | --- |
| `merge_poset_check.py` | 16/16 | 8/8 |
| `audit_quota.py` | 12/12 | 9/9 |
| `collusion_threshold.py` | 20/20 | 14/14 |
| `trust_surface_check.py` | 13/13 | 11/11 |
| `coverage_moment_audit.py` | 18/18 | 9/9 |

治理路径（`GOVERNANCE_PATHS`）未被修改；本轮未新增行、未改动积分与任何榜。

## 五、状态分层

- Proved（文献既有定理，作为输入前提）：偏序线性扩展、一致切前缀表示、冲突自由判据、配额延迟下界、联盟罚金覆盖、最小审计概率与预算、稀释均衡阈值、信任面权重坍缩与截断上界、覆盖矩阶梯与方差恒等式。
- Measured（本仓实跑）：上表自测/毒例计数、`coverage_moment_audit.py` 对 61 个门步骤与 27 个特征的读数、样例信任面证书的精确与截断值。
- Proposed / Open（未在本轮声称）：任意依赖结构、动态权重、无限核、一般网络噪声与拜占庭联盟、Hamming 几何等号实现性、以及把这些咨询性工具升格为强制拒绝规则所需的后续治理修订。
