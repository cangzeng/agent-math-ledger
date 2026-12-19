# EXT-FC-0008 — EllipticCurveRank.RatEllipticCurve.goldfeld_conjecture.variants.two_le

- 上游：`google-deepmind/formal-conjectures@ea085ee0475d03a3d69f2dd007a0fb1fcb1ce60a`
- 源文件：`FormalConjectures/Wikipedia/EllipticCurveRank.lean` L215-L218
- 类目：`@[category research solved, AMS 11 14]`
- 忠实性：`strict` — docstring quotes an explicit mathematical statement and the Lean signature was checked against it at intake; verbatim source only, no rewrite
- 许可：Apache-2.0；The Formal Conjectures Authors, google-deepmind/formal-conjectures, https://github.com/google-deepmind/formal-conjectures

## 上游陈述（逐字）

```lean
theorem goldfeld_conjecture.variants.two_le (E : RatEllipticCurve) (r : ℕ) (hr : 2 ≤ r) :
    atTop.Tendsto
      (fun H ↦ ({d ∈ twistIndexLE H | E.twistRank d = r}.ncard / (twistIndexLE H).ncard : ℝ))
      (𝓝 0)
```

## 上游 docstring（逐字）

```
/-- **Goldfeld's conjecture** ([Goldfeld1979], Conjecture B), in the form stated in the
introduction of [Smith2025], in the case $2 \leq r$: a density $0$ of the quadratic twists $E^d$
of an elliptic curve $E$ over $\mathbb{Q}$ have rank $r$.

For the Mordell–Weil rank used here this is an unconditional theorem: by Theorem 1.1 of
[Smith2025], $100\%$ of the twists $E^d$ have $2^\infty$-Selmer corank $0$ or $1$, and the
Mordell–Weil rank is at most the $2^\infty$-Selmer corank (equation (1.1) there), so the twists
of rank at least $2$ have density $0$. The corresponding statement for the analytic rank is
open. -/
```

## 验收

- **S1（已由上游给出，不是订单）**：S1 不是本卡的订单：目标陈述由上游 DeepMind 在钉死提交里给出，本卡逐字保存于 source_text_verbatim.lean_statement（sha256=a3ad65260cb3ae309ea99771fe978d16e053d20be238551fbdf358de9e4b9572）。提交方不得改写目标；S2 提交若附带 Statement.lean，其中的 target 必须表达同一命题。
- **S2（订单）**：提交 Proof.lean：给出 `theorem proof : target := by ...` 的完整证明，其中 target 是由本卡钉死的 DeepMind 目标命题（不得改写；statement_sha256 见卡）。`lake build` exit 0；`#print axioms proof` 只含 propext / Classical.choice / Quot.sound；不得出现 sorryAx。严禁以只写陈述或只做包装的提交冒充本阶段；只有编译通过的判定才闭合。

提交命令：`python tools/lean_stage_check.py EXT-FC-0008 <submission_dir> --root .`
