# Spectral-spacing condition for the factor \( (1-e^{-\kappa\delta})^{-1} \)

**Row:** `ROW-2026-0253` — *NP3-05: H2 Appendix E, open problem 2*  
**Source:** `NP-Complexity-Reduction-corpus/attachments/text/ATT-H2.md@2ef35540af608293420a36a9fbad09d1de8bc090`  
**Result:** a sharp sufficient spectral-spacing condition, explicit constant in \(\kappa,\delta\), models satisfying it (Ising, all SU(2)_k, synthetic equidistant), and a counterexample to necessity of exact equidistance.

## 1. Condition and theorem

Let \(0=h_0<h_1<\dots<h_{N-1}\) be the one-sided weights (including the vacuum \(h_0=0\)). Define the non-vacuum uniform gap

\[
\delta:=\min_{1\le a\le N-2}(h_{a+1}-h_a)>0
\]

(with the minimum omitted when \(N\le2\); for a single non-vacuum weight any \(\delta>0\) satisfies the bound trivially). This is the precise form of "nearly equidistant" needed below: exact equidistance \(h_a=a\delta\) is the special case where every gap equals \(\delta\), but only the lower bound on consecutive gaps is used.

**Theorem (spacing factor).** Assume the gaps satisfy \(h_{a+1}-h_a\ge\delta\) for all \(1\le a\le N-2\), and fix \(\kappa>0\). For every \(\Delta\ge0\),

\[
\sum_{h_a>\Delta} e^{-\kappa h_a}\;\le\;\frac{e^{-\kappa\Delta}}{1-e^{-\kappa\delta}}.
\tag{1}
\]

If furthermore \(\Delta=h_m\) is an exact weight with \(m\ge1\), the first tail weight is at least \(h_m+\delta\), so the stronger bound holds:
\[
\sum_{h_a>\Delta} e^{-\kappa h_a}\;\le\;\frac{e^{-\kappa\delta}}{1-e^{-\kappa\delta}}\,e^{-\kappa\Delta}.
\tag{2}
\]

**Proof.** Let \(a_0=\min\{a\ge1:h_a>\Delta\}\). Then \(h_{a_0}>\Delta\), and by the gap hypothesis \(h_{a_0+j}\ge h_{a_0}+j\delta>\Delta+j\delta\) for every \(j\ge0\) while \(a_0+j\le N-1\). Hence
\[
\sum_{h_a>\Delta}e^{-\kappa h_a}
\le \sum_{j\ge0} e^{-\kappa(\Delta+j\delta)}
= e^{-\kappa\Delta}\sum_{j\ge0}(e^{-\kappa\delta})^j
= \frac{e^{-\kappa\Delta}}{1-e^{-\kappa\delta}}.
\]
For \(\Delta=h_m\), \(h_{m+j}\ge h_m+j\delta=\Delta+j\delta\) for \(j\ge1\), giving (2). \(\square\)

Combining (1) with A1 (\(|S_{0a}|^2\le C e^{-\kappa h_a}\) for \(a\ge1\)) yields the explicit-constant tail bound

\[
\sum_{h_a>\Delta}|S_{0a}|^2
\le C\,\frac{e^{-\kappa\Delta}}{1-e^{-\kappa\delta}},
\qquad
T(\Delta)\le \frac{C}{|S_{00}|^2}\cdot\frac{1}{1-e^{-\kappa\delta}}\,e^{-\kappa\Delta}.
\tag{3}
\]

Thus the structural constant replacing the term count \(N\) is \(G(\kappa,\delta)=(1-e^{-\kappa\delta})^{-1}\), monotonically decreasing in both \(\kappa\) and \(\delta\). At an exact weight level the numerator is further multiplied by \(e^{-\kappa\delta}\). For an infinite equidistant spectrum and \(\Delta=m\delta\), the geometric majorant is attained with equality by \(|S_{0a}|^2=c e^{-\kappa a\delta}\) (Theorem 4.4 profile).

## 2. Which spectra/models satisfy it

- **Ising:** \(h=(0,1/16,1/2)\), non-vacuum gaps \(\delta=1/16\), so the factor is \(1/(1-e^{-1/16})\approx16.505208\) at \(\kappa=1\). A1 holds with \((C,\kappa)=(1,1)\) as recorded in ATT-H2 Appendix C.
- **SU(2)_k (all \(k\ge1\)):** \(h_a=a(a+2)/(4(k+2))\), and
  \[
  h_{a+1}-h_a=\frac{2a+3}{4(k+2)}\qquad(a\ge0),
  \]
  which is strictly increasing in \(a\). Hence the spectrum is **not equidistant**, yet it has the uniform lower gap
  \[
  \delta_k=\frac{3}{4(k+2)}>0,
  \]
  so (1)–(3) hold for every \(k\), with \(\kappa=\kappa_k=\min_{a\ge1}[-\ln|S_{0a}|^2]/h_a\) at \(C=1\). For example \(k=1\): \(\delta=1/4,\kappa=2.77258872,G=2\); \(k=5\): \(\delta=3/28\approx0.10714286,\kappa=2.03582760,G=5.102703\).
- **Synthetic equidistant profile (Theorem 4.4):** \(h_a=a\delta\), \(|S_{0a}|^2=c e^{-\kappa a\delta}\), \(C=1\); here (2) is an equality for the infinite tail. A finite truncation satisfies the inequality.

**What is and is not necessary.** Exact equidistance is not necessary: SU(2)_k and Ising are non-equidistant and satisfy the theorem. What is needed for this geometric majorant is a uniform positive lower gap on the non-vacuum weights (or, locally at a given truncation \(\Delta\), a lower gap among the tail weights). Without such a uniform gap no fixed \(\delta>0\) exists: the spectrum \(h_a=1-1/(a+1)\) has gaps \(1/((a+1)(a+2))\to0\), so \(G(\kappa,\delta)\) cannot be bounded uniformly in the tail. This is the boundary of the method, not a counterexample to the theorem.

## 3. Reproducible check

Checker `checker/spacing_factor_0253.py` (stdlib only) verifies: for Ising, SU(2)_k for \(k=1,\dots,12\) (including all weights, exact weight boundaries and midpoints), and a synthetic equidistant profile, inequality (1) holds at every scanned \(\Delta\) (`TAIL_SCAN_CHECKS=380`), that SU(2)_k gaps are strictly increasing (non-equidistant), that A1 with \(C=1\) holds with \(\kappa_k\), and that the gap of \(h_a=1-1/(a+1)\) tends to 0.

Output (two runs identical):

```
ISING h=(0,1/16,1/2) delta=0.062500 kappa=1 factor=16.505208
SU2 k=1 delta=0.25000000 kappa=2.77258872 factor=2.000000 checks=6
SU2 k=2 delta=0.18750000 kappa=2.77258872 factor=2.466721 checks=10
SU2 k=3 delta=0.15000000 kappa=2.54163578 factor=3.154676 checks=14
SU2 k=4 delta=0.12500000 kappa=2.21807098 factor=4.129813 checks=18
SU2 k=5 delta=0.10714286 kappa=2.03582760 factor=5.102703 checks=22
SU2_KS_CHECKED=1..12 ALL_UNIFORM_GAP=YES ALL_NON_EQUIDISTANT=YES
EQUIDISTANT delta=1 kappa=1 c=0.1 |S00|^2=0.941802 factor=1.581977
NO_UNIFORM_GAP h_a=1-1/(a+1) delta_min_first2000=0.00000025 LIMIT=0
TAIL_SCAN_CHECKS=380
RESULT: SPECTRAL_SPACING_FACTOR_UNIFORM_GAP
```

Checker SHA-256: `bba06d079a2868d8a6429a2a4d785015bb02de05c7cd5152f300249c616a40f5`  
Stdout SHA-256 (LF-normalized): `ff87822d4292a2275e1642f49a13c33cf270c9ef67fa9dae8c03c1c93fe95d5d`  
Verdict line: `RESULT: SPECTRAL_SPACING_FACTOR_UNIFORM_GAP`.

## 4. What this settles

- `ROW-2026-0253/A1-artifact`: closed for the stated condition: uniform positive non-vacuum gap \(\delta\), explicit factor \(G(\kappa,\delta)=(1-e^{-\kappa\delta})^{-1}\) (and \(e^{-\kappa\delta}G\) at exact levels), models Ising and SU(2)_k satisfying it, plus non-equidistant and no-uniform-gap boundary cases.
- State transition `SUSPENDED → VERIFIED` with Pi certificate (`auto_verifiable_tier: 0`).
- Honest note on usefulness: the factor is a valid improvement over charging each of \(N\) terms at the maximum only when \(G(\kappa,\delta)<N_{\text{tail}}\); for small \(\kappa\delta\) the factor is large, so the count bound from ROW-2026-0252 may remain tighter. The structural statement is the explicit dependence on \(\kappa,\delta\).