# ROW-2026-0267 / QBS-08 — One-sided Hausdorff-Lipschitz replacement for the semicontinuity criterion

**Source.** Boundary Sieve E, §8.1 Question four; §5 Theorem 7, Theorem 9, Lemma 9.1, Proposition 9.2.
**Claim class.** Pi (metric theorem with explicit modulus + counterexamples to the unrestricted two-sided conclusion).
**Verdict line.** `RESULT: ONE_SIDED_HAUSDORFF_LIPSCHITZ_MODULUS`.
**Checker.** `checker/one_sided_lipschitz_modulus_0267.py` (stdlib only, exact rational arithmetic).

## 0. Setting and the right one-sided metric quantity

Let \((A,d)\) be a compact metric space, \(I\subset\mathbb R\) an interval with \(\beta_0\in I\), and let \(C:I\to2^A\) take non-empty **compact** values. Let \(F:A\to\mathbb R\) be continuous and let

\[
G(\beta)=\max_{a\in C(\beta)}F(a).
\]

Define the one-sided Hausdorff excess (asymmetric Hausdorff semidistance)

\[
e(C,D):=\sup_{a\in C}\operatorname{dist}(a,D),\qquad
\operatorname{dist}(a,D)=\inf_{b\in D}d(a,b).
\tag{1}
\]

Thus \(e(C,D)=0\) iff \(C\subseteq D\), and for compact non-empty sets the Hausdorff distance is
\(d_H(C,D)=\max\{e(C,D),e(D,C)\}\).

**Definition (upper/lower one-sided Hausdorff-Lipschitz).** At \(\beta_0\):

- **upper one-sided Lipschitz from the right** with constant \(L\ge0\): for all \(\beta\in I\), \(\beta\ge\beta_0\),
  \[
  e\bigl(C(\beta),C(\beta_0)\bigr)\le L(\beta-\beta_0);
  \tag{U+}
  \]
- **lower one-sided Lipschitz from the right**: for all \(\beta\in I\), \(\beta\ge\beta_0\),
  \[
  e\bigl(C(\beta_0),C(\beta)\bigr)\le L(\beta-\beta_0).
  \tag{L+}
  \]

The left-hand analogues replace \(\beta-\beta_0\) by \(\beta_0-\beta\). No symmetry of \(e\) is assumed.

Let \(\omega_F\) be a modulus of continuity of \(F\): \(\omega_F(0)=0\), \(\omega_F\) nondecreasing, and
\(|F(a)-F(b)|\le\omega_F(d(a,b))\). In particular, if \(F\) is \(\tau\)-Lipschitz, \(\omega_F(t)=\tau t\).

## 1. One-sided modulus theorem

**Theorem 1 (upper one-sided version of Theorem 7(i)).** Assume (U+) with constant \(L\), and let \(\omega_F\) be a modulus of continuity of \(F\). Then for every \(\beta\ge\beta_0\),

\[
G(\beta)\ \le\ G(\beta_0)+\omega_F\bigl(L(\beta-\beta_0)\bigr).
\tag{2}
\]

In particular, if \(F\) is \(\tau\)-Lipschitz, then

\[
G(\beta)\ \le\ G(\beta_0)+\tau L(\beta-\beta_0).
\tag{3}
\]

**Proof.** Let \(\beta\ge\beta_0\) and let \(a_\beta\in C(\beta)\) attain \(G(\beta)\) (compactness). By (U+) there exists \(b_\beta\in C(\beta_0)\) with \(d(a_\beta,b_\beta)\le e(C(\beta),C(\beta_0))\le L(\beta-\beta_0)\). Hence
\[
G(\beta)=F(a_\beta)\le F(b_\beta)+\omega_F\bigl(L(\beta-\beta_0)\bigr)
\le G(\beta_0)+\omega_F\bigl(L(\beta-\beta_0)\bigr),
\]
which is (2); (3) is the Lipschitz special case. \(\square\)

The proof uses only the inequality \(e(C(\beta),C(\beta_0))\le L(\beta-\beta_0)\). It gives an explicit right-hand upper modulus even when \(C\) is **neither** upper nor lower semicontinuous in the two-sided sense at \(\beta_0\), because (U+) controls only the one-sided approach \(\beta\downarrow\beta_0\) (or \(\beta\to\beta_0\) from the chosen side).

**Theorem 2 (two-sided modulus from both one-sided excesses).** Assume both (U+) and (L+) with the same \(L\), and let \(F\) be \(\tau\)-Lipschitz. Then for all \(\beta\ge\beta_0\),

\[
\bigl|G(\beta)-G(\beta_0)\bigr|\ \le\ \tau L(\beta-\beta_0).
\tag{4}
\]

More generally, if \(\omega_F\) is a modulus of continuity,

\[
\bigl|G(\beta)-G(\beta_0)\bigr|\le \omega_F\bigl(L(\beta-\beta_0)\bigr).
\tag{5}
\]

**Proof.** Inequality (2) gives \(G(\beta)\le G(\beta_0)+\omega_F(L(\beta-\beta_0))\). For the reverse inequality choose \(a_*\in C(\beta_0)\) with \(F(a_*)=G(\beta_0)\). By (L+) there is \(b_*\in C(\beta)\) with \(d(a_*,b_*)\le e(C(\beta_0),C(\beta))\le L(\beta-\beta_0)\). Then
\[
G(\beta)\ge F(b_*)\ge F(a_*)-\omega_F\bigl(L(\beta-\beta_0)\bigr)
=G(\beta_0)-\omega_F\bigl(L(\beta-\beta_0)\bigr).
\]
Combining both bounds gives (5), and \(\omega_F(t)=\tau t\) gives (4). \(\square\)

**Corollary 3 (full Hausdorff-Lipschitz metric version).** If both (U+) and (L+) hold from both sides, i.e. \(e(C(\beta),C(\beta_0))\le L|\beta-\beta_0|\) and \(e(C(\beta_0),C(\beta))\le L|\beta-\beta_0|\) for all \(\beta\in I\), then \(d_H(C(\beta),C(\beta_0))\le L|\beta-\beta_0|\),
\[
\sup_{\beta\ne\beta_0}\frac{|G(\beta)-G(\beta_0)|}{|\beta-\beta_0|}\le \tau L,
\tag{6}
\]
and \(G\) is continuous at \(\beta_0\) (indeed Lipschitz with constant \(\tau L\)). This recovers the conclusion of Theorem 7(ii) from quantitative metric data and supplies the modulus \(\omega_G(t)=\tau L t\) that Theorem 7 leaves implicit.

## 2. Why one-sided data cannot give the two-sided conclusion

The next two examples show the hypotheses in Theorems 1–2 are sharp. In both, the one-sided Lipschitz bound is exact, yet the correspondence fails semicontinuity and the extremal value jumps.

**Counterexample 4 (right-hand one-sided Lipschitz, both semicontinuities fail, jump from the left).** Take \(A=[0,1]\) with \(d(x,y)=|x-y|\), \(F(x)=x\) (1-Lipschitz), \(\beta_0=0\), and define
\[
C(\beta)=
\begin{cases}
\{1\}, & \beta<0,\\
\{0\}, & \beta=0,\\
\{\beta\}, & \beta>0
\end{cases}
\]
(with \(I=(-1,1)\); for \(\beta>0\) minimize/truncate if desired, here \(\beta\in(0,1]\) so \(\beta\in A\)). Then for \(\beta>0\),
\[
e\bigl(C(\beta),C(0)\bigr)=\operatorname{dist}(\beta,\{0\})=\beta=1\cdot(\beta-0),
\]
so (U+) holds from the right with \(L=1\), while
\[
G(\beta)=\beta\ (\beta>0),\qquad G(0)=0,\qquad G(\beta)=1\ (\beta<0).
\]
Thus (3) holds with equality on the right, but \(G\) has the left limit \(1\ne G(0)=0\), so \(G\) is not upper semicontinuous at \(0\) (hence not continuous). Moreover \(C\) is neither upper nor lower semicontinuous at \(0\):
- for \(\beta_n=-1/n\to0\), the points \(a_n=1\in C(\beta_n)\) converge to \(1\notin C(0)=\{0\}\), so upper semicontinuity fails;
- for \(a=0\in C(0)\) and \(\beta_n=-1/n\), every point of \(C(\beta_n)\) is \(1\), at distance \(1\) from \(0\), so lower semicontinuity fails.

Thus one right-sided Lipschitz condition cannot replace the two-sided hypotheses of Theorem 7; it yields only the one-sided bound (2).

**Counterexample 5 (upper excess uniformly 0 on both sides, but lower excess fails: downward jump).** Take again \(A=[0,1]\), \(F(x)=x\), \(\beta_0=0\), and
\[
C(0)=\{0,1\},\qquad
C(\beta)=\{0\}\quad(\beta\ne0).
\]
Then for every \(\beta\),
\[
e\bigl(C(\beta),C(0)\bigr)=0\le 0\cdot|\beta|,
\]
so both the right and left upper excess conditions hold with \(L=0\); but
\[
e\bigl(C(0),C(\beta)\bigr)=1\not\le 0\cdot|\beta|,
\]
\(C\) is not lower semicontinuous at \(0\), and \(G(0)=1\) while \(G(\beta)=0\) for all \(\beta\ne0\). Thus \(G\) is not continuous at \(0\) (it has a downward jump of size \(1\)). The upper bound (2) holds trivially, while the lower bound in (4) fails exactly because (L+) is absent.

**Conclusion.** A metric version of Theorem 7 does exist: with the one-sided Hausdorff excess \(e\), an upper one-sided Lipschitz condition gives the explicit one-sided modulus (2), and adding the reverse excess (L+) gives the two-sided Lipschitz modulus (4). However, neither a single-sided parameter condition nor an upper-excess-only condition suffices for the two-sided continuity/jump conclusion of Theorem 7; Counterexamples 4 and 5 show the exact failure modes. If \(C\) is Hausdorff-Lipschitz on both sides (both excesses bounded), then \(G\) is Lipschitz with the explicit constant \(\tau L\).

## 3. Reproducible check

The checker `checker/one_sided_lipschitz_modulus_0267.py` verifies on the compact metric space \(\{0,\tfrac12,1,\tfrac32,2\}\subset\mathbb R\):

- all non-empty subsets (31 sets) and all pairs (961 pairs), with \(L=1,\Delta\beta=\tfrac12\), \(\tau=1\) and \(\tau=2\): every pair satisfying (U+) obeys (3), every pair satisfying both (U+) and (L+) obeys (4), zero failures;
- tightness example \(C_0=\{0\},C_1=\{\tfrac32\}\), \(\Delta\beta=\tfrac12,L=3\): \(G\) gap \(= \tfrac32 =\tau L\Delta\beta\);
- Counterexample 4 numerically at \(\varepsilon=\tfrac14\): \(e(C(\varepsilon),C(0))=\tfrac14\le\varepsilon\), left jump \(G(0)-G(-\varepsilon)=1\), both semicontinuity failures flagged;
- Counterexample 5: \(e(C(\beta),C(0))=0\), reverse excess \(=1\), downward jump \(=1\).

Terminal line: `RESULT: ONE_SIDED_HAUSDORFF_LIPSCHITZ_MODULUS`.

## 4. What this settles for QBS-08

Question four asks whether a version of Theorem 7 exists for correspondences that need not be upper/lower semicontinuous but satisfy a one-sided Lipschitz condition in the Hausdorff metric, with an explicit modulus, or for a counterexample where the jump conclusion fails. We provide both sides of the answer:

1. **Positive theorem**: upper one-sided Hausdorff excess gives \(G(\beta)\le G(\beta_0)+\omega_F(L|\beta-\beta_0|)\) (one-sided modulus); adding reverse excess gives \(|G(\beta)-G(\beta_0)|\le\omega_F(L|\beta-\beta_0|)\), and for Lipschitz \(F\) the explicit modulus \(\tau L|\beta-\beta_0|\) (Theorems 1–2, Corollary 3).
2. **Sharpness/counterexamples**: one-sided parameter Lipschitz alone allows a correspondence failing both semicontinuities and an extremal-value jump (Counterexample 4); even upper excess \(0\) on both sides allows a downward extremal-value jump if the reverse excess is uncontrolled (Counterexample 5). Hence one-sided Lipschitz data replaces semicontinuity only at the cost of a one-sided modulus unless both directions are assumed.