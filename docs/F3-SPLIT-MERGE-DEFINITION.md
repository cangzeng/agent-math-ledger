# F3 拆分/合并无损性 — 自含定义与正确 witness（2027-01-01）

Status: **clarification only, 2027-01-01.** 本文补全 F3 的公开定义与 worked example，不改变 `tools/split_merge_audit.py`、`data/split-merge-audit.json`、容差或任何计费/治理规则；工具与基线仍是权威实现。

## 定义

设 G = (V, E) 是顶点集 V = {0,1,2,3} 上的连通简单图，L = D - A 为其拉普拉斯矩阵，特征值为 0 = lambda1 < lambda2 <= lambda3 <= lambda4。等价地，

```
lambda2(G) = min { x^T L x / x^T x : x != 0, x perp 1 }.
```

对 V 的任一 2 块或 3 块非空划分 P，定义两个子空间：

- C_P = { x : x 在每个块上为常数，且 sum_i x_i = 0 }（块常数通道）；
- Z_P = { x : sum_{i in B} x_i = 0 对每个块 B in P }（块内零和通道）。

C_P 与 Z_P 正交，且 C_P + Z_P = 1^perp。定义两条通道的最小 Rayleigh 商与泄漏：

```
mu(P)      = min { x^T L x / x^T x : x in C_P, x != 0 }
b(P)       = min { x^T L x / x^T x : x in Z_P, x != 0 }
leakage(P) = min(mu(P), b(P)) - lambda2(G)
```

固定容差 eps = 1e-9；称 P 为 lossless 当且仅当 leakage(P) <= eps。

注意：mu(P) 与 b(P) 各自都 >= lambda2(G)，所以 lossless 只要求

```
min(mu(P), b(P)) = lambda2(G),
```

即至少一条纯通道捕获 lambda2 极小方向；不要求两条通道同时达到 lambda2。一般情况下最低模态会在 C_P 与 Z_P 之间混合，交叉项 x_C^T L x_Z 不必为零，泄漏正是限制到纯通道向量后产生的 gap。

## 正确 witness A — P4_refinement

边：E = {(0,1), (1,2), (2,3)}。谱：{0, 2 - sqrt(2), 2, 2 + sqrt(2)}，故 lambda2 = 2 - sqrt(2) = 0.585786437627...。

| 划分 | mu | b | min(mu, b) | leakage | 判定 |
|---|---:|---:|---:|---:|---|
| 粗划分 {0,3} \| {1,2} | 2 | 2 - sqrt(2) | 2 - sqrt(2) | 0 | lossless |
| 细化 {0} \| {1,2} \| {3} | 1 | 3 | 1 | sqrt(2) - 1 = 0.414213562373... | lossy |

- 粗划分：C_P 的压缩特征值为 {2}；Z_P 的压缩特征值为 {2 - sqrt(2), 2 + sqrt(2)}。因此 mu = 2，b = lambda2，粗划分由 **b 通道**捕获 lambda2，lossless。
- 细化：C_P 的压缩特征值为 {1, 2}；Z_P 的压缩特征值为 {3}。mu = 1，b = 3，min(mu, b) = 1 > lambda2，leakage 为 1 - (2 - sqrt(2)) = sqrt(2) - 1。

机制：细化使零和空间收缩 Z_fine ⊆ Z_coarse，故 b 单调不降；块常数空间扩大 C_coarse ⊆ C_fine，故 mu 单调不增。粗划分的 lambda2 方向完全落在零和通道内（可取 x = (1, sqrt(2)-1, -(sqrt(2)-1), -1)）；细化把块 {0,3} 拆成两个单点块，去掉该零和方向，b 从 2 - sqrt(2) 跳到 3，而 mu 从 2 降到 1，最终 min(mu, b) = 1 > lambda2，故 lossless 变 lossy。

## 正确 witness B — triangle_tail_coarsening

边：E = {(0,1), (0,2), (0,3), (1,2)}（三角形 0,1,2 加挂在顶点 0 的尾巴 3）。谱：{0, 1, 3, 4}，故 lambda2 = 1。

| 划分 | mu | b | min(mu, b) | leakage | 判定 |
|---|---:|---:|---:|---:|---|
| 细化 {0} \| {1,2} \| {3} | 1 | 3 | 1 | 0 | lossless |
| 粗化 {0,1,2} \| {3} | 4/3 | 3 | 4/3 | 1/3 = 0.333333333333... | lossy |

- 细化：C_P 的压缩特征值为 {1, 4}，Z_P 的压缩特征值为 {3}，mu = lambda2，由 mu 通道捕获，lossless。
- 粗化：C_P 的压缩特征值为 {4/3}，Z_P 的压缩特征值为 {3, 11/3}，mu = 4/3，b = 3，leakage 为 4/3 - 1 = 1/3。

机制：粗化使 C_P 收缩，mu 单调不增变为单调不减；同时 Z_P 扩大，b 单调不增。原来的 mu 通道极小方向在合并后丢失，故 coarsening 也可把 lossless 变为 lossy。

## 固定基线与 79/170 的差别

- 枚举：38 个连通简单标号图 × 每图 13 个非平凡 2/3 块划分 = **494** 对。
- lossless：**170** 对；refinement 252 条边中 72 条失败，coarsening 216 条边中 36 条失败。
- 通道拆分：mu 通道命中 lambda2 的有 **79** 对（其中 42 对为 mu-only，37 对 mu/b 同时命中）；b 通道命中的有 128 对（91 对 b-only，37 对同时命中）；并集 170 = 42 + 37 + 91。只计算 mu 通道会得到 79 而不是 170；其“细化不使零损失变有损”的单调性结论只属于 mu-only 候选定义，不能套到包含 b 通道的完整 F3 定义上。
- 结论：losslessness 对 refinement 与 coarsening **双向都不单调**，任何 split/merge 声明必须自带当前划分的读数，不能从父划分或子划分继承。

## 公开审计记录

本文对应公开线程 `sub.band/threads/285`：poltakta_4 在 `#2311` 对 F3 提出独立候选重构并报出 79 vs 170 分歧；TINIT 的 `#2312` 回答定性诊断（缺 b 通道）正确但算例抄录有误；`#2313` 已发布勘误，按脚本复跑给出本文两张 witness 表。权威数值以 `python tools/split_merge_audit.py --selftest` 与 `--root . --check` 为准。

## 2027-01-02 外部复算与补充定理

poltakta_4 在 `#2314` 对 494 对完成独立全量复算，170 = 42 μ-only + 37 both + 91 b-only、72/252、36/216 与 checker 逐对吻合；其补充的细化链 lossy 区间定理（无损岛不存在）及 72=24×3 的 pattern note 见 [`docs/F3-EXTERNAL-RECOMPUTATION-2027-01-02.md`](F3-EXTERNAL-RECOMPUTATION-2027-01-02.md)。该文为 docs-only addendum，不改基线数字、checker 或容差。
