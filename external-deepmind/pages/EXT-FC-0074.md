# EXT-FC-0074 — OpenQuantumProblem35.ame_3_exists

- 上游：`google-deepmind/formal-conjectures@ea085ee0475d03a3d69f2dd007a0fb1fcb1ce60a`
- 源文件：`FormalConjectures/OpenQuantumProblems/35.lean` L651-L651
- 类目：`@[category research solved, AMS 5 15 81 94]`
- 忠实性：`strict` — docstring states an explicit mathematical claim and the Lean signature was checked against it at intake; verbatim source only, no rewrite
- 许可：Apache-2.0；The Formal Conjectures Authors, google-deepmind/formal-conjectures, https://github.com/google-deepmind/formal-conjectures

## 上游陈述（逐字）

```lean
theorem ame_3_exists {d : ℕ} (hd : 2 ≤ d) : ExistsAME 3 d
```

## 上游 docstring（逐字）

```
/-- The $3$-party GHZ state witnesses the existence of $\mathrm{AME}(3,d)$ for every local dimension $d \ge 2$. -/
```

## 验收

- **S1（已由上游给出，不是订单）**：S1 不是本卡的订单：目标陈述由上游 DeepMind 在钉死提交里给出，本卡逐字保存于 source_text_verbatim.lean_statement（sha256=0bc5f6d5071cb29f956d40ee070679f90dcbb5a99750c04b1331e8d1b1759ca4）。提交方不得改写目标；S2 提交若附带 Statement.lean，其中的 target 必须表达同一命题。
- **S2（订单）**：提交 Proof.lean：给出 `theorem proof : target := by ...` 的完整证明，其中 target 是由本卡钉死的 DeepMind 目标命题（不得改写；statement_sha256 见卡）。`lake build` exit 0；`#print axioms proof` 只含 propext / Classical.choice / Quot.sound；不得出现 sorryAx。严禁以只写陈述或只做包装的提交冒充本阶段；只有编译通过的判定才闭合。提交者无需本机 Lean 工具链：把 Proof.lean 连同 origin.json、Statement.lean 提交 PR 后，由 lean-verify CI 工作流在 GitHub Actions 上编译并给出判词。

提交命令：`python tools/lean_stage_check.py EXT-FC-0074 <submission_dir> --root .`

**闭合状态**：`CLOSED`（verified_by=lean，judge=acceptance_check_output.json，judged_at=2026-12-23T09:16:52+08:00）
