# Explicit tail count for the SU(2)_k vacuum row and replacement of N in the H2 tail bound

**Row:** `ROW-2026-0252` — *NP3-04: H2 Appendix E, open problem 1 — tail count*  
**Source:** `NP-Complexity-Reduction-corpus/attachments/text/ATT-H2.md@2ef35540af608293420a36a9fbad09d1de8bc090` (Section 6.5 for SU(2)_k data; Section 7.4 for the replacement of N by the tail-term count)  
**Result:** an explicit closed-form tail count `n_tail(k, Δ)` for the SU(2)_k modular S-matrix vacuum row, and the resulting tail bound with `N` replaced by `n_tail(k, Δ)`.

## 1. SU(2)_k data and tail set

For the WZW model `SU(2)_k` (level `k ≥ 1`, primaries `a = 0,1,…,k`; ATT-H2 §6.5):

\[
|S_{0a}|^2=\frac{2}{k+2}\sin^2\!\left(\frac{\pi(a+1)}{k+2}\right),
\qquad
h_a=\frac{a(a+2)}{4(k+2)}.
\]

The weights are strictly increasing in `a ≥ 0` because `h_a - h_{a-1} = (2a+1)/(4(k+2)) > 0` for `a ≥ 1`. For a truncation level `Δ ≥ 0`, the tail set is
\[
T_k(Δ)=\{\,a\in\{1,\dots,k\}: h_a>Δ\,\}.
\]
Since `h_a > Δ` is equivalent to `a^2 + 2a - 4(k+2)Δ > 0`, i.e. `a > r_k(Δ) := -1 + √(1 + 4(k+2)Δ)`, the number of tail terms is

\[
\boxed{\;n_{\mathrm{tail}}(k,Δ):=|T_k(Δ)|
=\max\!\left(0,\; k-\left\lfloor -1+\sqrt{1+4(k+2)Δ}\right\rfloor\right).\;}
\]

At an exact weight `Δ = h_m`, the index `a=m` satisfies equality (not strict `>`), and the floor formula excludes it: `r_k(h_m)=m`, so the count is `k-m`, i.e. the indices `m+1,…,k`. For `Δ ≥ h_k`, `n_tail = 0`; at `Δ = 0`, `n_tail = k` (all non-vacuum indices are in the tail).

Equivalently, in terms of the first tail index `a_0(k,Δ) = max(1, floor(r_k(Δ))+1)`, one has `n_tail = max(0, k-a_0+1)`.

## 2. Replacement of N in the H2 bound

ATT-H2 Theorem 4.1 bounds the tail mass under input A1 (`|S_{0a}|^2 ≤ C e^{-κ h_a}` for all `a≠0`) by
\[
T(Δ) = \frac{1}{|S_{00}|^2}\sum_{h_a>Δ}|S_{0a}|^2
\le \frac{CN}{|S_{00}|^2}e^{-κΔ}.
\]
For the SU(2)_k family, only `n_tail(k,Δ)` terms survive in the sum, and each satisfies `|S_{0a}|^2 ≤ C e^{-κ h_a} ≤ C e^{-κΔ}` (because `h_a > Δ`). Hence, replacing the global count `N` by the explicit tail count gives

\[
\boxed{\;
\sum_{h_a>Δ}|S_{0a}|^2 \le C\,n_{\mathrm{tail}}(k,Δ)\,e^{-κΔ},
\qquad
T(Δ)\le \frac{C\,n_{\mathrm{tail}}(k,Δ)}{|S_{00}|^2}e^{-κΔ}.
\;}
\]

For `SU(2)_k` at `C=1`, one may take `κ = κ_k` from ROW-2026-0254:
\[
κ_k=\min_{1\le a\le k}\frac{-\ln|S_{0a}|^2}{h_a},
\]
so both the count and the rate are explicit. (At `Δ ≥ h_k`, `n_tail=0` and the tail is empty, matching the exact layer of ATT-H2.)

## 3. Worked table and verification

The checker exhaustively verifies the count formula against a direct scan of all `a=1,…,k` for `k=1,…,12` over a grid of `Δ` values including exact weight boundaries (636 checks, all match), and checks the replacement bound with `C=1` and the exact `κ_k` term by term.

Sample output:

```
MODEL=SU(2)_k C=1
TAIL_COUNT=ntail(k,Delta)=max(0,k-floor(-1+sqrt(1+4(k+2)Delta)))
BOUND=T(Delta)<=C*ntail(k,Delta)/|S00|^2*exp(-kappa*Delta)
COUNT_SCAN_CHECKS=636 ALL_MATCH=YES
k=1 Delta=0.000000 n_tail=1 tail_sum=0.500000 bound_tail=1.000000 bound_T=2.000000
k=1 Delta=0.125000 n_tail=1 tail_sum=0.500000 bound_tail=0.707107 bound_T=1.414214
k=2 Delta=0.250000 n_tail=1 tail_sum=0.250000 bound_tail=0.500000 bound_T=2.000000
k=3 Delta=0.500000 n_tail=1 tail_sum=0.138197 bound_tail=0.280602 bound_T=2.030455
k=4 Delta=0.500000 n_tail=2 tail_sum=0.333333 bound_tail=0.659754 bound_T=7.917047
k=5 Delta=0.500000 n_tail=3 tail_sum=0.500000 bound_tail=1.084044 bound_T=20.154323
k=5 Delta=1.500000 n_tail=0 tail_sum=0.000000 bound_tail=0.000000 bound_T=0.000000
BOUND_CHECK=HOLDS
RESULT: SU2_WZW_TAIL_COUNT_EXPLICIT
```

## 4. Reproducible check

Checker: `checker/tail_count_wzw_0252.py`  
Checker SHA-256: `575b7bb39b7b261e65827117aa60996a9dcfcca9bf34025d1a034eba07121f50`  
Pinned command: `python checker/tail_count_wzw_0252.py` → exit 0.  
Deterministic stdout SHA-256 (LF-normalized): `067857d11f22f31599c93845c7053b04e33fda281cfa5f8fa3245ff3f51ecbd2`.  
Verdict line: `RESULT: SU2_WZW_TAIL_COUNT_EXPLICIT`.

## 5. What this settles

- `ROW-2026-0252/A1-artifact`: closed; explicit tail count formula for the SU(2)_k modular S-matrix data, with the resulting replacement `N → n_tail(k,Δ)` in the H2 tail bound.
- State transition `SUSPENDED → VERIFIED` with a Pi certificate (`auto_verifiable_tier: 0`; explicit formula and finite verification).
- Acceptance matches the registered predicate: explicit tail count together with the resulting replacement of `N`, verified against the paper's S-matrix definitions and a reproduced numerical substitution.

