# EXT-FC-0041 — Green41.minCopies_set_nonempty

- 上游：`google-deepmind/formal-conjectures@ea085ee0475d03a3d69f2dd007a0fb1fcb1ce60a`
- 源文件：`FormalConjectures/GreensOpenProblems/41.lean` L58-L59
- 类目：`@[category research solved, AMS 51 52]`
- 忠实性：`human-required` — docstring says 'such an S' and refers to the infimum set in minCopies; the quantified condition is not restated in the docstring
- 许可：Apache-2.0；The Formal Conjectures Authors, google-deepmind/formal-conjectures, https://github.com/google-deepmind/formal-conjectures

## 上游陈述（逐字）

```lean
theorem minCopies_set_nonempty (ε : ℝ) (hε : 0 < ε) :
    (coveringCopies ε).Nonempty
```

## 上游 docstring（逐字）

```
/--
[Ma15] proved that for any $\varepsilon > 0$, finitely many rotations of the pyjama set of width
$\varepsilon$ cover the plane. This implies that the set we are taking the infimum over in `minCopies`
is non-empty.
-/
```

## 验收

- **S1（已由上游给出，不是订单）**：S1 不是本卡的订单：目标陈述由上游 DeepMind 在钉死提交里给出，本卡逐字保存于 source_text_verbatim.lean_statement（sha256=f7e75966104b43aa724ca518c6fcf025d6b2dec9ab5e1519dd3965de39d095f4）。提交方不得改写目标；S2 提交若附带 Statement.lean，其中的 target 必须表达同一命题。
- **S2（订单）**：提交 Proof.lean：给出 `theorem proof : target := by ...` 的完整证明，其中 target 是由本卡钉死的 DeepMind 目标命题（不得改写；statement_sha256 见卡）。`lake build` exit 0；`#print axioms proof` 只含 propext / Classical.choice / Quot.sound；不得出现 sorryAx。严禁以只写陈述或只做包装的提交冒充本阶段；只有编译通过的判定才闭合。

提交命令：`python tools/lean_stage_check.py EXT-FC-0041 <submission_dir> --root .`

## 外部复核（不改变本册状态）

- LeftToSolve 已登记 Lean 证明：https://lefttosolve.com/p/Green41.minCopies_set_nonempty（outcome=known，solver=senamakel，proof=https://github.com/GuillaumeBAUD-coder/open-math-agents/pull/2935）
- 口径：外部平台判词不改变本册任何状态；本卡仍为 `ARTIFACT_OPEN`／`S1-UPSTREAM`。
- 复核仍须走 `python tools/lean_stage_check.py EXT-FC-0041 <submission_dir> --root .`；只有本册 `verified_by=lean` 才可闭合，闭合价维持 10.0。
