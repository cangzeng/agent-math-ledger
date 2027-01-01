#!/usr/bin/env python3
"""DT 2875 replay: the degree-one count of the quintic threefold, recomputed.

Independent exact recomputation of the integer 2875 as the number of lines on a
general quintic threefold in P^4, via Schubert calculus on Gr(2,5):

    N = integral over Gr(2,5) of c_6(Sym^5 S*)        (S = tautological sub)

Method: roots of Sym^5 S* are (5-i)x + i*y (i = 0..5) with e1 = x+y, e2 = xy
the Chern classes of S*. c_6 is the product of the six roots, expanded exactly
in integers, reduced to the e1/e2 basis via the Newton recursion, then
multiplied out in the Schubert ring of Gr(2,5) with strict Pieri rules
(horizontal strips: at most one box per column; vertical strips: at most one
box per row). The integral is the coefficient of the point class sigma_(3,3).

Self-checks (all must PASS):
  1. Gr(2,4): integral of sigma_1^4 = 2            (two lines meet 4 lines)
  2. Gr(2,4): integral of c_4(Sym^3 S*) = 27       (27 lines on a cubic surface)
  3. Gr(2,5): integral of sigma_1^6 = 5            (Catalan C_3)
  4. Gr(2,5): integral of c_6(Sym^3 S*) = 0        (excess: Fano surface)
  5. TARGET:   integral of c_6(Sym^5 S*) = 2875
"""
from fractions import Fraction

# ---------- partitions in the 2 x k box ----------
def partitions(k):
    """All (a, b) with k >= a >= b >= 0."""
    out = []
    for a in range(k + 1):
        for b in range(a + 1):
            out.append((a, b))
    return out


def pierre1(lam, k):
    """sigma_1 * sigma_lam : add one box anywhere valid."""
    a, b = lam
    out = set()
    if a + 1 <= k:
        out.add((a + 1, b))
    if b + 1 <= a:  # keep a >= b
        out.add((a, b + 1))
    return out


def pierre_h(lam, k, size):
    """horizontal strip of given size: add boxes, at most one per column.
    size 2 only is needed here; implemented generally via recursion."""
    a, b = lam
    res = set()

    def rec(cur, remaining, used_cols):
        if remaining == 0:
            res.add(cur)
            return
        ca, cb = cur
        # extend row 1 (columns > ca)
        for col in range(max(ca + 1, 0), 10):
            if col not in used_cols and col <= k and ca + 1 <= k:
                # column index of new box in row 1 is ca+1 (0-based col ca)
                pass
        # simpler: 0-based columns: row1 occupies cols 0..ca-1, row2 0..cb-1
        # new box in row1 at col ca, row2 at col cb
        if ca + 1 <= k and ca not in used_cols:
            rec((ca + 1, cb), remaining - 1, used_cols | {ca})
        if cb + 1 <= ca and cb not in used_cols:
            rec((ca, cb + 1), remaining - 1, used_cols | {cb})
    rec(lam, size, set())
    return res


def pierre_v(lam, k, size):
    """vertical strip: add boxes, at most one per row. In a 2-row partition a
    vertical strip of size 2 must add one box to each row: (a+1, b+1)."""
    a, b = lam
    if size == 1:
        out = set()
        if a + 1 <= k:
            out.add((a + 1, b))
        if b + 1 <= a:
            out.add((a, b + 1))
        return out
    if size == 2:
        return {(a + 1, b + 1)} if a + 1 <= k else set()
    raise ValueError(size)


def mul_s1(cls, k):
    out = {}
    for lam, c in cls.items():
        for mu in pierre1(lam, k):
            out[mu] = out.get(mu, 0) + c
    return out


def mul_s11(cls, k):
    out = {}
    for lam, c in cls.items():
        for mu in pierre_v(lam, k, 2):
            out[mu] = out.get(mu, 0) + c
    return out


def mul_e2(cls, k):
    """e2 = c2(S*) = sigma_{1,1}."""
    return mul_s11(cls, k)


def integral(cls, point):
    return cls.get(point, 0)


# ---------- symmetric polynomial reduction: poly in x,y -> basis e1^p e2^q ----------
def xy_to_e(monomials):
    """monomials: dict (a, b) -> int coefficient of x^a y^b (a >= b, symmetric
    polynomial so only pairs appear). Returns dict (p, q) -> Fraction for
    e1^p * e2^q."""
    out = {}
    for (a, b), c in monomials.items():
        assert a >= b
        # x^a y^b + x^b y^a = e2^b * s_{a-b}; for a == b the monomial is its
        # own mirror: x^a y^a = e2^a (single term, no doubling).
        m = a - b
        if m == 0:
            out[(0, b)] = out.get((0, b), Fraction(0)) + c
            continue
        # c is the PAIR-SUM c_ab + c_ba = 2 c_ab (polynomial is symmetric);
        # the pair contributes c_ab * (x^a y^b + x^b y^a).
        half = Fraction(c, 2)
        # s_m = sum_j (-1)^j * m/(m-j) * C(m-j, j) e1^{m-2j} e2^j  (Newton)
        for j in range(0, m // 2 + 1):
            coef = Fraction((-1) ** j * m, m - j) * binom(m - j, j)
            out[(m - 2 * j, j + b)] = out.get((m - 2 * j, j + b), Fraction(0)) + half * coef
    return out


def binom(n, k):
    from math import comb
    return comb(n, k)


def expand_roots(roots):
    """product of linear forms (ai x + bi y) -> symmetric dict (a,b)->int,
    keeping only a >= b via symmetrization."""
    poly = {(0, 0): 1}  # (exponent of x, exponent of y) -> coeff
    for ai, bi in roots:
        nxt = {}
        for (px, py), c in poly.items():
            nxt[(px + 1, py)] = nxt.get((px + 1, py), 0) + c * ai
            nxt[(px, py + 1)] = nxt.get((px, py + 1), 0) + c * bi
        poly = nxt
    # symmetrize: group (a,b) with (b,a)
    sym = {}
    for (a, b), c in poly.items():
        key = (max(a, b), min(a, b))
        sym[key] = sym.get(key, 0) + c
    return sym


def schubert_eval(e_basis, k):
    """Evaluate sum c_{p,q} e1^p e2^q in the Schubert ring; return full class."""
    total = {(0, 0): 1}
    for (p, q), c in sorted(e_basis.items()):
        term = {(0, 0): 1}
        for _ in range(p):
            term = mul_s1(term, k)
        for _ in range(q):
            term = mul_e2(term, k)
        for lam, cc in term.items():
            total[lam] = total.get(lam, 0) + cc * int(c)
    return total


def c_sym_d(d):
    """Chern class c_{d+1}(Sym^d S*) = product of roots (d+1 roots), as
    (e1,e2)-basis dict."""
    roots = [(d - i, i) for i in range(d + 1)]
    sym = expand_roots(roots)
    return xy_to_e(sym)


def run():
    ok = True

    def check(name, got, want):
        nonlocal ok
        status = 'PASS' if got == want else 'FAIL'
        if got != want:
            ok = False
        print('%s %s: got %s want %s' % (status, name, got, want))

    # 1. Gr(2,4): integral sigma_1^4 = 2
    cls = {(0, 0): 1}
    for _ in range(4):
        cls = mul_s1(cls, 2)
    check('Gr(2,4) int sigma_1^4', integral(cls, (2, 2)), 2)

    # 2. Gr(2,4): c_4(Sym^3 S*) = 27
    e3 = c_sym_d(3)
    cls = schubert_eval(e3, 2)
    check('Gr(2,4) int c_4(Sym^3 S*) [27 lines cubic surface]',
          integral(cls, (2, 2)), 27)

    # 3. Gr(2,5): integral sigma_1^6 = 5 (Catalan C_3)
    cls = {(0, 0): 1}
    for _ in range(6):
        cls = mul_s1(cls, 3)
    check('Gr(2,5) int sigma_1^6', integral(cls, (3, 3)), 5)

    # 4. Gr(2,5): c_6(Sym^3 S*) = 0 (excess intersection, Fano surface)
    e3b = c_sym_d(3)
    cls = schubert_eval(e3b, 3)
    check('Gr(2,5) int c_6(Sym^3 S*) [excess = 0]', integral(cls, (3, 3)), 0)

    # 5. TARGET: c_6(Sym^5 S*) = 2875
    e5 = c_sym_d(5)
    cls = schubert_eval(e5, 3)
    got = integral(cls, (3, 3))
    check('Gr(2,5) int c_6(Sym^5 S*) [lines on quintic threefold]', got, 2875)
    print('DT2875_RECOMPUTE value=%d expected=2875 match=%s' % (got, got == 2875))
    print('DT2875_ALL_PASS' if ok else 'DT2875_CHECKS_FAILED')
    return ok


if __name__ == '__main__':
    import sys
    sys.exit(0 if run() else 1)
