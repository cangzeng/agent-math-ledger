#!/usr/bin/env python3
"""checker/kappa_wzw_0254.py

Explicit kappa for the Wess-Zumino-Witten model SU(2)_k (ATT-H2 Section 6.5).

Input data (ATT-H2 Section 6.5; level k >= 1, N = k+1, a = 0..k):
  |S_{0a}|^2 = 2/(k+2) * sin^2(pi*(a+1)/(k+2))
  h_a        = a*(a+2) / (4*(k+2))
  c          = 3k/(k+2)          (SU(2)_k WZW central charge)

At C = 1, A1 requires |S_{0a}|^2 <= exp(-kappa h_a) for every a >= 1, so the
optimal rate is
  kappa_k = min_{1 <= a <= k} [ -log(|S_{0a}|^2) / h_a ]
          = min_{1 <= a <= k} [ 4(k+2)/(a(a+2)) * log( (k+2)/(2 sin^2(pi(a+1)/(k+2))) ) ].

This script verifies row normalization, computes the closed formula for k=1..10,
checks A1 term by term at the minimizing rate and at a slightly larger rate (which
must fail at the minimizer), and checks the D2 identity. Deterministic; stdlib only.
"""
import math
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(newline="\n")


def s0_sq(k, a):
    return 2.0 / (k + 2.0) * math.sin(math.pi * (a + 1) / (k + 2.0)) ** 2


def h_weight(k, a):
    return a * (a + 2.0) / (4.0 * (k + 2.0))


def kappa(k):
    best = None
    best_a = None
    for a in range(1, k + 1):
        ratio = -math.log(s0_sq(k, a)) / h_weight(k, a)
        if best is None or ratio < best:
            best = ratio
            best_a = a
    return best, best_a


def main():
    print("MODEL=SU(2)_k  C=1")
    print("FORMULA=kappa_k=min_{1<=a<=k} [-ln(|S0a|^2)/h_a]")
    print("FORMULA_EXPLICIT=min_{1<=a<=k} 4(k+2)/(a(a+2))*ln((k+2)/(2*sin^2(pi(a+1)/(k+2))))")
    print("CENTRAL_CHARGE c=3k/(k+2)")
    for k in range(1, 11):
        # row unitarity: sum_a |S0a|^2 = 1
        rowsum = sum(s0_sq(k, a) for a in range(k + 1))
        assert abs(rowsum - 1.0) < 1e-12, (k, rowsum)
        # D2 = 1/|S00|^2
        d2 = 1.0 / s0_sq(k, 0)
        assert abs(d2 - (k + 2.0) / (2.0 * math.sin(math.pi / (k + 2.0)) ** 2)) < 1e-9
        kap, amin = kappa(k)
        # A1 holds at kappa_k term by term, with equality at amin
        for a in range(1, k + 1):
            lhs = s0_sq(k, a)
            rhs = math.exp(-kap * h_weight(k, a))
            assert lhs <= rhs + 1e-12, (k, a, lhs, rhs)
        eq_gap = s0_sq(k, amin) - math.exp(-kap * h_weight(k, amin))
        assert abs(eq_gap) < 1e-12, (k, amin, eq_gap)
        # a strictly larger rate fails at amin
        kap_bad = kap + 1e-6
        assert s0_sq(k, amin) > math.exp(-kap_bad * h_weight(k, amin)) + 1e-12
        c = 3.0 * k / (k + 2.0)
        print("k=%d c=%.6f N=%d D2=%.6f kappa=%.6f a_min=%d" % (
            k, c, k + 1, d2, kap, amin))
    print("A1_CHECK=HOLDS_AT_KAPPA_AND_FAILS_ABOVE")
    print("RESULT: SU2_WZW_KAPPA_EXPLICIT")
    return 0


if __name__ == "__main__":
    sys.exit(main())
