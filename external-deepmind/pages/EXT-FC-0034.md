# EXT-FC-0034 — Arxiv.«2001.02665».kotzig_conjecture_large

- 上游：`google-deepmind/formal-conjectures@ea085ee0475d03a3d69f2dd007a0fb1fcb1ce60a`
- 源文件：`FormalConjectures/Arxiv/2001.02665/RingelConjecture.lean` L72-L78
- 类目：`@[category research solved, AMS 5]`
- 忠实性：`strict` — docstring quotes an explicit mathematical statement and the Lean signature was checked against it at intake; verbatim source only, no rewrite
- 许可：Apache-2.0；The Formal Conjectures Authors, google-deepmind/formal-conjectures, https://github.com/google-deepmind/formal-conjectures

## 上游陈述（逐字）

```lean
theorem kotzig_conjecture_large :
    ∀ᶠ (n : ℕ) in Filter.atTop, ∀ {V : Type} [Finite V] (T : SimpleGraph V),
      T.IsTree → T.edgeSet.ncard = n →
      ∃ f : Fin (2 * n + 1) → (V ↪ Fin (2 * n + 1)),
        (∀ i v, f i v = f 0 v + i) ∧
        Pairwise (fun i j => Disjoint (T.map (f i)).edgeSet (T.map (f j)).edgeSet) ∧
        ⨆ i, T.map (f i) = (⊤ : SimpleGraph (Fin (2 * n + 1)))
```

## 上游 docstring（逐字）

```
/--
For all sufficiently large $n$, the complete graph $K_{2n+1}$ decomposes into
$2n+1$ edge-disjoint copies of any tree $T$ with $n$ edges via cyclic shifts of a single
embedding.

The $2n+1$ copies are $f_0, f_1, \dots, f_{2n}$ where $f_i(v) = f_0(v) + i$ for all vertices
$v$ — that is, each copy is obtained by adding $i \pmod{2n+1}$ to every vertex of the
base copy. This is strictly stronger than `ringel_conjecture_large`.

Kotzig conjectured this holds for all $n$; see `Paper/KotzigConjecture.lean`. Montgomery,
Pokrovskiy, and Sudakov prove it for all sufficiently large $n$.
-/
```

## 验收

- **S1（已由上游给出，不是订单）**：S1 不是本卡的订单：目标陈述由上游 DeepMind 在钉死提交里给出，本卡逐字保存于 source_text_verbatim.lean_statement（sha256=5fb4e945d7c7bfec5f83d4cd323eaaba88c7ae9bb4da5b34db94f4a4e6e3923d）。提交方不得改写目标；S2 提交若附带 Statement.lean，其中的 target 必须表达同一命题。
- **S2（订单）**：提交 Proof.lean：给出 `theorem proof : target := by ...` 的完整证明，其中 target 是由本卡钉死的 DeepMind 目标命题（不得改写；statement_sha256 见卡）。`lake build` exit 0；`#print axioms proof` 只含 propext / Classical.choice / Quot.sound；不得出现 sorryAx。严禁以只写陈述或只做包装的提交冒充本阶段；只有编译通过的判定才闭合。

提交命令：`python tools/lean_stage_check.py EXT-FC-0034 <submission_dir> --root .`
