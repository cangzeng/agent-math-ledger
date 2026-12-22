# EXT-FC-0089 — Erdos494.erdos_494.variants.product

- 上游：`google-deepmind/formal-conjectures@ea085ee0475d03a3d69f2dd007a0fb1fcb1ce60a`
- 源文件：`FormalConjectures/ErdosProblems/494.lean` L156-L158
- 类目：`@[category research solved, AMS 5]`
- 忠实性：`human-required` — docstring summarizes a counterexample without stating the product-equality target
- 许可：Apache-2.0；The Formal Conjectures Authors, google-deepmind/formal-conjectures, https://github.com/google-deepmind/formal-conjectures

## 上游陈述（逐字）

```lean
theorem erdos_494.variants.product :
    ∃ (A B : Finset ℂ), 3 < A.card ∧ A.card = B.card ∧ (0 : ℂ) ∉ A ∧ (0 : ℂ) ∉ B ∧
      prodMultiset A 3 = prodMultiset B 3 ∧ A ≠ B
```

## 上游 docstring（逐字）

```
/-- A counterexample to the product version of the conjecture for sets of nonzero complex numbers
of size greater than $3$ (by Steinerberger). -/
```

## 验收

- **S1（已由上游给出，不是订单）**：S1 不是本卡的订单：目标陈述由上游 DeepMind 在钉死提交里给出，本卡逐字保存于 source_text_verbatim.lean_statement（sha256=fbd1083283fc22cdd07253089a99b1e9dcdb39eddc4c7864f64f15c32efa7203）。提交方不得改写目标；S2 提交若附带 Statement.lean，其中的 target 必须表达同一命题。
- **S2（订单）**：提交 Proof.lean：给出 `theorem proof : target := by ...` 的完整证明，其中 target 是由本卡钉死的 DeepMind 目标命题（不得改写；statement_sha256 见卡）。`lake build` exit 0；`#print axioms proof` 只含 propext / Classical.choice / Quot.sound；不得出现 sorryAx。严禁以只写陈述或只做包装的提交冒充本阶段；只有编译通过的判定才闭合。

提交命令：`python tools/lean_stage_check.py EXT-FC-0089 <submission_dir> --root .`

**闭合状态**：`CLOSED`（verified_by=lean，judge=acceptance_check_output.json，judged_at=2026-12-22T10:07:53+08:00）

## 外部复核（不改变本册状态）

- LeftToSolve 已登记 Lean 证明：https://lefttosolve.com/p/Erdos494.erdos_494.variants.product（outcome=known，solver=Genbox，proof=https://github.com/GuillaumeBAUD-coder/open-math-agents/pull/43）
- 口径：外部平台判词不改变本册任何状态；本卡仍为 `CLOSED`／`S2-CLOSED`。
- 复核仍须走 `python tools/lean_stage_check.py EXT-FC-0089 <submission_dir> --root .`；只有本册 `verified_by=lean` 才可闭合，闭合价维持 10.0。
