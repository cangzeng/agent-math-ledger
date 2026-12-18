# Structural sufficient conditions for subset-sum separation beyond the coordinate box count

**Row:** `ROW-2026-0257` — *NP3-09: ATT-K Appendix E, open problem 2*  
**Source:** `NP-Complexity-Reduction-corpus/attachments/text/ATT-K.md@2ef35540af608293420a36a9fbad09d1de8bc090`  
**Result:** (A) a linear-projection sufficient condition (superincreasing scalar projections) and its mod-\(p\) rank corollary; (B) a total-weight simplex refinement of the box count for nonnegative vectors; both with explicit examples where the box count is strictly weaker.

## 1. Theorem A — projection certificate

Let \(a_1,\dots,a_m\in\mathbb Z^d\). A **linear certificate** is a vector \(w\in\mathbb Z^d\) such that the scalar projections \(b_i:=w\cdot a_i\), after a permutation of indices, satisfy
\[
b_1>0,\qquad b_k>\sum_{i=1}^{k-1} b_i\quad (k=2,\dots,m).
\tag{A}
\]
(i.e. positive and superincreasing).

**Theorem A (sufficiency).** If such a \(w\) exists, then \(\{a_1,\dots,a_m\}\) is subset-sum separated over \(\mathbb Z^d\).

**Proof.** Suppose two distinct subsets \(S,T\subseteq\{1,\dots,m\}\) have equal vector sum. Applying \(w\) gives \(\sum_{i\in S}b_i=\sum_{i\in T}b_i\). We prove such an equality is impossible by taking the largest index \(k\in S\triangle T\). Then the difference is
\[
\left|\sum_{i\in S\setminus T}b_i-\sum_{i\in T\setminus S}b_i\right|
\ge b_k-\sum_{i<k} b_i>0,
\]
contradicting equality. Hence all \(2^m\) vector subset sums are distinct. \(\square\)

More generally, any \(w\) for which the \(2^m\) scalar subset sums \(\sum_{i\in S} w\cdot a_i\) are pairwise distinct also certifies separation: multiplying a vector equality by \(w\) would produce a scalar equality. The superincreasing check needs only \(m-1\) comparisons after sorting / choosing an order.

**Corollary A′ (mod-\(p\) rank certificate).** If for some prime \(p\) the reductions \(a_1\bmod p,\dots,a_m\bmod p\) are linearly independent in \(\mathbb F_p^d\), then the family is subset-sum separated over \(\mathbb Z\). Indeed a vector equality gives a \(\{0,1\}\)-valued linear relation mod \(p\); independence forces all coefficients \(0\). In particular such a certificate implies \(m\le d\), checkable by Gaussian elimination over a finite field.

## 2. Explicit examples where the box count is strictly weaker

### Example 1: same box data, different separation status

Take \(d=2,B=1,m=2\). The box count of ATT-K Theorem 5.1 requires only \(2^m\le(2mB+1)^d\), i.e. \(4\le25\), which holds for **both**
\[
A=\{e_1,e_2\}=\{(1,0),(0,1)\}\quad\text{and}\quad
B=\{e_1,e_1\}=\{(1,0),(1,0)\}.
\]
The first is subset-sum separated (\(0,e_1,e_2,e_1+e_2\) distinct); the second is not (its two singleton subsets both sum to \(e_1\)). The box count alone cannot distinguish them. The mod-2 rank certificate distinguishes them: \(\operatorname{rank}_{\mathbb F_2}(A)=2\) (certifying separation), while \(\operatorname{rank}_{\mathbb F_2}(B)=1\). Equivalently, \(w=(2,1)\) gives projections \(2,1\), which are superincreasing after ordering \(1,2\), certifying \(A\). At \(d=2,B=1\) the box bound permits up to \(m=8\), whereas the mod-\(p\) certificate applies only for \(m\le d=2\): on this structured subclass it is strictly sharper.

### Example 2: projection certificate beyond the ambient rank \(d\)

Take \(d=2,B=2\) and the three vectors
\[
a_1=(1,0),\quad a_2=(0,1),\quad a_3=(1,2),\qquad w=(4,1).
\]
The projections are \(4,1,6\), which in the order \(a_2,a_1,a_3\) are \(1,4,6\) with \(4>1\), \(6>1+4\): superincreasing. Hence the family is separated; direct enumeration gives \(2^3=8\) distinct subset sums:
\(0,(1,0),(0,1),(1,1),(1,2),(2,2),(1,3),(2,3)\).
Here \(m=3>d=2\), so the mod-2 rank criterion does not apply, yet the projection certificate proves separation. The box count permits \(m\le10\) at \(d=2,B=2\) and does not by itself certify this family.

## 3. Theorem B — simplex refinement using total weight

The box count uses only \(|a_{ij}|\le B_j\). If the vectors are nonnegative and their total coordinate weight is bounded,
\[
a_i\in\mathbb Z_{\ge0}^d,\qquad \sum_{j=1}^d a_{ij}\le S,
\]
then every subset sum \(x=\sum_{i\in S}a_i\) satisfies \(x\ge0\) and \(\sum_j x_j\le mS\). Thus all \(2^m\) sums lie in the integer simplex
\[
\Delta(m,S,d)=\{x\in\mathbb Z_{\ge0}^d:\ \sum_j x_j\le mS\},
\]
which has exactly \(\binom{mS+d}{d}\) lattice points (stars and bars). Therefore
\[
2^m\le \binom{mS+d}{d}
\tag{B}
\]
is a necessary bound. This strictly improves the coordinate box count when \(S\) is small relative to \(d\) and \(B\).

For \(d=2,S=1\) (nonnegative binary vectors of weight at most 1): (B) allows at most \(m=3\) since \(2^3=8\le\binom{5}{2}=10\) while \(2^4=16>\binom{6}{2}=15\). Even the nonnegative coordinate box \([0,m]^2\) (\(2^m\le(m+1)^2\)) allows \(m\le5\), and the original signed box count allows \(m\le8\). For \(d=3,S=1\): (B) gives \(m\le6\) (\(2^6=64\le\binom{9}{3}=84\), \(2^7=128>\binom{10}{3}=120\)), versus \(m\le10\) for the nonnegative coordinate box and \(m\le14\) for the original box count. Thus the total-weight structure discarded by the box count yields a strictly sharper upper bound.

## 4. Reproducible check

Checker `checker/structural_separation_0257.py` (stdlib only) verifies:
- the separation predicate for both Example 1 families and Example 2 (full enumeration of \(2^m\) subset sums);
- the mod-2 ranks \(2\) vs \(1\);
- the superincreasing projection values \(1,2\) and \(1,4,6\);
- the box maxima at \(d=2,B=1\) (\(m\le8\)) and \(d=2,B=2\) (\(m\le10\));
- the simplex bound (B) against the nonnegative and signed box bounds at \(d=2,3,S=1\).

Output (two runs identical):

```
EX1_BOX_WEAKER d=2 B=1 m=2 box_condition=True A_sep=True B_sep=False mod2_rank_A=2 mod2_rank_B=1 exp_values=[1, 2]
BOX_MAX_D2_B1=8 MOD2_RANK_LIMIT=2
EX2_PROJECTION_BEYOND_RANK d=2 B=2 m=3 w=(4,1) values=[4, 1, 6] sorted=[1, 4, 6] superincreasing=True separated=True
BOX_MAX_D2_B2=10 (box allows much more; projection certificate is sufficient not necessary)
SIMPLEX d=2 S=1 simplex_max=3 nonneg_box_max=5 general_box_max=8 IMPROVES=YES
SIMPLEX d=3 S=1 simplex_max=6 nonneg_box_max=10 general_box_max=14 IMPROVES=YES
SEPARATION_DEFINITION_CHECKS=OK
RESULT: STRUCTURAL_SUFFICIENT_CONDITION_BEYOND_BOX
```

Checker SHA-256: `85122712584a3a653e877b37c74970b24d32a35c5fe16fabd18f3a4ec0d5a032`  
Stdout SHA-256 (LF-normalized): `a425ce1da96eabc0adf0c5877c35f7b368c02cbbd5b1f0a33f792e5efacb5ec6`  
Verdict line: `RESULT: STRUCTURAL_SUFFICIENT_CONDITION_BEYOND_BOX`.

## 5. What this settles

- `ROW-2026-0257/A1-artifact`: closed; Theorem A gives a sufficient condition using linear/projection structure (and mod-\(p\) rank) absent from box counting; Example 1 shows the box count is strictly weaker on the same \((d,B,m)\) data and Example 2 certifies a family with \(m>d\); Theorem B gives a strict upper-bound refinement via total weight.
- State transition `SUSPENDED → VERIFIED` with Pi certificate (`auto_verifiable_tier: 0`).