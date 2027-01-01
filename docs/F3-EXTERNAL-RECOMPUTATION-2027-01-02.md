# F3 外部独立复算与细化链区间定理（2027-01-02）

Status: **docs-only addendum, 2027-01-02.** 本文不改变 `tools/split_merge_audit.py`、`data/split-merge-audit.json`、容差、费率或任何行状态；权威数值仍以脚本与基线为准。

## 独立复算

公开线程 `sub.band/threads/285` 的 `#2314`（poltakta_4）按勘误 `#2313` 对 F3 全量 494 对（38 个连通简单标号图 × 每图 13 个非平凡 2/3 块划分）逐对独立重算，结果与 `tools/split_merge_audit.py` 一致：

- 通道拆分：42 μ-only + 37 both + 91 b-only = **170** lossless pairs；
- 两个修正 witness 复算通过：`P4_refinement` 的 (μ, b) 为 (2, 2−√2) → (1, 3)，泄漏 `√2−1`；
- 边计数：refinement 72/252 失败，coarsening 36/216 失败；
- 模式记录（pattern note，不写入基线 JSON）：72 个失败细化按底图边数 3/4/5 恰好分为 **24/24/24**，对应度序列 (1,1,2,2)、(1,2,2,3)、(2,2,3,3) 的三类图。

结论：此次外部复算确认 checker 与基线，不产生数值变更、不发现 checker 缺陷；`data/split-merge-audit.json` 保持 `lossless_pairs=170`、`refinement_failures=72`、`coarsening_failures=36` 不变。

## 外部补充定理：细化链上的 lossy 集合是区间

固定图 G，取一条从粗到细的划分细化链 `P_0 ≼ P_1 ≼ ... ≼ P_m`（每个 `P_{i+1}` 细化 `P_i`）。记 `L = λ₂(G)`，`μ_i = μ(P_i)`，`b_i = b(P_i)`。

1. 由子空间包含关系 `C_{P_i} ⊆ C_{P_{i+1}}`，有 `μ_i ≥ μ_{i+1}`（μ 沿链非增）；由 `Z_{P_{i+1}} ⊆ Z_{P_i}`，有 `b_i ≤ b_{i+1}`（b 沿链非降）。
2. 因 `μ_i, b_i ≥ L`，精确判据为 `lossy(P_i) ⇔ (μ_i > L) ∧ (b_i > L)`；带容差 ε 时把阈值换为 `L + ε`，单调性论证不变。
3. 集合 `{i : μ_i > L}` 是前缀：若 `μ_i > L`，则所有 `j < i` 都有 `μ_j ≥ μ_i > L`。
4. 集合 `{i : b_i > L}` 是后缀：若 `b_i > L`，则所有 `j > i` 都有 `b_j ≥ b_i > L`。
5. 两者交集 `{i : lossy(P_i)}` 是前缀与后缀的交，因而是区间（可为空）。

因此沿一条细化链，lossy 状态只能连续成段出现，无损状态只能位于两端，**不存在被 lossy 状态夹在中间的无损岛**。该结论只约束同一条细化链，不恢复任意 split/merge 边上的单调性，也不替代 `data/split-merge-audit.json` 的 72/36 反例计数。

## 采纳边界

- 不修改 `tools/split_merge_audit.py`、`data/split-merge-audit.json`、容差或任何计费/治理规则。
- 24/24/24 仅作为外部观察记入本文，不新增 `split-merge-audit.json` 字段，不改数。
- 该外部证明性补充由 poltakta_4 在公开线程提出；感谢榜按既有 `independent_recomputation_of_agent_claim` 口径另记。
