# ROW-2026-0266 / QBS-07 — Coupled logical family: defect of order total budget and exact ratio -1

**Source.** Boundary Sieve E, §8.1 Question three; Theorem 11 (two-class size-1 coupling instance).
**Claim class.** Pi (proof + explicit parametric family + exact-arithmetic checker).
**Verdict line.** `RESULT: COUPLED_LOGICAL_DEFECT_RATIO_MINUS_ONE_UNBOUNDED`.
**Checker.** `checker/coupled_logical_defect_0266.py` (stdlib only, exact `fractions.Fraction`).

## 0. Coupled block-cardinality model

Let \(\mathcal A_1,\dots,\mathcal A_m\) be disjoint classes with \(|\mathcal A_j|=n_j\), and let
\(\beta=(\beta_0,\beta_1,\dots,\beta_m)\in\mathbb R_{\ge0}^{m+1}\), where \(\beta_0\) is the coupling budget. The feasible sets are

\[
\mathcal C(\beta)=\Bigl\{S\subseteq \bigcup_{j=1}^m\mathcal A_j:\ |S|\le\beta_0,\quad |S\cap\mathcal A_j|\le\beta_j\ (1\le j\le m)\Bigr\},
\]

with objective \(F(S)=|S|\), so \(C^+(\beta)=f(\beta)=\max_{S\in\mathcal C(\beta)}|S|\).

**Lemma 1 (exact value function).** For all \(n_j\ge0\) and \(\beta_j,\beta_0\ge0\),

\[
f(\beta_0,\beta_1,\dots,\beta_m)
=\min\Bigl\{\lfloor\beta_0\rfloor,\ \sum_{j=1}^m \min\bigl(\lfloor\beta_j\rfloor,n_j\bigr)\Bigr\}.
\tag{1}
\]

**Proof.** Put \(u_j=\min(\lfloor\beta_j\rfloor,n_j)\). Selecting \(u_j\) elements from each class yields a set of size \(\sum_j u_j\), and intersecting it with at most \(\lfloor\beta_0\rfloor\) elements gives a feasible set of size \(\min\{\lfloor\beta_0\rfloor,\sum_j u_j\}\). Conversely every \(S\in\mathcal C(\beta)\) has \(|S|\le\lfloor\beta_0\rfloor\) and \(|S|= \sum_j |S\cap\mathcal A_j|\le\sum_j\min(\lfloor\beta_j\rfloor,n_j)\), so (1) follows. \(\square\)

Define the defect \(D(\beta,\beta')=f(\beta+\beta')-f(\beta)-f(\beta')\).

## 1. General monotonicity bounds

**Lemma 2.** \(f\) is coordinatewise nondecreasing on \(\mathbb R_{\ge0}^{m+1}\). Consequently, for all \(\beta,\beta'\),

\[
D(\beta,\beta')\ \ge\ -\min\{f(\beta),f(\beta')\}
\quad\text{and}\quad
D(\beta,\beta')\ \ge\ -f(\beta)\ \text{when }\beta=\beta'.
\tag{2}
\]

If \(f(\beta)=f(\beta')>0\), then \(D/(f(\beta)+f(\beta'))\ge -1/2\), and \(D/f(\beta)\ge -1\).

**Proof.** Since \(\beta+\beta'\ge\beta\) and \(\beta+\beta'\ge\beta'\) coordinatewise, \(f(\beta+\beta')\ge\max\{f(\beta),f(\beta')\}\). Hence \(D\ge\max\{f(\beta),f(\beta')\}-f(\beta)-f(\beta')=-\min\{f(\beta),f(\beta')\}\), which is (2) and the stated denominator bounds. \(\square\)

Thus \(-1\) is the universal lower bound for the normalized ratio \(D/f(\beta)\) when \(\beta=\beta'\), and the question is whether it can be approached or attained with \(f(\beta)\) unbounded.

## 2. Parametric family attaining ratio -1 without bound

**Theorem 3 (exact ratio -1, defect of order total budget).** Fix an integer \(N\ge1\). Take two classes (\(m=2\)) with sizes

\[
n_1=N,\qquad n_2=1
\]

and budget vector (coupling first)

\[
\beta=\beta'=\Bigl(N,\ N,\ \tfrac13\Bigr).
\]

Then

\[
f(\beta)=N,\qquad f(2\beta)=N,\qquad D(\beta,\beta')=-N,
\tag{3}
\]

so

\[
\frac{D(\beta,\beta')}{f(\beta)}=-1
\quad\text{exactly for every }N\ge1.
\tag{4}
\]

Moreover the total class size is \(n_1+n_2=N+1\) and

\[
\frac{D(\beta,\beta')}{n_1+n_2}=-\frac{N}{N+1}\ \longrightarrow\ -1
\quad\text{as }N\to\infty.
\tag{5}
\]

Every budget coordinate is strictly positive, the fractional-part sum is
\(\{\beta_0\}+\{\beta_1\}+\{\beta_2\}=0+0+\tfrac13=\tfrac13\) for every \(N\), and yet \(|D|=N\) is unbounded.

**Proof.** Use (1) with budget ordering \((\beta_0,\beta_1,\beta_2)\).

At \(\beta=(N,N,1/3)\):
\[
\lfloor\beta_0\rfloor=N,\quad
\min(\lfloor\beta_1\rfloor,n_1)=\min(N,N)=N,\quad
\min(\lfloor\beta_2\rfloor,n_2)=\min(0,1)=0,
\]
so \(f(\beta)=\min\{N,N+0\}=N\).

At \(2\beta=(2N,2N,2/3)\):
\[
\lfloor 2\beta_0\rfloor=2N,\quad
\min(\lfloor 2\beta_1\rfloor,n_1)=\min(2N,N)=N,\quad
\min(\lfloor 2\beta_2\rfloor,n_2)=\min(0,1)=0,
\]
so \(f(2\beta)=\min\{2N,N+0\}=N\). Therefore
\(D=f(2\beta)-2f(\beta)=N-2N=-N\), proving (3), (4), and (5).
The fractional-part sum is \(\tfrac13\) independent of \(N\), while \(|D|=N\to\infty\); this also shows no lower bound for \(D\) can depend only on the fractional parts. \(\square\)

**Corollary 4 (answer to Question three).** For a coupled logical family with several classes (here two, both nonempty, with all budget coordinates positive):

1. coupling can produce a defect of the order of the total budget/class size: \(|D|=N=\Theta(n_1+n_2)\);
2. the ratio \(D/f(\beta)\) equals \(-1\) exactly for every \(N\), and the ratio \(D/(n_1+n_2)=-N/(N+1)\) approaches \(-1\) without bound;
3. the construction contains the paper's Theorem 11 example at \(N=1\): sizes \((1,1)\), budget \((1,1,0)\) up to the harmless positive perturbation \(1/3\) in the second class budget; the positive perturbation keeps both class budgets strictly positive while changing nothing because \(\lfloor1/3\rfloor=\lfloor2/3\rfloor=0\);
4. if one insists on all budgets strictly positive, the perturbed family \(\beta=(N,N,\eta)\) with \(0<\eta<1/2\) gives the identical exact identity \(f(\beta)=f(2\beta)=N\) and \(D=-N\);
5. if the normalization is instead \(D/(f(\beta)+f(\beta'))\), Lemma 2 shows \(-1/2\) is the universal lower bound; in the symmetric example \(\beta=\beta'\) it is attained: \(D/(2N)=-1/2\).

## 3. Reproducible check

The checker `checker/coupled_logical_defect_0266.py` performs exact rational checks:

- closed form (1) against brute-force subset enumeration over all \(2^{\sum n_j}\) subsets for 6 class-size profiles and 6174 budget cases: `mismatches=0`;
- Lemma 2 on 117,649 budget pairs for class sizes \((3,2)\): zero failures;
- Theorem 3 for all \(N=1,\dots,200\): `all_ok=True`, \(D=-N\), \(D/f=-1\), fraction-part sum constantly \(1/3\);
- printed rows for \(N=1,2,5,10,50,100,200\) show \(D/(n_1+n_2)=-N/(N+1)\).

Terminal line: `RESULT: COUPLED_LOGICAL_DEFECT_RATIO_MINUS_ONE_UNBOUNDED`.

## 4. What this settles for QBS-07

Question three asks whether coupling can produce a defect of order the total budget and whether the ratio can be made arbitrarily close to \(-1\) without bound. The family in Theorem 3 answers both affirmatively and sharply: the defect equals \(-N\), has order the total class size \(N+1\), gives \(D/f(\beta)=-1\) exactly for every \(N\), gives \(D/(n_1+n_2)\to-1\), and does so with a fixed fractional-part sum \(1/3\).