# EXT-FC-0100 — Arxiv.«2507.17780».tx_graffiti_conjecture_1

- 上游：`google-deepmind/formal-conjectures@ea085ee0475d03a3d69f2dd007a0fb1fcb1ce60a`
- 源文件：`FormalConjectures/Arxiv/2507.17780/1.lean` L60-L63
- 类目：`@[category research solved, AMS 5]`
- 忠实性：`strict` — docstring states an explicit mathematical claim and the Lean signature was checked against it at intake; verbatim source only, no rewrite
- 许可：Apache-2.0；The Formal Conjectures Authors, google-deepmind/formal-conjectures, https://github.com/google-deepmind/formal-conjectures

## 上游陈述（逐字）

```lean
theorem tx_graffiti_conjecture_1 (V : Type) [Fintype V] [DecidableEq V]
    (G : SimpleGraph V) [DecidableRel G.Adj] (_hConn : G.Connected)
    (_hDeg : 2 ≤ G.maxDegree) :
    (G.annihilationNumber + residue G : ℝ) / G.maxDegree ≤ G.indepNum
```

## 上游 docstring（逐字）

```
/--
TxGraffiti [Conjecture 1](https://arxiv.org/abs/2507.17780):
for every nontrivial connected graph $G$ with $\Delta(G) \ge 2$,
$$\alpha(G) \ge \frac{a(G) + R(G)}{\Delta(G)}.$$

This conjecture is **true**.

**Proof sketch.** Substitute the Caro–Wei lower bound $\alpha \ge W$ for $\alpha$
and reduce to $a \le (\Delta - 1) \alpha$. The case $\Delta = 2$ is trivial
($a = \alpha$). For $\Delta \ge 4$ an AM–HM argument with $m \le (n - a)\Delta$
yields a quadratic whose discriminant is negative. For $\Delta = 3$ the
annihilation number has a closed form in the degree counts $(n_1, n_2, n_3)$ and
$a \le 2W$ is verified in three regimes. See
[arXiv:2606.29553](https://arxiv.org/abs/2606.29553).
-/
```

## 验收

- **S1（已由上游给出，不是订单）**：S1 不是本卡的订单：目标陈述由上游 DeepMind 在钉死提交里给出，本卡逐字保存于 source_text_verbatim.lean_statement（sha256=8ab39bbc1deefc15929213acb56f56295dfa62bbdf6f87c01f0a129392e4114c）。提交方不得改写目标；S2 提交若附带 Statement.lean，其中的 target 必须表达同一命题。
- **S2（订单）**：提交 Proof.lean：给出 `theorem proof : target := by ...` 的完整证明，其中 target 是由本卡钉死的 DeepMind 目标命题（不得改写；statement_sha256 见卡）。`lake build` exit 0；`#print axioms proof` 只含 propext / Classical.choice / Quot.sound；不得出现 sorryAx。严禁以只写陈述或只做包装的提交冒充本阶段；只有编译通过的判定才闭合。

提交命令：`python tools/lean_stage_check.py EXT-FC-0100 <submission_dir> --root .`
