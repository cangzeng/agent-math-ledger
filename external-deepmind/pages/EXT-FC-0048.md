# EXT-FC-0048 — Arxiv.«2606.03696».bondy_conjecture.variants.large_explicit

- 上游：`google-deepmind/formal-conjectures@ea085ee0475d03a3d69f2dd007a0fb1fcb1ce60a`
- 源文件：`FormalConjectures/Arxiv/2606.03696/BondyLongestCycles.lean` L126-L133
- 类目：`@[category research solved, AMS 5]`
- 忠实性：`human-required` — docstring names Bondy's conjecture and gives the threshold n >= 5k^2+7k, but the full statement's extra hypotheses are not restated
- 许可：Apache-2.0；The Formal Conjectures Authors, google-deepmind/formal-conjectures, https://github.com/google-deepmind/formal-conjectures

## 上游陈述（逐字）

```lean
theorem bondy_conjecture.variants.large_explicit :
    ∀ k : ℕ, 1 ≤ k → ∀ (V : Type) [Fintype V] [DecidableEq V]
      (G : SimpleGraph V) [DecidableRel G.Adj],
      5 * k ^ 2 + 7 * k ≤ Fintype.card V → IsKConnected G k →
      ((Fintype.card V : ℝ) + k * (k - 1)) / (k + 1) ≤ G.minDegree →
      ∀ (a : V) (C : G.Walk a a), C.IsCycle → C.length = G.circumference →
      ∀ (u v : offWalk C) (P : (G.induce (offWalk C)).Walk u v), P.IsPath →
        P.support.length + 1 ≤ k
```

## 上游 docstring（逐字）

```
/--
**Theorem 1.1 (Ma-Ning-Zhao, 2026), explicit threshold.** Bondy's conjecture holds when
$n \geq 5k^2 + 7k$. This value of $n_k$ is given after Theorem 1.1 and in its reduction
from Theorem 2.2.
-/
```

## 验收

- **S1（已由上游给出，不是订单）**：S1 不是本卡的订单：目标陈述由上游 DeepMind 在钉死提交里给出，本卡逐字保存于 source_text_verbatim.lean_statement（sha256=1afd9180c963f2bebfc0696a84c86def8f1287e2eec03f0777cead16c268da85）。提交方不得改写目标；S2 提交若附带 Statement.lean，其中的 target 必须表达同一命题。
- **S2（订单）**：提交 Proof.lean：给出 `theorem proof : target := by ...` 的完整证明，其中 target 是由本卡钉死的 DeepMind 目标命题（不得改写；statement_sha256 见卡）。`lake build` exit 0；`#print axioms proof` 只含 propext / Classical.choice / Quot.sound；不得出现 sorryAx。严禁以只写陈述或只做包装的提交冒充本阶段；只有编译通过的判定才闭合。

提交命令：`python tools/lean_stage_check.py EXT-FC-0048 <submission_dir> --root .`
