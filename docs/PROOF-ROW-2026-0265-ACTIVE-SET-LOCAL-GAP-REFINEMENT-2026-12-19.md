# ROW-2026-0265 / QBS-06 — Active-set closed formula sharpening the Theorem 4(c) local-gap bound

**Source.** Boundary Sieve E, §8.1 Question two; §3.3 Theorem 4(c)–(d), Example 3.4.
**Claim class.** Pi (proof + reproducible exact-arithmetic check).
**Verdict line.** `RESULT: ACTIVE_SET_REFINED_LOCAL_GAP_BOUND`.
**Checker.** `checker/local_gap_active_sets_0265.py` (stdlib only, exact `fractions.Fraction`, deterministic).

## 0. Setting

Let \(W=\{w_0,\dots,w_{K-1}\}\subset \mathbb R_{\ge0}^m\) be finite, let
\(\beta,\beta'\in\mathbb R_{>0}^m\), and define

\[
g(\beta)=\min_{0\le k<K}\langle w_k,\beta\rangle,\qquad
A(\beta)=\arg\min_{0\le k<K}\langle w_k,\beta\rangle .
\]

For each index \(j\), define the slack

\[
s_\beta(j)=\langle w_j,\beta\rangle-g(\beta)\ge 0,
\]

so \(s_\beta(j)=0\iff j\in A(\beta)\). When \(A(\beta)\ne\{0,\dots,K-1\}\), the local suboptimality gap is

\[
\delta(\beta)=\min_{j\notin A(\beta)}s_\beta(j)>0,
\]

and \(\delta(\beta)=+\infty\) if all indices are active. Assume throughout that

\[
A:=A(\beta),\qquad B:=A(\beta'),\qquad A\cap B=\varnothing .
\]

Both \(A,B\) are nonempty, and because they are disjoint neither is the full index set; hence both \(\delta(\beta)\) and \(\delta(\beta')\) are finite. The defect is

\[
D(\beta,\beta')=g(\beta+\beta')-g(\beta)-g(\beta') .
\]

Theorem 4(c) of Boundary Sieve E states \(D\ge\min\{\delta(\beta),\delta(\beta')\}\).

## 1. Exact slack decomposition

**Lemma 1.** For all finite \(W\) and all \(\beta,\beta'>0\),

\[
D(\beta,\beta')=\min_{0\le j<K}\bigl(s_\beta(j)+s_{\beta'}(j)\bigr).
\tag{1}
\]

**Proof.** By definition of \(g\) as a minimum of linear forms,

\[
g(\beta+\beta')
=\min_j\bigl(\langle w_j,\beta\rangle+\langle w_j,\beta'\rangle\bigr)
=\min_j\bigl(g(\beta)+s_\beta(j)+g(\beta')+s_{\beta'}(j)\bigr)
=g(\beta)+g(\beta')+\min_j\bigl(s_\beta(j)+s_{\beta'}(j)\bigr).
\]

Rearranging gives (1). \(\square\)

## 2. Closed active-set refinement

Define the two **cross-gaps between the active sets** and the refined bound

\[
\alpha:=\min_{a\in A}s_{\beta'}(a),\qquad
\gamma:=\min_{b\in B}s_\beta(b),
\tag{2}
\]

\[
L(\beta,\beta'):=\min\bigl\{\alpha,\ \gamma,\ \delta(\beta)+\delta(\beta')\bigr\}.
\tag{3}
\]

Both \(\alpha\) and \(\gamma\) are explicit closed formulas in the two active sets and the weight vector: \(\alpha\) evaluates the \(\beta'\)-slacks on \(A\), and \(\gamma\) evaluates the \(\beta\)-slacks on \(B\).

**Theorem 2 (active-set refinement of Theorem 4(c)).** If \(A\cap B=\varnothing\), then

\[
D(\beta,\beta')\ \ge\ L(\beta,\beta')
=\min\bigl\{\min_{a\in A}s_{\beta'}(a),\ \min_{b\in B}s_\beta(b),\ \delta(\beta)+\delta(\beta')\bigr\}
\ \ge\ \min\{\delta(\beta),\delta(\beta')\}.
\tag{4}
\]

Moreover, with \(C=\{0,\dots,K-1\}\setminus(A\cup B)\) and

\[
m_C:=\min_{j\in C}\bigl(s_\beta(j)+s_{\beta'}(j)\bigr)
\quad (m_C:=+\infty\ \text{if }C=\varnothing),
\]

there is the exact identity

\[
D(\beta,\beta')=\min\{\alpha,\ \gamma,\ m_C\}.
\tag{5}
\]

**Proof.** Partition all indices into \(A\), \(B\), and \(C\).

- If \(j\in A\), then \(s_\beta(j)=0\) and \(s_{\beta'}(j)\ge0\), so the summand in (1) lies in the set whose minimum is \(\alpha\); in particular the minimum over \(A\) is exactly \(\alpha\).
- If \(j\in B\), symmetrically the minimum over \(B\) is exactly \(\gamma\).
- If \(j\in C\), then \(j\notin A\) and \(j\notin B\), hence by definition of the local gaps \(s_\beta(j)\ge\delta(\beta)\) and \(s_{\beta'}(j)\ge\delta(\beta')\), so every summand over \(C\) is at least \(\delta(\beta)+\delta(\beta')\), and their minimum is \(m_C\ge\delta(\beta)+\delta(\beta')\).

Taking the minimum of the three blocks in (1) gives (5) and the first inequality of (4). Since \(a\in A\) and \(A\cap B=\varnothing\) imply \(a\notin B\), we have \(s_{\beta'}(a)\ge\delta(\beta')\), hence \(\alpha\ge\delta(\beta')\); similarly \(\gamma\ge\delta(\beta)\). Also \(\delta(\beta)+\delta(\beta')\ge\min\{\delta(\beta),\delta(\beta')\}\). Therefore every term in the outer minimum in (4) is at least \(\min\{\delta(\beta),\delta(\beta')\}\), proving the second inequality. \(\square\)

**Corollary 3 (K = 2 reduces to Theorem 4(d)).** If \(K=2\) and \(A\cap B=\varnothing\), then \(A=\{a\}\), \(B=\{b\}\), \(C=\varnothing\), and

\[
\alpha=s_{\beta'}(a)=\delta(\beta'),\qquad
\gamma=s_\beta(b)=\delta(\beta),
\]

so Theorem 2 collapses to \(D=\min\{\delta(\beta),\delta(\beta')\}\), exactly Theorem 4(d). Thus (4) is an extension, not a conflicting replacement, of the two-form case.

## 3. Sharpness for every K >= 3

**Theorem 4 (attainment of the refined bound for all K >= 3).** Fix \(K\ge3\) and \(m=2\). Let

\[
\beta=(2,1),\qquad \beta'=(1,2),
\]

and define \(W\) with \(K\) distinct nonnegative weights by

\[
w_0=(0,2),\qquad w_1=(2,0),\qquad u_1=(1,1),\qquad
u_r=\bigl(1,\,1+\tfrac1r\bigr)\quad (r=2,\dots,K-2),
\]

where the last family is empty when \(K=3\); set \(W=\{w_0,w_1\}\cup\{u_1,\dots,u_{K-2}\}\). Then

\[
A(\beta)=\{0\},\qquad A(\beta')=\{1\},\qquad A(\beta)\cap A(\beta')=\varnothing,
\]

and

\[
\delta(\beta)=\delta(\beta')=1,\qquad
\alpha=\gamma=2,\qquad
D(\beta,\beta')=L(\beta,\beta')=2.
\tag{6}
\]

**Proof.** Evaluate every weight at \(\beta=(2,1)\):

\[
\langle w_0,\beta\rangle=2,\quad \langle w_1,\beta\rangle=4,\quad
\langle u_1,\beta\rangle=3,\quad
\langle u_r,\beta\rangle=2+1+\tfrac1r=3+\tfrac1r\ (r\ge2).
\]

Hence \(g(\beta)=2\), \(A(\beta)=\{0\}\), and the next smallest value is \(3\), so \(\delta(\beta)=1\). At \(\beta'=(1,2)\):

\[
\langle w_0,\beta'\rangle=4,\quad \langle w_1,\beta'\rangle=2,\quad
\langle u_1,\beta'\rangle=3,\quad
\langle u_r,\beta'\rangle=1+2+\tfrac2r=3+\tfrac2r\ (r\ge2),
\]

so \(g(\beta')=2\), \(A(\beta')=\{1\}\), and \(\delta(\beta')=1\). The cross-gaps are

\[
\alpha=s_{\beta'}(0)=4-2=2,\qquad
\gamma=s_\beta(1)=4-2=2.
\]

At \(\beta+\beta'=(3,3)\),

\[
\langle w_0,\beta+\beta'\rangle=\langle w_1,\beta+\beta'\rangle=\langle u_1,\beta+\beta'\rangle=6,
\quad
\langle u_r,\beta+\beta'\rangle=3+3+\tfrac3r=6+\tfrac3r\ (r\ge2).
\]

Thus \(g(\beta+\beta')=6\) and

\[
D=6-2-2=2,\qquad
L=\min\{2,\,2,\,1+1\}=2,
\]

which proves (6) and sharpness of (4) for every \(K\ge3\). \(\square\)

**Example 5 (the paper's Example 3.4 also attains the refinement).** For
\(W=\{(1,1,0),(1,0,2),(0,1,1),(0,0,3)\}\) with \(\beta=(1,1,1/10)\) and \(\beta'=(1/10,1,1)\), one has \(A(\beta)=\{4\}\), \(A(\beta')=\{1\}\), \(\delta(\beta)=4/5\), \(\delta(\beta')=9/10\), \(\alpha=19/10\), \(\gamma=17/10\), and \(D=17/10=L\). Here the minimum of (3) is attained by an inactive candidate \(w_3=(0,1,1)\) that is second-best at both budgets: its two slacks are \(4/5\) and \(9/10\).

## 4. The active-set formula is a lower bound, not an exact universal formula

The exact value is (5), which also depends on \(m_C\), the second-best data of weights outside \(A\cup B\). The following witness shows \(D>L\) can occur for \(K=4\), and that the gap \(D-L\) is unbounded even when all active-set quantities in (4) are fixed to tiny values.

**Proposition 6 (strictness and impossibility of an exact active-set-only formula).** Fix \(m=2\), \(\beta=(2,1)\), \(\beta'=(1,2)\).

1. For \(M\ge3\), take
   \[
   W_M=\{(0,M),(M,0),(0,M+1),(M+1,0)\}.
   \]
   Then \(A(\beta)=\{0\}\), \(A(\beta')=\{1\}\), \(\delta(\beta)=\delta(\beta')=1\),
   \(\alpha=\gamma=M\), \(L=2\), \(m_C=2M\), and
   \[
   D(\beta,\beta')=M>2=L=\min\{\delta(\beta),\delta(\beta')\}+1 .
   \]
   In particular, for \(M=3\) the strict witness has \(D=3\), \(L=2\), old bound \(1\); and as \(M\to\infty\), \(D-L=M-2\to\infty\) while the active-set data entering (3) stay \(\alpha=\gamma=M\), \(\delta=\delta'=1\), \(L=2\).
2. Two systems can have the same \(A,B,\delta,\delta'\) while \(D\) differs, because \(m_C\) depends on the slacks of indices in \(C\). The exact decomposition (5) is therefore the closed formula; restricting to only \((A,B,\delta,\delta')\) cannot be exact in general, only the lower bound (4) survives.

**Proof.** For \(W_M\): at \(\beta=(2,1)\), values are \(M,2M,M+1,2M+2\), so \(g(\beta)=M\), \(A=\{0\}\), and \(\delta(\beta)=1\) (from \((0,M+1)\)). At \(\beta'=(1,2)\), values are \(2M,M,2M+2,M+1\), so \(g(\beta')=M\), \(A(\beta')=\{1\}\), and \(\delta(\beta')=1\) (from \((M+1,0)\)). Hence \(\alpha=2M-M=M\), \(\gamma=2M-M=M\), \(L=\min\{M,M,2\}=2\). At \(\beta+\beta'=(3,3)\), values are \(3M,3M,3M+3,3M+3\), so \(g(\beta+\beta')=3M\) and \(D=3M-M-M=M\). The \(C=\{2,3\}\) slacks sum to \((1)+(2M-1)=2M\) for \((0,M+1)\) and symmetrically \(2M\) for \((M+1,0)\), hence \(m_C=2M\), and (5) gives \(D=\min\{M,M,2M\}=M\). This proves item 1; item 2 follows since (5) shows \(D\) is determined by \(\min\{\alpha,\gamma,m_C\}\), and \(m_C\) is not a function of \((A,B,\delta,\delta')\) alone. \(\square\)

## 5. Reproducible check

The checker performs four independent exact-rational checks:

1. Enumerates 781 small systems \(W\subset\{0,1,2,3\}^2\), \(K\in\{2,3,4\}\), at \(\beta=(2,1),\beta'=(1,2)\). Among 191 with disjoint active sets, it verifies identity (5), the chain \(D\ge L\ge\min\{\delta,\delta'\}\), and the \(K=2\) reduction: `identity_failures=0`, `bound_failures=0`, `mismatches=0`.
2. Verifies the \(K=3,\dots,100\) sharpness family: `all_equality=True`.
3. Verifies the strict \(K=4\) witness \(D=3\), \(\alpha=\gamma=3\), \(L=2\), old bound \(1\), \(m_C=6\).
4. Verifies the unbounded strict family \(M=3,\dots,100\): \(D=M\), \(L=2\), old bound \(1\).

Terminal line: `RESULT: ACTIVE_SET_REFINED_LOCAL_GAP_BOUND`.

## 6. What this settles for QBS-06

Question two asks for a closed formula in terms of the two active sets sharpening Theorem 4(c), with sharpness or counterexample. We provide:

- the exact slack decomposition \(D=\min_j(s_\beta(j)+s_{\beta'}(j))\);
- the closed active-set bound \(L=\min\{\alpha,\gamma,\delta(\beta)+\delta(\beta')\}\), strictly sharpening Theorem 4(c) and fully proved for all \(K\ge3\);
- attainment of \(L\) for every \(K\ge3\) (Theorem 4), including the paper's Example 3.4;
- a strict \(K=4\) family with \(D-L\) unbounded (Proposition 6), showing that \(L\) is a sharp lower bound rather than an exact formula unless the outside second-best term \(m_C\) is included.