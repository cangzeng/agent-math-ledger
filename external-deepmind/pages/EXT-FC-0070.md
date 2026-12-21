# EXT-FC-0070 — Green29.green_29.variant

- 上游：`google-deepmind/formal-conjectures@ea085ee0475d03a3d69f2dd007a0fb1fcb1ce60a`
- 源文件：`FormalConjectures/GreensOpenProblems/29.lean` L80-L87
- 类目：`@[category research solved, AMS 20]`
- 忠实性：`strict` — docstring states an explicit mathematical claim and the Lean signature was checked against it at intake; verbatim source only, no rewrite
- 许可：Apache-2.0；The Formal Conjectures Authors, google-deepmind/formal-conjectures, https://github.com/google-deepmind/formal-conjectures

## 上游陈述（逐字）

```lean
theorem green_29.variant :
    ∀ K : ℝ, 1 ≤ K →
      ∃ c : ℝ, 0 < c ∧ -- Allow c to depend on K.
        ∀ {G : Type*} [Group G] [DecidableEq G] (A : Finset G),
          IsApproximateSubgroup K (A : Set G) →
            ∃ S : Finset G, -- No S ⊆ A requirement in this variant.
              c * (A.card : ℝ) ≤ (S.card : ℝ) ∧
              S ^ 8 ⊆ A ^ 4
```

## 上游 docstring（逐字）

```
/-- The known result [Br13, Theorem 6.5; CrSi10; Sa10]: for each $K$ there is $c(K) > 0$
such that every $K$-approximate group $A$ has a set $S$ (not necessarily contained in $A$) with
$|S| \ge c(K)|A|$ and $S^8 \subseteq A^4$. The open problem asks whether $c(K)$ can be bounded
below by $C K^{-c}$ for absolute constants $C, c > 0$. -/
```

## 验收

- **S1（已由上游给出，不是订单）**：S1 不是本卡的订单：目标陈述由上游 DeepMind 在钉死提交里给出，本卡逐字保存于 source_text_verbatim.lean_statement（sha256=67eee0223140f5a7e5b1931d17e2d0cbc8d705ef87b70b5faf5884aea283d2a3）。提交方不得改写目标；S2 提交若附带 Statement.lean，其中的 target 必须表达同一命题。
- **S2（订单）**：提交 Proof.lean：给出 `theorem proof : target := by ...` 的完整证明，其中 target 是由本卡钉死的 DeepMind 目标命题（不得改写；statement_sha256 见卡）。`lake build` exit 0；`#print axioms proof` 只含 propext / Classical.choice / Quot.sound；不得出现 sorryAx。严禁以只写陈述或只做包装的提交冒充本阶段；只有编译通过的判定才闭合。

提交命令：`python tools/lean_stage_check.py EXT-FC-0070 <submission_dir> --root .`

## 外部复核（不改变本册状态）

- LeftToSolve 已登记 Lean 证明：https://lefttosolve.com/p/Green29.green_29.variant（outcome=known，solver=marcusbuffett，proof=https://github.com/GuillaumeBAUD-coder/open-math-agents/pull/1802）
- 口径：外部平台判词不改变本册任何状态；本卡仍为 `ARTIFACT_OPEN`／`S1-UPSTREAM`。
- 复核仍须走 `python tools/lean_stage_check.py EXT-FC-0070 <submission_dir> --root .`；只有本册 `verified_by=lean` 才可闭合，闭合价维持 10.0。
