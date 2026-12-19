# EXT-FC-0002 — SatoTateConjecture.satoTate_conjecture

- 上游：`google-deepmind/formal-conjectures@ea085ee0475d03a3d69f2dd007a0fb1fcb1ce60a`
- 源文件：`FormalConjectures/Wikipedia/SatoTateConjecture.lean` L169-L177
- 类目：`@[category research solved, AMS 11 14]`
- 忠实性：`strict` — docstring quotes an explicit mathematical statement and the Lean signature was checked against it at intake; verbatim source only, no rewrite
- 许可：Apache-2.0；The Formal Conjectures Authors, google-deepmind/formal-conjectures, https://github.com/google-deepmind/formal-conjectures

## 上游陈述（逐字）

```lean
theorem satoTate_conjecture
    (E : WeierstrassCurve ℚ) [E.IsElliptic] (hCM : ¬ HasCM E)
    (a b : ℝ) (ha : -1 ≤ a) (hab : a ≤ b) (hb : b ≤ 1) :
    Filter.Tendsto
      (fun N : ℕ ↦
        (primeCountInInterval E a b N : ℝ) /
          ((Nat.primesBelow N).card : ℝ))
      Filter.atTop
      (nhds (satoTateMeasure a b))
```

## 上游 docstring（逐字）

```
/-- **The Sato–Tate conjecture**: for a non-CM elliptic curve $E$ over $\mathbb{Q}$ and
$-1 \le a \le b \le 1$, the proportion of primes $p < N$ whose normalized coefficient
belongs to $[a,b]$ tends to
$$
\frac{2}{\pi}\int_a^b \sqrt{1-x^2}\,dx
$$
as $N \to \infty$.

The finitely many primes where the supplied equation fails to have integral
coefficients and nonsingular reduction do not affect this limit.

Established through the work of Clozel–Harris–Taylor [CHT08], Taylor [Tay08],
Harris–Shepherd-Barron–Taylor [HST10], and
Barnet-Lamb–Geraghty–Harris–Taylor [BGHT11]. -/
```

## 验收

- **S1（已由上游给出，不是订单）**：S1 不是本卡的订单：目标陈述由上游 DeepMind 在钉死提交里给出，本卡逐字保存于 source_text_verbatim.lean_statement（sha256=e479104dbd0f2c5c5915113afb97c0b6f9e72b31fdb9d0f52daa613a97d44937）。提交方不得改写目标；S2 提交若附带 Statement.lean，其中的 target 必须表达同一命题。
- **S2（订单）**：提交 Proof.lean：给出 `theorem proof : target := by ...` 的完整证明，其中 target 是由本卡钉死的 DeepMind 目标命题（不得改写；statement_sha256 见卡）。`lake build` exit 0；`#print axioms proof` 只含 propext / Classical.choice / Quot.sound；不得出现 sorryAx。严禁以只写陈述或只做包装的提交冒充本阶段；只有编译通过的判定才闭合。

提交命令：`python tools/lean_stage_check.py EXT-FC-0002 <submission_dir> --root .`
