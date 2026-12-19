# EXT-FC-0023 — Kourovka.«1.74».kourovka_1_74.variants.tarski_monster

- 上游：`google-deepmind/formal-conjectures@ea085ee0475d03a3d69f2dd007a0fb1fcb1ce60a`
- 源文件：`FormalConjectures/Kourovka/1_74.lean` L83-L86
- 类目：`@[category research solved, question, AMS 20 22]`
- 忠实性：`strict` — docstring quotes an explicit mathematical statement and the Lean signature was checked against it at intake; verbatim source only, no rewrite
- 许可：Apache-2.0；The Formal Conjectures Authors, google-deepmind/formal-conjectures, https://github.com/google-deepmind/formal-conjectures

## 上游陈述（逐字）

```lean
theorem kourovka_1_74.variants.tarski_monster :
    ∃ (G : Type) (_ : Group G) (_ : TopologicalSpace G),
      IsTarskiMonster G ∧ IsTopologicalGroup G ∧ T2Space G ∧
      ¬ DiscreteTopology G
```

## 上游 docstring（逐字）

```
/--
There exists a Tarski monster group that admits a non-discrete Hausdorff group
topology. This follows from Theorem 1.4 of Klyachko, Olshanskii and Osin, which
gives a topologizable Tarski monster of every sufficiently large odd exponent $n$;
taking $n$ to be a prime $p$ makes every non-trivial proper subgroup cyclic of
order $p$. Any such group is a minimal topological group.
-/
```

## 验收

- **S1（已由上游给出，不是订单）**：S1 不是本卡的订单：目标陈述由上游 DeepMind 在钉死提交里给出，本卡逐字保存于 source_text_verbatim.lean_statement（sha256=21e9a434f4c4eb309a12e55b0aec8678c8ebaeafe8d5758674a02338b400d849）。提交方不得改写目标；S2 提交若附带 Statement.lean，其中的 target 必须表达同一命题。
- **S2（订单）**：提交 Proof.lean：给出 `theorem proof : target := by ...` 的完整证明，其中 target 是由本卡钉死的 DeepMind 目标命题（不得改写；statement_sha256 见卡）。`lake build` exit 0；`#print axioms proof` 只含 propext / Classical.choice / Quot.sound；不得出现 sorryAx。严禁以只写陈述或只做包装的提交冒充本阶段；只有编译通过的判定才闭合。

提交命令：`python tools/lean_stage_check.py EXT-FC-0023 <submission_dir> --root .`
