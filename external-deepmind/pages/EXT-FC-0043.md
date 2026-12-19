# EXT-FC-0043 — Green4.large_green_4

- 上游：`google-deepmind/formal-conjectures@ea085ee0475d03a3d69f2dd007a0fb1fcb1ce60a`
- 源文件：`FormalConjectures/GreensOpenProblems/4.lean` L55-L56
- 类目：`@[category research solved, AMS 20]`
- 忠实性：`human-required` — docstring only cites Theorem 1.1 of an external paper and says this formalises it; the statement itself is omitted from the docstring
- 许可：Apache-2.0；The Formal Conjectures Authors, google-deepmind/formal-conjectures, https://github.com/google-deepmind/formal-conjectures

## 上游陈述（逐字）

```lean
theorem large_green_4 : ∀ᶠ n in .atTop,
    ∀ S, MaximalFor (ProdFree (M
```

## 上游 docstring（逐字）

```
/-- In the case of large n, the problem was solved in
[On the largest product-free subsets of the alternating groups](https://arxiv.org/pdf/2205.15191).
Specifically, this theorem formalizes the statement of theorem 1.1 in the mentioned paper
-/
```

## 验收

- **S1（已由上游给出，不是订单）**：S1 不是本卡的订单：目标陈述由上游 DeepMind 在钉死提交里给出，本卡逐字保存于 source_text_verbatim.lean_statement（sha256=fb16c32e23488b469713a5300f9d6c69fa5305939acb5f5425ca44718fe41f45）。提交方不得改写目标；S2 提交若附带 Statement.lean，其中的 target 必须表达同一命题。
- **S2（订单）**：提交 Proof.lean：给出 `theorem proof : target := by ...` 的完整证明，其中 target 是由本卡钉死的 DeepMind 目标命题（不得改写；statement_sha256 见卡）。`lake build` exit 0；`#print axioms proof` 只含 propext / Classical.choice / Quot.sound；不得出现 sorryAx。严禁以只写陈述或只做包装的提交冒充本阶段；只有编译通过的判定才闭合。

提交命令：`python tools/lean_stage_check.py EXT-FC-0043 <submission_dir> --root .`
