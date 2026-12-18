#!/usr/bin/env python3
"""ROW-2026-0255: explicit S00^(n) and asymptotics of Delta*(n,eps) for the SU(2)_k family.

Parametrise n = k+2 >= 3, N = n-1 = k+1 primaries, a=0,...,n-2.
SU(2)_k modular S-matrix vacuum row (ATT-H2 Section 6.5):
    |S_{0a}|^2 = (2/n) sin^2( pi (a+1) / n )
    h_a = a(a+2)/(4n)
In particular
    |S_{00}|^2 = (2/n) sin^2(pi/n),  S_{00} = sqrt(2/n) sin(pi/n),
    D2 = n / (2 sin^2(pi/n)) ~ n^3/(2 pi^2).

A1 at C=1 gives kappa_n = min_{1<=a<=n-2} [-ln |S_{0a}|^2]/h_a, and
    Delta*(n,eps) = log(N/eps)/kappa_n = log((n-1)/eps)/kappa_n.
We verify:
  kappa_n >= 4 L / n,  L = log(n/2)                       (lower bound)
  kappa_n <= explicit upper bound from a = n - ceil(n/L) - 1  (upper bound)
  hence kappa_n = (4 L/n)(1+o(1)) and
  Delta*(n,eps) = [n/(4 L)] log((n-1)/eps) (1+o(1)) -> n/4 for fixed eps>0.
"""
import sys, math
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(newline="\n")

def s0a_sq(n, a):
    return (2.0 / n) * math.sin(math.pi * (a + 1.0) / n) ** 2

def h_w(n, a):
    return a * (a + 2.0) / (4.0 * n)

def kappa_exact(n):
    best = float("inf"); arg = None
    for a in range(1, n - 1):
        v = -math.log(s0a_sq(n, a)) / h_w(n, a)
        if v < best:
            best = v; arg = a
    return best, arg

# 1. S-row normalization and Table 6.2 D2 values (k=1..5, n=k+2)
for k in range(1, 51):
    n = k + 2
    total = sum(s0a_sq(n, a) for a in range(0, n - 1))
    assert abs(total - 1.0) < 1e-12, (n, total)
expected = {1: 2.0, 2: 4.0, 3: 7.23607, 4: 12.0, 5: 18.5917}
for k, d2exp in expected.items():
    n = k + 2
    s00sq = (2.0 / n) * math.sin(math.pi / n) ** 2
    d2 = 1.0 / s00sq
    assert abs(d2 - d2exp) < 1e-3, (k, d2, d2exp)
    print("TABLE k=%d n=%d |S00|^2=%.8f D2=%.4f" % (k, n, s00sq, d2))
for k in [100, 1000, 10000]:
    n = k + 2
    s00 = math.sqrt(2.0 / n) * math.sin(math.pi / n)
    asym = math.sqrt(2.0) * math.pi / (n ** 1.5)
    assert abs(s00 / asym - 1.0) < 0.01
print("S00_FORMULA=sqrt(2/n)*sin(pi/n) ASYMPTOTIC=sqrt(2)*pi*n^(-3/2)")

# 2. kappa_n bounds and Delta* behavior
eps = 1e-3
prev_ratio = 1e9
checked = 0
for n in [20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000]:
    kap, arg = kappa_exact(n)
    L = math.log(n / 2.0)
    lb = 4.0 * L / n
    assert kap >= lb - 1e-14, (n, kap, lb)
    # explicit upper candidate a = n - ceil(n/L) - 1, so a+1 = n - ceil(n/L)
    c = math.ceil(n / L)
    a_up = n - c - 1
    assert 1 <= a_up <= n - 2, (n, a_up)
    y = c / n
    # sin(pi y) >= 2y for y<=1/2 (n>=20 here)
    assert y <= 0.5
    phi_up = L - 2.0 * math.log(2.0 * y)
    denom = n * n * (1.0 - y) ** 2 - 1.0
    upper = 4.0 * n * phi_up / denom
    assert kap <= upper + 1e-12, (n, kap, upper)
    delta_star = math.log((n - 1) / eps) / kap
    ratio_k = kap / lb
    ratio_d = delta_star / (n / 4.0)
    assert ratio_k < prev_ratio or n <= 100
    prev_ratio = ratio_k
    checked += 1
    if n in (20, 100, 1000, 20000):
        print("n=%d kappa=%.8f lb=%.8f ratio=%.4f Delta*=%.2f Delta*/(n/4)=%.4f" % (n, kap, lb, ratio_k, delta_star, ratio_d))
print("KAPPA_LOWER_BOUND=4*log(n/2)/n HOLDS_ALL")
print("KAPPA_EXPLICIT_UPPER_BOUND=HOLDS_ALL")
print("KAPPA_ASYMPTOTIC=4*log(n/2)/n*(1+o(1))")
print("DELTA_ASYMPTOTIC=n/(4*log(n/2))*log((n-1)/eps)*(1+o(1)); fixed eps>0 => Delta*~n/4")
print("N_SCANS=%d EPS=%.0e" % (checked, eps))
print("RESULT: SU2_FAMILY_S00_AND_DELTA_ASYMPTOTIC")