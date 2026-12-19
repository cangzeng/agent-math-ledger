# EXT-FC-0053 — Kourovka.«8.8».kourovka_8_8a

- 上游：`google-deepmind/formal-conjectures@ea085ee0475d03a3d69f2dd007a0fb1fcb1ce60a`
- 源文件：`FormalConjectures/Kourovka/8_8.lean` L44-L46
- 类目：`@[category research solved, question, AMS 20]`
- 忠实性：`strict` — docstring states an explicit mathematical claim and the Lean signature was checked against it at intake; verbatim source only, no rewrite
- 许可：Apache-2.0；The Formal Conjectures Authors, google-deepmind/formal-conjectures, https://github.com/google-deepmind/formal-conjectures

## 上游陈述（逐字）

```lean
theorem kourovka_8_8a :
    ∃ (G : Type) (_ : Group G), ¬ IsCyclic G ∧ Group.FG G ∧
      ∃ a : G, ∀ g : G, ∃ n : ℤ, IsConj g (a ^ n)
```

## 上游 docstring（逐字）

```
/--
Does there exist a non-cyclic finitely-generated group $G$ containing an
element $a$ such that every element of $G$ is conjugate to a power of $a$?

Here a power of $a$ means $a^n$ for some $n \in \mathbb{Z}$.

Answered affirmatively by V. S. Guba, Math. USSR-Izv. 29 (1986), 233–277.
-/
```

## 验收

- **S1（已由上游给出，不是订单）**：S1 不是本卡的订单：目标陈述由上游 DeepMind 在钉死提交里给出，本卡逐字保存于 source_text_verbatim.lean_statement（sha256=49a4e1cd41cebaae06f30c6acd40a697295468d0748a9f33fafa649489dad998）。提交方不得改写目标；S2 提交若附带 Statement.lean，其中的 target 必须表达同一命题。
- **S2（订单）**：提交 Proof.lean：给出 `theorem proof : target := by ...` 的完整证明，其中 target 是由本卡钉死的 DeepMind 目标命题（不得改写；statement_sha256 见卡）。`lake build` exit 0；`#print axioms proof` 只含 propext / Classical.choice / Quot.sound；不得出现 sorryAx。严禁以只写陈述或只做包装的提交冒充本阶段；只有编译通过的判定才闭合。

提交命令：`python tools/lean_stage_check.py EXT-FC-0053 <submission_dir> --root .`
