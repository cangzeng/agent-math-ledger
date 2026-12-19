# EXT-FC-0024 — LocalUniformization.local_uniformization_of_trdeg_le_three

- 上游：`google-deepmind/formal-conjectures@ea085ee0475d03a3d69f2dd007a0fb1fcb1ce60a`
- 源文件：`FormalConjectures/Wikipedia/LocalUniformization.lean` L153-L156
- 类目：`@[category research solved, AMS 12 13 14]`
- 忠实性：`strict` — docstring quotes an explicit mathematical statement and the Lean signature was checked against it at intake; verbatim source only, no rewrite
- 许可：Apache-2.0；The Formal Conjectures Authors, google-deepmind/formal-conjectures, https://github.com/google-deepmind/formal-conjectures

## 上游陈述（逐字）

```lean
theorem local_uniformization_of_trdeg_le_three (k F : Type*) [Field k] [Field F] [Algebra k F]
    [Algebra.EssFiniteType k F] (𝒪 : ValuationSubring F)
    (hk : ∀ x : k, algebraMap k F x ∈ 𝒪) (hF : Algebra.trdeg k F ≤ 3) :
    𝒪.HasLocalUniformization k
```

## 上游 docstring（逐字）

```
/--
Local uniformization holds in transcendence degree at most three over any field. In
characteristic zero this is [Zar1940]. In positive characteristic, surfaces are [Abh1956];
threefolds over an algebraically closed field of characteristic $p > 5$ are [Abh1966],
simplified in [Cut2009]; and the remaining characteristics $2, 3, 5$ are [CP2008] and [CP2009],
for quasi-projective threefolds over a field $k$ with $[k : k^p] < \infty$. It follows in the
generality stated here from [CP2019], Theorem 1.1, which resolves the singularities of every
reduced separated Noetherian quasi-excellent scheme of dimension at most three in any
characteristic: the centre of $\mathcal{O}$ on a resolution of a proper model of $F \mid k$ is a
regular point.
-/
```

## 验收

- **S1（已由上游给出，不是订单）**：S1 不是本卡的订单：目标陈述由上游 DeepMind 在钉死提交里给出，本卡逐字保存于 source_text_verbatim.lean_statement（sha256=5ec78fee196d3dbe9a9b9509e02922ce1fec1bf2d9f9998cb56f0a0b82b46123）。提交方不得改写目标；S2 提交若附带 Statement.lean，其中的 target 必须表达同一命题。
- **S2（订单）**：提交 Proof.lean：给出 `theorem proof : target := by ...` 的完整证明，其中 target 是由本卡钉死的 DeepMind 目标命题（不得改写；statement_sha256 见卡）。`lake build` exit 0；`#print axioms proof` 只含 propext / Classical.choice / Quot.sound；不得出现 sorryAx。严禁以只写陈述或只做包装的提交冒充本阶段；只有编译通过的判定才闭合。

提交命令：`python tools/lean_stage_check.py EXT-FC-0024 <submission_dir> --root .`
