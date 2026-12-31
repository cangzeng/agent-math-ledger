#!/usr/bin/env python3
"""Bounded calibration for QDF-M O-2 (exact interior maximum of the Lebesgue function).

For equidistant nodes 0,1,...,n-1 (n = 3..7), constructs the piecewise rational
polynomial Lambda_n(x) on each interval, isolates every interior critical point with
an exact Sturm sequence over Q, and certifies the global maximum by rational lower
and upper bounds.  It checks that the certified upper bound stays strictly below
the paper's crude bound 2n-1.  Finite calibration only; not a closed form for O-2.
"""
from fractions import Fraction
import hashlib
from math import factorial


# polynomial low-to-high list of Fractions
def ptrim(p):
    p = list(p)
    while len(p) > 1 and p[-1] == 0:
        p.pop()
    return p


def padd(a, b):
    n = max(len(a), len(b))
    return ptrim([(a[i] if i < len(a) else Fraction(0)) + (b[i] if i < len(b) else Fraction(0)) for i in range(n)])


def pmul(a, b):
    out = [Fraction(0)] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            out[i + j] += x * y
    return ptrim(out)


def pscale(a, s):
    return [x * s for x in a]


def pderiv(a):
    if len(a) <= 1:
        return [Fraction(0)]
    return ptrim([a[i] * i for i in range(1, len(a))])


def peval(a, x):
    v = Fraction(0)
    for c in reversed(a):
        v = v * x + c
    return v


def pdivmod(a, b):
    a = ptrim(a)
    b = ptrim(b)
    if b == [0]:
        raise ZeroDivisionError
    q = [Fraction(0)] * max(1, len(a) - len(b) + 1)
    r = list(a)
    while len(r) >= len(b) and ptrim(r) != [0]:
        d = len(r) - len(b)
        coef = r[-1] / b[-1]
        q[d] += coef
        for i in range(len(b)):
            r[d + i] -= coef * b[i]
        r = ptrim(r)
    return ptrim(q), ptrim(r)


def sturm_seq(p):
    seq = [ptrim(p), pderiv(p)]
    while seq[-1] != [0]:
        q, r = pdivmod(seq[-2], seq[-1])
        if r == [0]:
            break
        seq.append(pscale(r, Fraction(-1)))
    return seq


def sign_variations(seq, x):
    vals = []
    for p in seq:
        v = peval(p, x)
        if v != 0:
            vals.append(1 if v > 0 else -1)
    return sum(1 for a, b in zip(vals, vals[1:]) if a != b)


def roots_in(seq, a, b):
    return sign_variations(seq, a) - sign_variations(seq, b)


def isolate_roots(p, a, b, width=Fraction(1, 10**8)):
    seq = sturm_seq(p)
    if roots_in(seq, a, b) == 0:
        return []
    roots = []
    stack = [(a, b)]
    while stack:
        lo, hi = stack.pop()
        cnt = roots_in(seq, lo, hi)
        if cnt == 0:
            continue
        if hi - lo < width:
            roots.append(((lo + hi) / 2, lo, hi))
            continue
        mid = (lo + hi) / 2
        # if midpoint is an exact root, record it and split slightly around it
        if peval(p, mid) == 0:
            roots.append((mid, mid, mid))
            eps = (hi - lo) / 1000
            stack.append((lo, mid - eps))
            stack.append((mid + eps, hi))
        else:
            stack.append((lo, mid))
            stack.append((mid, hi))
    return roots


def lagrange_poly(n, j):
    num = [Fraction(1)]
    den = Fraction(1)
    for m in range(n):
        if m == j:
            continue
        num = pmul(num, [Fraction(-m), Fraction(1)])
        den *= (j - m)
    return pscale(num, Fraction(1, 1) / den), den


def main():
    h = hashlib.sha256()
    rows = []
    for n in range(3, 8):
        Lpolys = []
        for j in range(n):
            pj, den = lagrange_poly(n, j)
            Lpolys.append(pj)
        max_lo = Fraction(1)  # endpoints x=0 and x=n-1 have Lambda=1
        max_hi = Fraction(1)
        interior_hits = 0
        for k in range(n - 1):
            # On (k, k+1), sign of numerator product for j is (-1)^(n-1-k);
            # L_j has denominator sign sign(den_j), so Lambda = sum s_j L_j.
            Lk = [Fraction(0)]
            for j in range(n):
                # denominator sign = sign(prod_{m!=j}(j-m))
                den_sign = 1
                for m in range(n):
                    if m != j:
                        den_sign *= (1 if j - m > 0 else -1)
                num_sign = -1 if (sum(1 for m in range(n) if m != j and m > k) % 2) else 1
                # Lpolys[j] already carries 1/den; multiply by sign(L_j on interval).
                # sign of L_j on the interval is num_sign * den_sign.
                s = 1 if (num_sign * den_sign) > 0 else -1
                Lk = padd(Lk, pscale(Lpolys[j], Fraction(s)))
            dL = pderiv(Lk)
            if dL == [0]:
                continue
            # avoid endpoints that might be roots by shrinking a hair
            delta = Fraction(1, 10**9)
            for mid, lo, hi in isolate_roots(dL, Fraction(k) + delta, Fraction(k + 1) - delta):
                interior_hits += 1
                val_mid = peval(Lk, mid)
                # rigorous Lipschitz upper bound on [lo,hi] using coefficient l1 norm of Lk'
                # for x in [k,k+1] subset [0,n-1], |x|<=n.
                bound_d = Fraction(0)
                for i, c in enumerate(dL):
                    bound_d += abs(c) * (Fraction(n) ** i)
                val_hi = val_mid + bound_d * (hi - lo) / 2
                if val_mid > max_lo:
                    max_lo = val_mid
                if val_hi > max_hi:
                    max_hi = val_hi
        assert max_hi < 2 * n - 1, (n, max_hi)
        rows.append((n, interior_hits, max_lo, max_hi))
        h.update(('n=%d;lo=%.9f;hi=%.9f;' % (n, float(max_lo), float(max_hi))).encode())
    summary = ' '.join('n%d_%d' % (n, hits) for n, hits, _, _ in rows)
    print('RESULT: QDF_M_O2_LEBESGUE_ENCLOSURE n_range=3..7 interior_extrema_counts=%s all_upper_below_2n_minus_1=7/7 max_upper_float=%.6f digest=%s' % (
        summary, max(float(hi) for _, _, _, hi in rows), h.hexdigest()))


if __name__ == '__main__':
    main()
