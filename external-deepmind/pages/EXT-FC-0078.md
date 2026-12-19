# EXT-FC-0078 — WrittenOnTheWallII.GraphConjecture16.conjecture16

- 上游：`google-deepmind/formal-conjectures@ea085ee0475d03a3d69f2dd007a0fb1fcb1ce60a`
- 源文件：`FormalConjectures/WrittenOnTheWallII/GraphConjecture16.lean` L45-L46
- 类目：`@[category research solved, AMS 5]`
- 忠实性：`strict` — docstring states an explicit mathematical claim and the Lean signature was checked against it at intake; verbatim source only, no rewrite
- 许可：Apache-2.0；The Formal Conjectures Authors, google-deepmind/formal-conjectures, https://github.com/google-deepmind/formal-conjectures

## 上游陈述（逐字）

```lean
theorem conjecture16 (G : SimpleGraph α) (h : G.Connected) :
    letI maxL
```

## 上游 docstring（逐字）

```
/--
WOWII [Conjecture 16](http://cms.dt.uh.edu/faculty/delavinae/research/wowII/)

For a simple connected graph `G`, the size `b(G)` of a largest induced bipartite subgraph
satisfies `b(G) ≥ 2 * (rad(G) - 1) + max_{v ∈ V} l(v)`, where `rad(G)` is the radius
of `G` (the minimum eccentricity) and `l(v) = indepNeighborsCard G v` is the independence
number of the neighbourhood of `v`.
-/
```

## 验收

- **S1（已由上游给出，不是订单）**：S1 不是本卡的订单：目标陈述由上游 DeepMind 在钉死提交里给出，本卡逐字保存于 source_text_verbatim.lean_statement（sha256=fbdd4867ca9edfdaeb65dfce968f84bd6e5fba1f333c6309fee9b2ffeaef5981）。提交方不得改写目标；S2 提交若附带 Statement.lean，其中的 target 必须表达同一命题。
- **S2（订单）**：提交 Proof.lean：给出 `theorem proof : target := by ...` 的完整证明，其中 target 是由本卡钉死的 DeepMind 目标命题（不得改写；statement_sha256 见卡）。`lake build` exit 0；`#print axioms proof` 只含 propext / Classical.choice / Quot.sound；不得出现 sorryAx。严禁以只写陈述或只做包装的提交冒充本阶段；只有编译通过的判定才闭合。

提交命令：`python tools/lean_stage_check.py EXT-FC-0078 <submission_dir> --root .`
