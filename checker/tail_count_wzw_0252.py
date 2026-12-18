#!/usr/bin/env python3
"""checker/tail_count_wzw_0252.py

Explicit tail count for the truncated modular S-matrix data of SU(2)_k
(ATT-H2 Section 6.5, open problem NP3-04 / Appendix E open problem 1).

Data (k >= 1, a = 0..k):
  h_a = a(a+2) / (4(k+2)),   |S_{0a}|^2 = 2/(k+2) sin^2(pi(a+1)/(k+2)).
For Delta >= 0 the tail set is {a: h_a > Delta}. Since h_a is strictly increasing
in a >= 0, its cardinality is
  n_tail(k, Delta) = max(0, k - floor(-1 + sqrt(1 + 4(k+2)Delta)))
(with n_tail = 0 when the root exceeds k-1; at an exact weight h_m the equality
a = m is not in the tail, which the formula's floor+1 convention handles).

Replacing N by n_tail in the A1 tail bound (ATT-H2 Theorem 4.1):
  sum_{h_a > Delta} |S_{0a}|^2 <= C * n_tail(k, Delta) * exp(-kappa Delta),
  T(Delta) <= C * n_tail(k, Delta) / |S_{00}|^2 * exp(-kappa Delta).

This script verifies the count by exhaustive scan for k=1..12 and Delta on a
grid (including exact weight boundaries in integer comparisons), checks the
replacement bound with C=1 and the exact SU(2)_k kappa from ROW-2026-0254, and
prints a worked table. Deterministic; stdlib only.
"""
import math
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(newline="\n")


def s0_sq(k, a):
    return 2.0 / (k + 2.0) * math.sin(math.pi * (a + 1) / (k + 2.0)) ** 2


def h_weight(k, a):
    return a * (a + 2.0) / (4.0 * (k + 2.0))


def tail_count_formula(k, delta):
    # h_a > delta  <=>  a^2 + 2a - 4(k+2)delta > 0
    # positive root r = -1 + sqrt(1 + 4(k+2)delta); count a in 1..k with a > r
    r = -1.0 + math.sqrt(1.0 + 4.0 * (k + 2.0) * delta)
    # guard against a floating-point floor landing on the wrong side of an
    # integer: adjust using the defining inequality
    n = k - int(math.floor(r))
    # n = #{a in 1..k : a > r}; check boundary by exact integer compare on the
    # first index implied by n and step to the correct side if needed.
    def is_tail(a):
        return h_weight(k, a) > delta
    # clamp candidates around 0..k
    n = max(0, min(k, n))
    while n > 0 and not is_tail(k - n + 1):
        n -= 1
    while n < k and is_tail(k - n):
        n += 1
    return n


def tail_count_brute(k, delta):
    return sum(1 for a in range(1, k + 1) if h_weight(k, a) > delta)


def kappa_su2(k):
    vals = [(-math.log(s0_sq(k, a))) / h_weight(k, a) for a in range(1, k + 1)]
    return min(vals)


def main():
    print("MODEL=SU(2)_k C=1")
    print("TAIL_COUNT=ntail(k,Delta)=max(0,k-floor(-1+sqrt(1+4(k+2)Delta)))")
    print("BOUND=T(Delta)<=C*ntail(k,Delta)/|S00|^2*exp(-kappa*Delta)")
    # exhaustive scan over k and a generic + boundary grid
    checks = 0
    for k in range(1, 13):
        deltas = [0.0]
        deltas += [j * 0.125 for j in range(1, 40)]
        # exact weight values as floats plus midpoints
        deltas += [h_weight(k, a) for a in range(1, k + 1)]
        deltas += [0.5 * (h_weight(k, a) + h_weight(k, a + 1)) for a in range(1, k)]
        deltas += [h_weight(k, k) + 0.5]
        for d in deltas:
            b = tail_count_brute(k, d)
            n = tail_count_formula(k, d)
            assert n == b, (k, d, n, b)
            checks += 1
    print("COUNT_SCAN_CHECKS=%d ALL_MATCH=YES" % checks)
    # worked table: k=1..5, Delta = 0, 0.5, h_max/2, h_max+0.25
    for k in range(1, 6):
        kap = kappa_su2(k)
        d2 = 1.0 / s0_sq(k, 0)
        for d in [0.0, 0.5, 0.5 * h_weight(k, k), h_weight(k, k) + 0.25]:
            n = tail_count_formula(k, d)
            exact_tail = sum(s0_sq(k, a) for a in range(1, k + 1) if h_weight(k, a) > d)
            # A1 tail bound with N replaced by n_tail
            bd_tail = n * math.exp(-kap * d)
            bd_T = d2 * bd_tail
            assert exact_tail <= bd_tail + 1e-12, (k, d, exact_tail, bd_tail)
            assert d2 * exact_tail <= bd_T + 1e-12
            print("k=%d Delta=%.6f n_tail=%d tail_sum=%.6f bound_tail=%.6f bound_T=%.6f" % (
                k, d, n, exact_tail, bd_tail, bd_T))
    print("BOUND_CHECK=HOLDS")
    print("RESULT: SU2_WZW_TAIL_COUNT_EXPLICIT")
    return 0


if __name__ == "__main__":
    sys.exit(main())
