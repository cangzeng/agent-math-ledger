# EXT-FC-0012 — Bugeaud32.adamczewski_faverjon

- 上游：`google-deepmind/formal-conjectures@ea085ee0475d03a3d69f2dd007a0fb1fcb1ce60a`
- 源文件：`FormalConjectures/Books/BugeaudDistributionModuloOne/Problem10_32.lean` L71-L75
- 类目：`@[expose] public section @[category research solved, AMS 11 68]`
- 忠实性：`strict` — docstring quotes an explicit mathematical statement and the Lean signature was checked against it at intake; verbatim source only, no rewrite
- 许可：Apache-2.0；The Formal Conjectures Authors, google-deepmind/formal-conjectures, https://github.com/google-deepmind/formal-conjectures

## 上游陈述（逐字）

```lean
theorem adamczewski_faverjon {r : ℕ} (b : Fin r → ℕ) (hb : ∀ i, 2 ≤ b i)
    (hind : Nat.MultiplicativelyIndependentFamily b)
    (ξ : Fin r → ℝ) (hauto : ∀ i, IsBroadlyAutomaticInBase (b i) (ξ i))
    (hirr : ∀ i, Irrational (ξ i)) :
    AlgebraicIndependent ℚ ξ
```

## 上游 docstring（逐字）

```
/--
**Adamczewski–Faverjon** [AF20, Conjecture A.3], proved there from Part (i) of Theorem 1.1.
Let $b_1, \dots, b_r$ be multiplicatively independent positive integers, and for every $i$ let
$\xi_i$ be a real number that is automatic in base $b_i$. Then $\xi_1, \dots, \xi_r$ are
algebraically independent over $\mathbb{Q}$, unless one of them is rational.

Two points of fidelity. The hypothesis is the *joint* multiplicative independence of
$b_1, \dots, b_r$ that [AF20] defines on p. 3 (no nonzero integer tuple $(n_i)$ has
$\prod_i b_i^{n_i} = 1$), not the weaker pairwise condition; it is what the proof feeds to
Part (i) of Theorem 1.1, via the multiplicative independence of $1/b_1, \dots, 1/b_r$.
Automaticity is the broad notion that the proof of Conjecture A.3 uses: the base-$b_i$ digits
of $\xi_i$ are $k$-automatic for some $k \ge 2$, which need not be $b_i$.
-/
```

## 验收

- **S1（已由上游给出，不是订单）**：S1 不是本卡的订单：目标陈述由上游 DeepMind 在钉死提交里给出，本卡逐字保存于 source_text_verbatim.lean_statement（sha256=8bd308d0c72c5ee043937a6a1260798f781298bf3e71d1d35871d0a77afa1c22）。提交方不得改写目标；S2 提交若附带 Statement.lean，其中的 target 必须表达同一命题。
- **S2（订单）**：提交 Proof.lean：给出 `theorem proof : target := by ...` 的完整证明，其中 target 是由本卡钉死的 DeepMind 目标命题（不得改写；statement_sha256 见卡）。`lake build` exit 0；`#print axioms proof` 只含 propext / Classical.choice / Quot.sound；不得出现 sorryAx。严禁以只写陈述或只做包装的提交冒充本阶段；只有编译通过的判定才闭合。

提交命令：`python tools/lean_stage_check.py EXT-FC-0012 <submission_dir> --root .`
