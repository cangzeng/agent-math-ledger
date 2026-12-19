# EXT-FC-0093 — Arxiv.«1103.3808».problem_11.parts.ii

- 上游：`google-deepmind/formal-conjectures@ea085ee0475d03a3d69f2dd007a0fb1fcb1ce60a`
- 源文件：`FormalConjectures/Arxiv/1103.3808/MultipleErgodicAverages.lean` L69-L73
- 类目：`@[category research solved, AMS 28 37]`
- 忠实性：`strict` — docstring states an explicit mathematical claim and the Lean signature was checked against it at intake; verbatim source only, no rewrite
- 许可：Apache-2.0；The Formal Conjectures Authors, google-deepmind/formal-conjectures, https://github.com/google-deepmind/formal-conjectures

## 上游陈述（逐字）

```lean
theorem problem_11.parts.ii {X : Type*} [MeasurableSpace X] (μ : Measure X)
    [IsProbabilityMeasure μ] (T : X ≃ᵐ X) (hT : MeasurePreserving T μ μ)
    (f g : X → ℂ) (hf : MemLp f ⊤ μ) (hg : MemLp g ⊤ μ) :
    ∀ᵐ x ∂μ, ∃ L : ℂ, Tendsto (fun N : ℕ ↦ (N : ℂ)⁻¹ *
      ∑ n ∈ Finset.Icc 1 N, f ((⇑T)^[n] x) * g ((⇑T)^[n ^ 2] x)) atTop (𝓝 L)
```

## 上游 docstring（逐字）

```
/--
**Problem 11, second average.** Let $(X, \mathcal{X}, \mu, T)$ be a system and
$f, g \in L^\infty(\mu)$ be functions. Show that the averages
$$\frac{1}{N} \sum_{n=1}^{N} f(T^n x) \cdot g(T^{n^2} x)$$
converge pointwise almost everywhere.

This was proved by Krause, Mirek and Tao [KMT22, Theorem 1.17 (ii)]. Their theorem covers every
polynomial $P \in \mathbb{Z}[n]$ of degree at least $2$ in place of $n^2$.
-/
```

## 验收

- **S1（已由上游给出，不是订单）**：S1 不是本卡的订单：目标陈述由上游 DeepMind 在钉死提交里给出，本卡逐字保存于 source_text_verbatim.lean_statement（sha256=0a329b790c109e0f057c57e1d86d41a1b0c4b2f9aadd19cbeb264970cf3b8e89）。提交方不得改写目标；S2 提交若附带 Statement.lean，其中的 target 必须表达同一命题。
- **S2（订单）**：提交 Proof.lean：给出 `theorem proof : target := by ...` 的完整证明，其中 target 是由本卡钉死的 DeepMind 目标命题（不得改写；statement_sha256 见卡）。`lake build` exit 0；`#print axioms proof` 只含 propext / Classical.choice / Quot.sound；不得出现 sorryAx。严禁以只写陈述或只做包装的提交冒充本阶段；只有编译通过的判定才闭合。

提交命令：`python tools/lean_stage_check.py EXT-FC-0093 <submission_dir> --root .`
