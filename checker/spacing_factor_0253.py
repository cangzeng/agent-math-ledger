#!/usr/bin/env python3
"""ROW-2026-0253: spectral-spacing condition for the factor (1-exp(-kappa delta))^{-1}.

Checks:
1. A uniform positive gap delta := min_{a>=1}(h_{a+1}-h_a) (together with h_a increasing)
   yields the geometric majorant
       sum_{h_a>Delta} exp(-kappa h_a) <= exp(-kappa Delta) / (1 - exp(-kappa delta))
   for every Delta >= 0 (with h_a the weights a>=1 and h_a strictly increasing).
2. Models satisfying it:
   - Ising: h=(0,1/16,1/2), delta=1/16, A1 admissible with (C,kappa)=(1,1);
   - SU(2)_k for k=1..12: gap h_{a+1}-h_a=(2a+3)/(4(k+2)) is strictly increasing,
     so NOT equidistant, yet delta=3/(4(k+2))>0 and A1 holds with C=1, kappa=kappa_k;
   - synthetic equidistant profile h_a=a*delta, |S0a|^2=c exp(-kappa a delta).
3. Exact equidistance is not necessary (SU(2)_k, Ising are non-equidistant);
   and without a uniform gap (h_a=1-1/(a+1), gaps -> 0) no fixed delta>0 exists.
"""
import sys, math
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(newline="\n")

def h_wzw(k, a):
    return a * (a + 2.0) / (4.0 * (k + 2.0))

def s0a_sq_wzw(k, a):
    return (2.0 / (k + 2.0)) * math.sin(math.pi * (a + 1.0) / (k + 2.0)) ** 2

def kappa_wzw(k):
    return min(-math.log(s0a_sq_wzw(k, a)) / h_wzw(k, a) for a in range(1, k + 1))

def tail_check(hs, kappa, delta, label):
    # hs: list of weights for indices a>=1, strictly increasing; delta <= all consecutive gaps
    assert all(hs[i+1] - hs[i] >= delta - 1e-14 for i in range(len(hs)-1)), label
    hmax = hs[-1]
    points = [0.0, hmax * 1.25, hmax + 0.1]
    for h in hs:
        points.append(h)
        points.append(max(0.0, h - 1e-9))
        points.append(h + 1e-9)
    for i in range(len(hs)-1):
        points.append(0.5 * (hs[i] + hs[i+1]))
    points = sorted(set(points))
    checks = 0
    for Delta in points:
        lhs = sum(math.exp(-kappa * h) for h in hs if h > Delta)
        rhs = math.exp(-kappa * Delta) / (1.0 - math.exp(-kappa * delta))
        assert lhs <= rhs + 1e-12 * max(1.0, rhs), (label, Delta, lhs, rhs)
        checks += 1
    return checks

checks = 0
# Ising
h_ising = [1.0/16.0, 1.0/2.0]
delta_ising = 1.0/16.0
assert min(h_ising[i+1]-h_ising[i] for i in range(len(h_ising)-1)) >= delta_ising
# A1 check for Ising with C=1,kappa=1
assert 0.5 <= math.exp(-1.0/16.0) and 0.25 <= math.exp(-1.0/2.0)
checks += tail_check(h_ising, 1.0, delta_ising, "Ising")
print("ISING h=(0,1/16,1/2) delta=%.6f kappa=1 factor=%.6f" % (delta_ising, 1.0/(1.0-math.exp(-delta_ising))))

# SU(2)_k
for k in range(1, 13):
    hs = [h_wzw(k, a) for a in range(1, k + 1)]
    gaps = [h_wzw(k, a+1) - h_wzw(k, a) for a in range(k)]
    delta = min(gaps)
    assert abs(delta - 3.0/(4.0*(k+2.0))) < 1e-14
    # non-equidistant: gaps strictly increase
    assert all(gaps[i+1] > gaps[i] + 1e-14 for i in range(len(gaps)-1)) if len(gaps) >= 2 else True
    kap = kappa_wzw(k)
    # A1 with C=1 by definition of kappa
    assert all(s0a_sq_wzw(k, a) <= math.exp(-kap * h_wzw(k, a)) + 1e-12 for a in range(1, k+1))
    c = tail_check(hs, kap, delta, "SU2_k%d" % k)
    checks += c
    if k <= 5:
        pref = 1.0/(1.0-math.exp(-kap*delta))
        print("SU2 k=%d delta=%.8f kappa=%.8f factor=%.6f checks=%d" % (k, delta, kap, pref, c))
print("SU2_KS_CHECKED=1..12 ALL_UNIFORM_GAP=YES ALL_NON_EQUIDISTANT=YES")

# Synthetic equidistant profile
delta = 1.0
kappa = 1.0
c = 0.1
hs = [a * delta for a in range(1, 9)]
assert all(hs[i+1]-hs[i] == delta for i in range(len(hs)-1))
s00sq = 1.0 - c/(math.exp(kappa*delta) - 1.0)
assert s00sq > 0
checks += tail_check(hs, kappa, delta, "equidistant")
print("EQUIDISTANT delta=1 kappa=1 c=0.1 |S00|^2=%.6f factor=%.6f" % (s00sq, 1.0/(1.0-math.exp(-kappa*delta))))

# Counterexample: gaps -> 0 (no uniform delta > 0)
gaps = [1.0/((a+1.0)*(a+2.0)) for a in range(0, 2000)]
print("NO_UNIFORM_GAP h_a=1-1/(a+1) delta_min_first2000=%.8f LIMIT=0" % min(gaps))
assert min(gaps) < 1e-6

print("TAIL_SCAN_CHECKS=%d" % checks)
print("RESULT: SPECTRAL_SPACING_FACTOR_UNIFORM_GAP")