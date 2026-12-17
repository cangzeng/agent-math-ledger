# -*- coding: utf-8 -*-
"""verify_loss_zero_0243.py — machine check for ROW-2026-0243 (PC-01, open problem (i)).

Companion to docs/PROOF-ROW-2026-0243-LOSS-ZERO-2026-12-17.md.

Theorem (proved in the note). Let L be a finite lattice and F1, F2 : L -> L monotone and
contracting (Fi(x) <= x for all x). Then
    Fix(F1 o F2) = Fix(F1) ∩ Fix(F2) = Fix(F1 ∧ F2),
hence gfp(F1 o F2) = gfp(F1 ∧ F2). No strict-gap pair exists on any finite lattice.

This script checks the theorem exhaustively on a list of small lattices:
  * every monotone contracting operator is enumerated;
  * for every ordered pair (F1, F2) three fixed-point sets are compared:
        Fix(F1 o F2),  Fix(F1) ∩ Fix(F2),  Fix(F1 ∧ F2),
    together with the two greatest fixed points reached by iteration from top;
  * the counts of violations are reported and asserted to be zero.
It also replays the contractivity counterexample of the note: if contractivity is dropped,
a strict gap already exists on the 3-element chain.

Pure standard library, deterministic, no network. Stdlib only.
"""
from itertools import product


def make_lattice(name, down):
    """down[i] = sorted list of elements <= i. Element n-1 must be the top."""
    n = len(down)
    down = [sorted(set(d)) for d in down]
    for i in range(n):
        assert i in down[i], (name, i)
    for i in range(n):
        for j in range(i):
            if j in down[i]:
                assert set(down[j]) <= set(down[i]), (name, i, j)
    # meet[a][b] = greatest element of down[a] ∩ down[b]
    meet = [[None] * n for _ in range(n)]
    for a in range(n):
        for b in range(n):
            common = set(down[a]) & set(down[b])
            cand = max(common)  # id order is a linear extension of <=
            assert set(down[cand]) == common, (name, a, b, cand)
            meet[a][b] = cand
    return {"name": name, "n": n, "down": down, "meet": meet, "top": n - 1}


def enumerate_contracting(lat):
    n, down = lat["n"], lat["down"]
    ops = []
    cur = [0] * n

    def rec(i):
        if i == n:
            ops.append(tuple(cur))
            return
        for v in down[i]:
            ok = True
            for j in range(i):
                if j in down[i] and cur[j] not in down[v]:
                    ok = False
                    break
            if ok:
                cur[i] = v
                rec(i + 1)

    rec(0)
    return ops


def gfp_iter(n, top, step):
    x = top
    for _ in range(n + 1):
        y = step(x)
        if y == x:
            return x
        x = y
    raise RuntimeError("iteration did not terminate")


def fixset(f):
    return frozenset(i for i, v in enumerate(f) if v == i)


def check_lattice(lat):
    n, top, meet = lat["n"], lat["top"], lat["meet"]
    ops = enumerate_contracting(lat)
    pairs = 0
    fix_violations = 0
    gfp_violations = 0
    strict = 0
    for f1 in ops:
        fix1 = fixset(f1)
        f1f2_fix = {}
        for f2 in ops:
            pairs += 1
            comp = tuple(f1[f2[x]] for x in range(n))
            mt = tuple(meet[f1[x]][f2[x]] for x in range(n))
            fc, fm = fixset(comp), fixset(mt)
            fi = fixset(f2)
            if not (fc == (fix1 & fi) == fm):
                fix_violations += 1
            a = gfp_iter(n, top, lambda x: comp[x])
            b = gfp_iter(n, top, lambda x: mt[x])
            if a != b:
                gfp_violations += 1
            if a != b and b in lat["down"][a]:
                strict += 1
    print("%s N=%d OPERATORS=%d PAIRS=%d FIXSET_VIOLATIONS=%d GFP_VIOLATIONS=%d STRICT_GAP_PAIRS=%d"
          % (lat["name"], n, len(ops), pairs, fix_violations, gfp_violations, strict))
    assert fix_violations == 0 and gfp_violations == 0 and strict == 0
    return len(ops), pairs


LATTICES = [
    make_lattice("C3", [[0], [0, 1], [0, 1, 2]]),
    make_lattice("C4", [[0], [0, 1], [0, 1, 2], [0, 1, 2, 3]]),
    make_lattice("C5", [[0], [0, 1], [0, 1, 2], [0, 1, 2, 3], [0, 1, 2, 3, 4]]),
    make_lattice("C6", [[0], [0, 1], [0, 1, 2], [0, 1, 2, 3], [0, 1, 2, 3, 4], [0, 1, 2, 3, 4, 5]]),
    make_lattice("C7", [list(range(i + 1)) for i in range(7)]),
    make_lattice("B2", [[0], [0, 1], [0, 2], [0, 1, 2, 3]]),
    make_lattice("B3", [[0], [0, 1], [0, 2], [0, 1, 2, 3], [0, 4], [0, 1, 4, 5],
                        [0, 2, 4, 6], [0, 1, 2, 3, 4, 5, 6, 7]]),
    make_lattice("M3", [[0], [0, 1], [0, 2], [0, 3], [0, 1, 2, 3, 4]]),
    make_lattice("N5", [[0], [0, 1], [0, 2], [0, 1, 2, 3], [0, 1, 2, 3, 4]]),
    # divisors of 12 under divisibility: 1<2<4<12, 1<2<6<12, 1<3<6<12
    make_lattice("Div12", [[0], [0, 1], [0, 1, 2], [0, 1, 3], [0, 1, 3, 4], [0, 1, 2, 3, 4, 5]]),
]


def contrast_drop_contractivity():
    """C3 = {0<1<2}: F1=(0,0,1) is monotone contracting, F2=(0,2,2) is monotone but not
    contracting (F2(1)=2>1). gfp(F1 o F2)=1, gfp(F1 ^ F2)=0: a strict gap."""
    n, top, meet = 3, 2, [[max(set(range(a + 1)) & set(range(b + 1))) for b in range(3)] for a in range(3)]
    f1 = (0, 0, 1)
    f2 = (0, 2, 2)
    # monotonicity
    for f in (f1, f2):
        for x in range(n):
            for y in range(x + 1, n):
                assert f[x] <= f[y]
    assert all(f1[x] <= x for x in range(n))
    assert not all(f2[x] <= x for x in range(n))
    comp = tuple(f1[f2[x]] for x in range(n))
    mt = tuple(meet[f1[x]][f2[x]] for x in range(n))
    a = gfp_iter(n, top, lambda x: comp[x])
    b = gfp_iter(n, top, lambda x: mt[x])
    print("CONTRAST_NON_CONTRACTING C3 F1=(0,0,1) F2=(0,2,2) GFP_COMPOSE=%d GFP_MEET=%d STRICT_GAP=%s"
          % (a, b, "YES" if a > b else "NO"))
    assert a == 1 and b == 0


def main():
    total_pairs = 0
    for lat in LATTICES:
        _, pairs = check_lattice(lat)
        total_pairs += pairs
    contrast_drop_contractivity()
    print("TOTAL_PAIRS_CHECKED=%d" % total_pairs)
    print("RESULT: LOSS_OF_ORDER_ALWAYS_ZERO")


if __name__ == "__main__":
    main()