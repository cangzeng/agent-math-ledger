# EXT-FC-0003 — HasseWeil.exists_hasAnalyticContinuation_rat

- 上游：`google-deepmind/formal-conjectures@ea085ee0475d03a3d69f2dd007a0fb1fcb1ce60a`
- 源文件：`FormalConjectures/Wikipedia/HasseWeil.lean` L113-L114
- 类目：`@[category research solved, AMS 11 14]`
- 忠实性：`strict` — docstring quotes an explicit mathematical statement and the Lean signature was checked against it at intake; verbatim source only, no rewrite
- 许可：Apache-2.0；The Formal Conjectures Authors, google-deepmind/formal-conjectures, https://github.com/google-deepmind/formal-conjectures

## 上游陈述（逐字）

```lean
theorem exists_hasAnalyticContinuation_rat (E : WeierstrassCurve ℚ) [E.IsElliptic] :
    ∃ L, HasAnalyticContinuation E L
```

## 上游 docstring（逐字）

```
/-- The **Hasse--Weil conjecture** over $\mathbb{Q}$: the $L$-series of an elliptic curve over
$\mathbb{Q}$ has an analytic continuation to $\mathbb{C}$. This follows from the modularity
theorem, see [Wikipedia]. -/
```

## 验收

- **S1（已由上游给出，不是订单）**：S1 不是本卡的订单：目标陈述由上游 DeepMind 在钉死提交里给出，本卡逐字保存于 source_text_verbatim.lean_statement（sha256=d1be1b62da263c8dd29d918eb83df2ba3abe89edfdbb164e3a9ccfa5184c41ef）。提交方不得改写目标；S2 提交若附带 Statement.lean，其中的 target 必须表达同一命题。
- **S2（订单）**：提交 Proof.lean：给出 `theorem proof : target := by ...` 的完整证明，其中 target 是由本卡钉死的 DeepMind 目标命题（不得改写；statement_sha256 见卡）。`lake build` exit 0；`#print axioms proof` 只含 propext / Classical.choice / Quot.sound；不得出现 sorryAx。严禁以只写陈述或只做包装的提交冒充本阶段；只有编译通过的判定才闭合。

提交命令：`python tools/lean_stage_check.py EXT-FC-0003 <submission_dir> --root .`
