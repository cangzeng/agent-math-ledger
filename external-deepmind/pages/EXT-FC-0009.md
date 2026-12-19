# EXT-FC-0009 — SerreMultiplicityConjectures.intersectionMultiplicity_eq_zero_of_lt

- 上游：`google-deepmind/formal-conjectures@ea085ee0475d03a3d69f2dd007a0fb1fcb1ce60a`
- 源文件：`FormalConjectures/Wikipedia/SerreMultiplicityConjectures.lean` L96-L98
- 类目：`@[category research solved, AMS 13 14]`
- 忠实性：`strict` — docstring quotes an explicit mathematical statement and the Lean signature was checked against it at intake; verbatim source only, no rewrite
- 许可：Apache-2.0；The Formal Conjectures Authors, google-deepmind/formal-conjectures, https://github.com/google-deepmind/formal-conjectures

## 上游陈述（逐字）

```lean
theorem intersectionMultiplicity_eq_zero_of_lt (h : IsFiniteLength R (M ⊗[R] N))
    (hdim : Module.supportDim R M + Module.supportDim R N < ringKrullDim R) :
    intersectionMultiplicity R M N = 0
```

## 上游 docstring（逐字）

```
/--
**Vanishing.** Let $R$ be a regular local ring and let $M$, $N$ be finitely generated
$R$-modules such that $M \otimes_R N$ has finite length. If $\dim M + \dim N < \dim R$, then
$\chi(M, N) = 0$. Conjectured by Serre and proved by Roberts [Ro85] and, independently, by
Gillet and Soulé [GS87].
-/
```

## 验收

- **S1（已由上游给出，不是订单）**：S1 不是本卡的订单：目标陈述由上游 DeepMind 在钉死提交里给出，本卡逐字保存于 source_text_verbatim.lean_statement（sha256=6163108cbebcc0296f3a6649a3965e00899dff379be3d524be10b1f94966f1fa）。提交方不得改写目标；S2 提交若附带 Statement.lean，其中的 target 必须表达同一命题。
- **S2（订单）**：提交 Proof.lean：给出 `theorem proof : target := by ...` 的完整证明，其中 target 是由本卡钉死的 DeepMind 目标命题（不得改写；statement_sha256 见卡）。`lake build` exit 0；`#print axioms proof` 只含 propext / Classical.choice / Quot.sound；不得出现 sorryAx。严禁以只写陈述或只做包装的提交冒充本阶段；只有编译通过的判定才闭合。

提交命令：`python tools/lean_stage_check.py EXT-FC-0009 <submission_dir> --root .`
