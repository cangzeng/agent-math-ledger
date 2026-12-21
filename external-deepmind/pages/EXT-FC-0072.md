# EXT-FC-0072 — WeaklyFirstCountable.CH.existsWeaklyFirstCountableCompactNotFirstCountable

- 上游：`google-deepmind/formal-conjectures@ea085ee0475d03a3d69f2dd007a0fb1fcb1ce60a`
- 源文件：`FormalConjectures/Paper/WeaklyFirstCountable.lean` L135-L139
- 类目：`@[category research solved, AMS 54]`
- 忠实性：`human-required` — docstring says "such a space" without restating the topology target
- 许可：Apache-2.0；The Formal Conjectures Authors, google-deepmind/formal-conjectures, https://github.com/google-deepmind/formal-conjectures

## 上游陈述（逐字）

```lean
theorem CH.existsWeaklyFirstCountableCompactNotFirstCountable
    [Fact (ℵ₁ = 𝔠)] :
    ∃ (X : Type) (_ : TopologicalSpace X),
      WeaklyFirstCountableTopology X ∧ CompactSpace X ∧ T2Space X ∧
        ¬ FirstCountableTopology X
```

## 上游 docstring（逐字）

```
/-- Under CH, such a space (for Problem 3 in [Ar2013]) exists as
constructed in [Ya1976] by Yakovlev. -/
```

## 验收

- **S1（已由上游给出，不是订单）**：S1 不是本卡的订单：目标陈述由上游 DeepMind 在钉死提交里给出，本卡逐字保存于 source_text_verbatim.lean_statement（sha256=ae3f72aabc88098d9b455ce215b0805d9e7487d4f3739fee564678dfa5b24d88）。提交方不得改写目标；S2 提交若附带 Statement.lean，其中的 target 必须表达同一命题。
- **S2（订单）**：提交 Proof.lean：给出 `theorem proof : target := by ...` 的完整证明，其中 target 是由本卡钉死的 DeepMind 目标命题（不得改写；statement_sha256 见卡）。`lake build` exit 0；`#print axioms proof` 只含 propext / Classical.choice / Quot.sound；不得出现 sorryAx。严禁以只写陈述或只做包装的提交冒充本阶段；只有编译通过的判定才闭合。

提交命令：`python tools/lean_stage_check.py EXT-FC-0072 <submission_dir> --root .`

## 外部复核（不改变本册状态）

- LeftToSolve 已登记 Lean 证明：https://lefttosolve.com/p/WeaklyFirstCountable.CH.existsWeaklyFirstCountableCompactNotFirstCountable（outcome=known，solver=minimumnz，proof=https://github.com/lefttosolve2/open-math-agents/pull/4322）
- 口径：外部平台判词不改变本册任何状态；本卡仍为 `ARTIFACT_OPEN`／`S1-UPSTREAM`。
- 复核仍须走 `python tools/lean_stage_check.py EXT-FC-0072 <submission_dir> --root .`；只有本册 `verified_by=lean` 才可闭合，闭合价维持 10.0。
