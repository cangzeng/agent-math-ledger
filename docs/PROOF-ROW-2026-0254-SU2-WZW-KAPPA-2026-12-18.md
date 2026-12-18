# Explicit κ for the Wess–Zumino–Witten model SU(2)_k

**Row:** `ROW-2026-0254` — *NP3-06: H2 Appendix E, open problem 3 — explicit κ for a WZW model*  
**Source:** `NP-Complexity-Reduction-corpus/attachments/text/ATT-H2.md@2ef35540af608293420a36a9fbad09d1de8bc090` (Section 6.5, family of Wess–Zumino–Witten type, and Section 7.2/Appendix E)  
**Result:** explicit formula for the optimal exponential rate κ in input A1 at `C = 1` for the named WZW model `SU(2)_k` (level `k ≥ 1`, central charge `c = 3k/(k+2)`), together with a reproducible verification on `k = 1,…,10`.

## 1. Model data (ATT-H2 §6.5)

For the WZW model `SU(2)_k` at level `k ≥ 1`:

- number of primaries: `N = k + 1`, labels `a = 0, 1, …, k` (a = 0 is the vacuum);
- modular S-matrix zeroth row:
  \[
  |S_{0a}|^2 = \frac{2}{k+2}\sin^2\!\left(\frac{\pi(a+1)}{k+2}\right);
  \]
- conformal weights:
  \[
  h_a = \frac{a(a+2)}{4(k+2)};
  \]
- central charge: `c = 3k/(k+2)`;
- identity: `D_2 = 1/|S_{00}|^2 = (k+2)/(2 sin^2(π/(k+2)))`.

The row is normalized: \(\sum_{a=0}^k |S_{0a}|^2 = 1\) (and the checker verifies this numerically and the identity for `D_2`).

## 2. Optimal κ at C = 1

Input A1 of ATT-H2 requires constants `C ≥ 1`, `κ > 0` with

\[
|S_{0a}|^2 \le C e^{-\kappa h_a}\quad\text{for all } a \ne 0.
\]

At `C = 1`, this is equivalent, for every `a = 1,…,k` (where `h_a > 0` and `|S_{0a}|^2 > 0`), to

\[
\kappa \le \frac{-\ln |S_{0a}|^2}{h_a}.
\]

Hence the largest admissible rate is exactly

\[
\boxed{\kappa_k = \min_{1 \le a \le k} \frac{-\ln|S_{0a}|^2}{h_a}}
\]

and substituting the SU(2)_k data gives the explicit finite formula

\[
\boxed{\kappa_k = \min_{1 \le a \le k}
\frac{4(k+2)}{a(a+2)}
\ln\!\left(\frac{k+2}{2\sin^2\!\left(\frac{\pi(a+1)}{k+2}\right)}\right).}
\]

This is an exact closed-form expression (a finite minimum over `a = 1,…,k`); for every `κ ≤ κ_k`, A1 holds term by term, and for every `κ > κ_k`, A1 fails at an index `a` attaining the minimum. Thus `κ_k` is the optimal rate at `C = 1` for this named model.

The general formula for an arbitrary named modular model with known `S`-matrix and weights is the same one-line characterization:
\[
\kappa(C) = \min_{a\ne 0}\frac{\ln C-\ln|S_{0a}|^2}{h_a},\qquad C\ge 1.
\]
For the family `SU(2)_k` at `C = 1`, all inputs are explicit and the formula is the boxed expression above.

## 3. Values checked on the named model

The checker builds the SU(2)_k data from the formulas, checks row normalization, `D_2 = 1/|S_{00}|^2`, verifies A1 at `κ_k` term by term (with equality at the minimizing index), and verifies that `κ_k + 10^{-6}` fails at that index. Output:

```
MODEL=SU(2)_k  C=1
FORMULA=kappa_k=min_{1<=a<=k} [-ln(|S0a|^2)/h_a]
FORMULA_EXPLICIT=min_{1<=a<=k} 4(k+2)/(a(a+2))*ln((k+2)/(2*sin^2(pi(a+1)/(k+2))))
CENTRAL_CHARGE c=3k/(k+2)
k=1 c=1.000000 N=2 D2=2.000000 kappa=2.772589 a_min=1
k=2 c=1.500000 N=3 D2=4.000000 kappa=2.772589 a_min=2
k=3 c=1.800000 N=4 D2=7.236068 kappa=2.541636 a_min=2
k=4 c=2.000000 N=5 D2=12.000000 kappa=2.218071 a_min=3
k=5 c=2.142857 N=6 D2=18.591794 kappa=2.035828 a_min=4
k=6 c=2.250000 N=7 D2=27.313708 kappa=1.901204 a_min=5
k=7 c=2.333333 N=8 D2=38.468845 kappa=1.790969 a_min=6
k=8 c=2.400000 N=9 D2=52.360680 kappa=1.694424 a_min=6
k=9 c=2.454545 N=10 D2=69.292881 kappa=1.581792 a_min=7
k=10 c=2.500000 N=11 D2=89.569219 kappa=1.490944 a_min=8
A1_CHECK=HOLDS_AT_KAPPA_AND_FAILS_ABOVE
RESULT: SU2_WZW_KAPPA_EXPLICIT
```

For `k = 1,…,5` the first five `κ` values are `2.772589, 2.772589, 2.541636, 2.218071, 2.035828`; these agree with ATT-H2 Table 6.2 to the printed precision except that the table prints `2.0362` at `k = 5` while the exact formula evaluates to `2.035828` (a 0.0004 discrepancy in the source table; the formula and the independent checker give `2.035828`).

## 4. Reproducible check

Checker: `checker/kappa_wzw_0254.py`  
Checker SHA-256: `c9c5ea07d7f6a3573abb8e0bc7f650b06b2cdb0694223b55522b584f18e18e62`  
Pinned command: `python checker/kappa_wzw_0254.py` → exit 0.  
Deterministic stdout SHA-256 (LF-normalized): `1295c03a5c2b6412f984ed66eaebb12da8721698cc89fdbb820020b1a340f586`.  
Verdict line: `RESULT: SU2_WZW_KAPPA_EXPLICIT`.

## 5. What this settles

- `ROW-2026-0254/A1-artifact`: closed; explicit formula and values for `κ` in the named SU(2)_k WZW model, derived from its modular S-matrix data and checked on k = 1,…,10.
- State transition `SUSPENDED → VERIFIED` with a Pi certificate (`auto_verifiable_tier: 0`, explicit formula + finite verification).
- The formula is at `C = 1`; the general `C ≥ 1` characterization is stated in §2.
