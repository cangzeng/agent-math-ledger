# EXT-FC-0055 — Arxiv.«math.0608009».dixmier_conjecture.variants.poisson_implication

- 上游：`google-deepmind/formal-conjectures@ea085ee0475d03a3d69f2dd007a0fb1fcb1ce60a`
- 源文件：`FormalConjectures/Arxiv/math.0608009/DixmierConjecture.lean` L148-L150
- 类目：`@[category research solved, AMS 14 16 17]`
- 忠实性：`human-required` — docstring names two conjectures without restating either target
- 许可：Apache-2.0；The Formal Conjectures Authors, google-deepmind/formal-conjectures, https://github.com/google-deepmind/formal-conjectures

## 上游陈述（逐字）

```lean
theorem dixmier_conjecture.variants.poisson_implication (n : ℕ)
    (h : ∀ (L : Type) [Field L] [CharZero L], PoissonConjectureFor L n)
    (L : Type) [Field L] [CharZero L] : DixmierConjectureFor L n
```

## 上游 docstring（逐字）

```
/--
If the Poisson conjecture in dimension `n` holds over every field of characteristic zero,
then so does the Dixmier conjecture in dimension `n`. This is $CPC(n, 0) \Longrightarrow
CDC(n, 0)$ in [AvdE07], Theorem 7, where both statements quantify over all fields of
characteristic zero (Notations 5 and 7). The proof reduces to prime characteristic and
uses the Azumaya property of Weyl algebras in characteristic `p`.
-/
```

## 验收

- **S1（已由上游给出，不是订单）**：S1 不是本卡的订单：目标陈述由上游 DeepMind 在钉死提交里给出，本卡逐字保存于 source_text_verbatim.lean_statement（sha256=33737d5b0b02aeabdc013e29eda45ccca28c9eca81b929d644c888e690cf3361）。提交方不得改写目标；S2 提交若附带 Statement.lean，其中的 target 必须表达同一命题。
- **S2（订单）**：提交 Proof.lean：给出 `theorem proof : target := by ...` 的完整证明，其中 target 是由本卡钉死的 DeepMind 目标命题（不得改写；statement_sha256 见卡）。`lake build` exit 0；`#print axioms proof` 只含 propext / Classical.choice / Quot.sound；不得出现 sorryAx。严禁以只写陈述或只做包装的提交冒充本阶段；只有编译通过的判定才闭合。

提交命令：`python tools/lean_stage_check.py EXT-FC-0055 <submission_dir> --root .`
