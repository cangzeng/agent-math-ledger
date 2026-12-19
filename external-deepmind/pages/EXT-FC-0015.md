# EXT-FC-0015 — Erdos325.erdos_325.variants.wooley

- 上游：`google-deepmind/formal-conjectures@ea085ee0475d03a3d69f2dd007a0fb1fcb1ce60a`
- 源文件：`FormalConjectures/ErdosProblems/325.lean` L65-L67
- 类目：`@[category research solved, AMS 11]`
- 忠实性：`strict` — docstring quotes an explicit mathematical statement and the Lean signature was checked against it at intake; verbatim source only, no rewrite
- 许可：Apache-2.0；The Formal Conjectures Authors, google-deepmind/formal-conjectures, https://github.com/google-deepmind/formal-conjectures

## 上游陈述（逐字）

```lean
theorem erdos_325.variants.wooley :
    (fun x : ℕ => (x : ℝ) ^ (0.91709477 : ℝ)) =O[atTop]
      (fun x => (cardIsSumThreePowerBelow 3 x : ℝ))
```

## 上游 docstring（逐字）

```
/--
For $k = 3$, the best known is due to Wooley [Wo15], who proved
$f_{3, 3}(x) \gg x^{0.91709477}$.

[Wo15] Wooley, Trevor D., Sums of three cubes, II. Acta Arith. (2015), 73-100.
-/
```

## 验收

- **S1（已由上游给出，不是订单）**：S1 不是本卡的订单：目标陈述由上游 DeepMind 在钉死提交里给出，本卡逐字保存于 source_text_verbatim.lean_statement（sha256=c1f2106888cb0c905f418d437dd04fd476852c3126b1e7d2cdb6ed68ce65fa5c）。提交方不得改写目标；S2 提交若附带 Statement.lean，其中的 target 必须表达同一命题。
- **S2（订单）**：提交 Proof.lean：给出 `theorem proof : target := by ...` 的完整证明，其中 target 是由本卡钉死的 DeepMind 目标命题（不得改写；statement_sha256 见卡）。`lake build` exit 0；`#print axioms proof` 只含 propext / Classical.choice / Quot.sound；不得出现 sorryAx。严禁以只写陈述或只做包装的提交冒充本阶段；只有编译通过的判定才闭合。

提交命令：`python tools/lean_stage_check.py EXT-FC-0015 <submission_dir> --root .`
