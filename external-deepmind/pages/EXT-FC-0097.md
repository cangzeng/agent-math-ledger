# EXT-FC-0097 — Arxiv.«2211.15847».periodic_tiling_conjecture

- 上游：`google-deepmind/formal-conjectures@ea085ee0475d03a3d69f2dd007a0fb1fcb1ce60a`
- 源文件：`FormalConjectures/Arxiv/2211.15847/PeriodicTilingConjecture.lean` L149-L151
- 类目：`@[category research solved, AMS 5 52]`
- 忠实性：`human-required` — docstring states the conjecture is false without restating its quantified form
- 许可：Apache-2.0；The Formal Conjectures Authors, google-deepmind/formal-conjectures, https://github.com/google-deepmind/formal-conjectures

## 上游陈述（逐字）

```lean
theorem periodic_tiling_conjecture :
    ¬ ∀ (d : ℕ) (F : Finset (Fin d → ℤ)), (∃ A, Tiles F A) →
      ∃ A, Tiles F A ∧ FullyPeriodic A
```

## 上游 docstring（逐字）

```
/--
**The periodic tiling conjecture** [LW96]: if a finite set $F \subseteq \mathbb{Z}^d$ tiles
$\mathbb{Z}^d$ by translations, then it also tiles $\mathbb{Z}^d$ with a fully periodic
translation set.

It is false. Greenfeld and Tao disproved it in a large dimension $d$
[arxiv/2211.15847]. An internal OpenAI model found a counterexample in dimension three in
September 2026 [OAI26]; see `periodic_tiling_conjecture.variants.dim_three` and OpenAI's Lean
proof.
-/
```

## 验收

- **S1（已由上游给出，不是订单）**：S1 不是本卡的订单：目标陈述由上游 DeepMind 在钉死提交里给出，本卡逐字保存于 source_text_verbatim.lean_statement（sha256=07a5b559caad679dcd98b5e68dc504dbb49176a85a87f0ffab588085e339bfb2）。提交方不得改写目标；S2 提交若附带 Statement.lean，其中的 target 必须表达同一命题。
- **S2（订单）**：提交 Proof.lean：给出 `theorem proof : target := by ...` 的完整证明，其中 target 是由本卡钉死的 DeepMind 目标命题（不得改写；statement_sha256 见卡）。`lake build` exit 0；`#print axioms proof` 只含 propext / Classical.choice / Quot.sound；不得出现 sorryAx。严禁以只写陈述或只做包装的提交冒充本阶段；只有编译通过的判定才闭合。

提交命令：`python tools/lean_stage_check.py EXT-FC-0097 <submission_dir> --root .`
