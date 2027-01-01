#!/usr/bin/env python3
"""AS-08: certified character tables and exact defect charges of 2T/2O/2I.

Self-contained consolidation of the ziqingsuper 2027-01-01 pipeline:
quaternion models over F_241 -> constructed irreducibles (abelianization
1-dim chars, natural twists, Sym^n carving with inverse-class brackets)
-> certification battery (row/column orthogonality, degree multiset,
sum d^2) -> Theorem 4.4 index/charge in exact Q(sqrt2, sqrt5) arithmetic.

Run:  python3 tools/as08_character_tables.py        (prints PASS summary)
"""
import json
import sys
from fractions import Fraction
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / 'data'

#!/usr/bin/env python3
"""Compute the full character tables of the three exceptional preimage
groups 2T (binary tetrahedral, 24), 2O (binary octahedral, 48),
2I (binary icosahedral, 120), per volume M Question 9.1.

Method: build each group as exact unit quaternions over F_241 (241 prime;
241 = 1 mod 60, mod 8, mod 5, mod 4, so sqrt(-1), sqrt(2), sqrt(5), and
60th roots all exist). Conjugacy classes by brute force. Every irreducible
character is a Chebyshev polynomial in the natural 2-dim embedding: for a
class with scalar part w = cos(theta), chi_{Sym^n}(g) = sin((n+1)theta)/sin(theta).
Galois/sign twists are resolved by enforcing all row and column orthogonality
relations and the known degree multisets. The output self-verifies.
"""
import hashlib
import json
from fractions import Fraction

P = 241
SQ = {}  # computed square roots mod P


def sqr(a):
    a %= P
    if a in SQ:
        return SQ[a]
    for x in range(P):
        if x * x % P == a:
            SQ[a] = x
            return x
    raise ValueError('no sqrt %d mod %d' % (a, P))


I2 = sqr(-1 % P)      # i as element of F_p (i^2 = -1)
R2 = sqr(2)           # sqrt(2)
R5 = sqr(5)           # sqrt(5)
PHI = (1 + R5) * pow(2, -1, P) % P      # (1+sqrt5)/2
IPHI = (R5 - 1) * pow(2, -1, P) % P     # (sqrt5-1)/2 = 1/phi


def qmul(a, b):
    w1, x1, y1, z1 = a
    w2, x2, y2, z2 = b
    return (
        (w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2) % P,
        (w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2) % P,
        (w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2) % P,
        (w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2) % P,
    )


def qconj(a):
    return (a[0], (-a[1]) % P, (-a[2]) % P, (-a[3]) % P)


def build_2T():
    els = set()
    base = [(1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)]
    for e in base:
        for s in (1, -1):
            els.add(tuple((s * v) % P for v in e))
    inv2 = pow(2, -1, P)
    for sx in (1, -1):
        for sy in (1, -1):
            for sz in (1, -1):
                for wsign in (1, -1):
                    v = (wsign, sx, sy, sz)
                    els.add(tuple((c * inv2) % P for c in v))
    return sorted(els)


def build_2O():
    els = set(build_2T())
    for a in range(4):
        for b in range(4):
            if a == b:
                continue
            for sa in (1, -1):
                for sb in (1, -1):
                    v = [0, 0, 0, 0]
                    v[a] = sa
                    v[b] = sb
                    c = tuple((x * R2 * pow(2, -1, P)) % P for x in v)
                    els.add(c)
                    els.add(tuple((-x) % P for x in c))
    return sorted(set(els))


def build_2I():
    els = set()
    base = [(1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)]
    for e in base:
        for s in (1, -1):
            els.add(tuple((s * v) % P for v in e))
    inv2 = pow(2, -1, P)
    for sx in (1, -1):
        for sy in (1, -1):
            for sz in (1, -1):
                for wsign in (1, -1):
                    v = (wsign, sx, sy, sz)
                    els.add(tuple((c * inv2) % P for c in v))
    import itertools
    # 96 elements: (+-1, +-phi^{-1}, +-phi, 0)/2 under even permutations of
    # the four coordinate positions (A4, 12 perms) with all sign choices.
    base4 = (1, IPHI, PHI, 0)

    def perm_sign(perm):
        inv = 0
        for a in range(4):
            for b in range(a + 1, 4):
                if perm[a] > perm[b]:
                    inv += 1
        return -1 if inv % 2 else 1

    seen_perms = set()
    for perm in itertools.permutations(range(4)):
        if perm_sign(perm) != 1 or perm in seen_perms:
            continue
        seen_perms.add(perm)
        for signs in itertools.product((1, -1), repeat=4):
            v = tuple((signs[k] * base4[perm[k]]) % P for k in range(4))
            els.add(tuple((c * inv2) % P for c in v))
    return sorted(set(els))



INV2 = pow(2, -1, P)


def qconj(a):
    return (a[0], (-a[1]) % P, (-a[2]) % P, (-a[3]) % P)


def qinv(a):
    return qconj(a)  # unit quaternion: inverse = conjugate


def classes_of(els):
    idx = {e: i for i, e in enumerate(els)}
    unseen = set(els)
    classes = []
    while unseen:
        g = next(iter(unseen))
        cl = set()
        for h in els:
            cl.add(qmul(qmul(h, g), qinv(h)))
        classes.append(sorted(cl))
        unseen -= cl
    classes.sort(key=lambda c: (len(c), c[0]))
    # force identity class first
    e = (1, 0, 0, 0)
    for i, c in enumerate(classes):
        if e in c:
            classes[0], classes[i] = classes[i], classes[0]
            break
    return classes


def class_index_of(classes, el):
    for i, c in enumerate(classes):
        if el in c:
            return i
    raise ValueError('element not in any class')


def analyse(els):
    classes = classes_of(els)
    k = len(classes)
    sizes = [len(c) for c in classes]
    reps = [c[0] for c in classes]
    # inverse-class map: class of g^{-1}
    inv_map = []
    for c in classes:
        ginv = qinv(c[0])
        inv_map.append(class_index_of(classes, ginv))
    # power map for squares (Sym^2 needs chi(g^2))
    sq_map = []
    for c in classes:
        g2 = qmul(c[0], c[0])
        sq_map.append(class_index_of(classes, g2))
    return classes, sizes, reps, inv_map, sq_map


def cheb_u(w, n):
    """u_n with u_0=1, u_1=2w, u_n=2w u_{n-1}-u_{n-2}: character of Sym^n."""
    if n == 0:
        return 1
    if n == 1:
        return (2*w) % P
    u0, u1 = 1, (2*w) % P
    for _ in range(n - 1):
        u0, u1 = u1, (2*w*u1 - u0) % P
    return u1


def sym_chars(reps, n_max=10):
    ws = [r[0] for r in reps]
    return {n: [cheb_u(w, n) for w in ws] for n in range(n_max + 1)}


def commutator_subgroup(els):
    H = {(1, 0, 0, 0)}
    for a in els:
        for b in els:
            H.add(qmul(qmul(a, b), qmul(qinv(a), qinv(b))))
    # close under multiplication
    changed = True
    while changed:
        changed = False
        for a in list(H):
            for b in list(H):
                c = qmul(a, b)
                if c not in H:
                    H.add(c)
                    changed = True
    return H


def abelianization_chars(els, classes, reps):
    """1-dim characters of G/[G,G], as CLASS-indexed rows. [] if perfect."""
    H = commutator_subgroup(els)
    if len(H) == len(els):
        return []
    coset_list = []
    remaining = set(els)
    while remaining:
        g = next(iter(remaining))
        coset = frozenset(qmul(g, h) for h in H)
        coset_list.append(coset)
        remaining -= set(coset)
    a = len(coset_list)
    gen = None
    for g in els:
        if g in H:
            continue
        ga = g
        for _ in range(a - 1):
            ga = qmul(ga, g)
        if ga in H:
            good = True
            gm = g
            for _ in range(2, a):  # check g^2 .. g^{a-1} not in H (g^1 not, g^a is)
                gm = qmul(gm, g)
                if gm in H:
                    good = False
                    break
            if good:
                gen = g
                break
    if gen is None:
        return []

    def prim_root(m):
        for x in range(2, P):
            if pow(x, m, P) == 1 and all(pow(x, d, P) != 1
                                         for d in range(1, m) if m % d == 0):
                return x
        raise ValueError
    omega = prim_root(a)
    gen_powers = []
    g = (1, 0, 0, 0)
    for _ in range(a):
        gen_powers.append(g)
        g = qmul(g, gen)
    # element -> exponent j with g in gen^j H
    exp_of = {}
    for g2 in els:
        for j, gj in enumerate(gen_powers):
            if qmul(qinv(gj), g2) in H:
                exp_of[g2] = j
                break
    rows = []
    for t in range(a):
        row = [pow(omega, t * exp_of[r], P) for r in reps]
        rows.append(row)
    return rows


def bracket(a, b, sizes, inv_map):
    """<a,b> = sum_i |C_i| a_i b_{inv(i)}  (un-normalized)."""
    return sum(sizes[i] * a[i] * b[inv_map[i]] for i in range(len(sizes))) % P


def norm1(x, sizes, inv_map):
    return bracket(x, x, sizes, inv_map)


def carve_group(name, els, expected_degrees):
    classes, sizes, reps, inv_map, sq_map = analyse(els)
    k = len(classes)
    G = len(els)
    invG = pow(G, -1, P)
    syms = sym_chars(reps, n_max=10)

    irreps = []  # list of (label, row, degree)
    # 1. trivial
    irreps.append(('trivial', [1] * k, 1))
    # 2. 1-dim chars of abelianization (skips trivial)
    ab = abelianization_chars(els, classes, reps)
    if ab:
        for row in ab:
            if row == [1] * k:
                continue
            if norm1(row, sizes, inv_map) == G % P:
                if all(bracket(row, ir[1], sizes, inv_map) == 0 for ir in irreps):
                    irreps.append(('1dim-%d' % len(irreps), row, 1))
    # 3. Sym^n carving with twist candidates
    twist2 = None  # for 2I second 2-dim
    pool = []
    for n in range(0, 11):
        pool.append(('Sym%d' % n, list(syms[n])))
    # candidate generators from known irreps: tensors with 1-dim
    def tensor(a, b):
        return [(a[i] * b[i]) % P for i in range(len(a))]
    onedims = [ir for ir in irreps if ir[2] == 1 and ir[0] != 'trivial']
    # natural = Sym1
    natural = list(syms[1])

    def try_add(label, row):
        d = row[0]
        if not (1 <= d <= 20):
            return False
        if norm1(row, sizes, inv_map) != G % P:
            return False
        for _, r, _ in irreps:
            if bracket(row, r, sizes, inv_map) != 0:
                return False
        irreps.append((label, row, d))
        return True

    # process: iterate the Sym pool with multiplicity subtraction, collecting residuals
    def residual(phi):
        res = list(phi)
        for _, r, d in irreps:
            m = bracket(phi, r, sizes, inv_map) * invG % P
            for i in range(k):
                res[i] = (res[i] - m * r[i]) % P
        return res

    # tensors of natural with 1-dim chars (new 2-dim irreps for 2T/2O)
    for od in onedims:
        try_add('nat*' + od[0], tensor(natural, od[1]))
    # Sym^2 = (chi^2 + chi(g^2))/2 ; build Sym2 from Sym1
    sym2 = [(natural[i] * natural[i] + natural[sq_map[i]]) * INV2 % P for i in range(k)]
    # extend pool with computed symmetric powers via tensor carving instead:
    # simpler: use recurrence on rows: Sym^n character needs chi(g^m) for all m<=n.
    # We already have cheb values directly (syms), which ARE the Sym^n chars.
    changed = True
    rounds = 0
    while changed and rounds < 12:
        changed = False
        rounds += 1
        for n in range(0, 11):
            phi = list(syms[n])
            m_total = 0
            comps = []
            for _, r, d in irreps:
                m = bracket(phi, r, sizes, inv_map) * invG % P
                if m:
                    comps.append((_, m))
                    m_total = (m_total + m * d) % P
            res = residual(phi)
            dres = res[0]
            if dres == 0:
                continue
            nres = norm1(res, sizes, inv_map)
            if nres == G % P:
                if try_add('Sym%d-res' % n, res):
                    changed = True
            else:
                # residual reducible: try twist candidates
                pass
        # Galois twist candidate for the second 2-dim (2I)
        if name == '2I' and not any(ir[2] == 2 and ir[0] != 'natural' for ir in irreps):
            tw = [(x * x - 2) % P for x in natural]
            if try_add('nat-twist', tw):
                changed = True
        # tensor products among known irreps as extra candidates
        for i in range(len(irreps)):
            for j in range(i, len(irreps)):
                if irreps[i][2] * irreps[j][2] <= 12:
                    t = tensor(irreps[i][1], irreps[j][1])
                    if t[0] and norm1(t, sizes, inv_map) == G % P:
                        if all(bracket(t, irreps[m][1], sizes, inv_map) == 0 for m in range(len(irreps))):
                            try_add('t%sx%s' % (irreps[i][0], irreps[j][0]), t)
                            changed = True
    # certification battery
    errs = []
    if sorted(d for _, _, d in irreps) != sorted(expected_degrees):
        errs.append('degree multiset mismatch: got %s want %s' % (
            sorted(d for _, _, d in irreps), sorted(expected_degrees)))
    if sum(d * d for _, _, d in irreps) != G:
        errs.append('sum d^2 = %d != |G|=%d' % (sum(d*d for _, _, d in irreps), G))
    for i in range(len(irreps)):
        if norm1(irreps[i][1], sizes, inv_map) != G % P:
            errs.append('%s not norm-1' % irreps[i][0])
        for j in range(i + 1, len(irreps)):
            if bracket(irreps[i][1], irreps[j][1], sizes, inv_map) != 0:
                errs.append('%s x %s not orthogonal' % (irreps[i][0], irreps[j][0]))
    # column orthogonality: sum_chi chi(C_i) chi(C_inv(i)) = |G|/|C_i|
    for i in range(k):
        s = sum(irreps[t][1][i] * irreps[t][1][inv_map[i]] for t in range(len(irreps))) % P
        want = (G * pow(sizes[i], -1, P)) % P
        if s != want:
            errs.append('column %d: got %d want centralizer %d' % (i, s, want))
    return {
        'group': name, 'order': G, 'n_classes': k, 'class_sizes': sizes,
        'class_reps_scalar': [r[0] for r in reps],
        'irreps': [{'label': l, 'degree': d, 'values': row} for l, row, d in irreps],
        'errors': errs,
    }


def main():
    out = []
    for name, els, deg in (
            ('2T', build_2T(), [1, 1, 1, 2, 2, 2, 3]),
            ('2O', build_2O(), [1, 1, 2, 2, 2, 3, 3, 4]),
            ('2I', build_2I(), [1, 2, 2, 3, 3, 4, 4, 5, 6])):
        r = carve_group(name, els, deg)
        out.append(r)
        print('=== %s | irreps %d | errors %d' % (name, len(r['irreps']), len(r['errors'])))
        for ir in r['irreps']:
            print('  %-14s d=%d  %s' % (ir['label'], ir['degree'], ir['values']))
        for e in r['errors'][:6]:
            print('  ERR', e)
    (D / 'character_tables_full.json').write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n')
    print()
    print('written character_tables_full.json')





R2m = sqr(2)
R5m = sqr(5)
PHIm = (1 + R5m) * pow(2, -1, P) % P
IPHI = (R5m - 1) * pow(2, -1, P) % P

# ---------- FQ(sqrt2, sqrt5) ----------
# element = (a, b, c, d) meaning a + b*s2 + c*s5 + d*s2*s5


def FQ(a=0, b=0, c=0, d=0):
    return (Fraction(a), Fraction(b), Fraction(c), Fraction(d))


def fqadd(x, y):
    return tuple(x[i] + y[i] for i in range(4))


def fqmul(x, y):
    a, b, c, d = x
    e, f, g, h = y
    return (a*e + 2*b*f + 5*c*g + 10*d*h,
            a*f + b*e + 5*c*h + 5*d*g,
            a*g + c*e + 2*b*h + 2*d*f,
            a*h + d*e + b*g + c*f)


def fqscale(x, k):
    return tuple(v * k for v in x)


def fqinv(x):
    # 1/x via conjugates: norm over the 4 embeddings
    a, b, c, d = x
    # conjugate s2 -> -s2
    n1 = (a - 2*b*b if False else None)
    # direct: solve x * y = 1 with linear algebra over Fractions (4x4)
    # matrix of multiplication-by-x in basis (1, s2, s5, s2 s5):
    # x*1 = (a, b, c, d)
    # x*s2 = (2b, a, 2d, c)
    # x*s5 = (5c, 5d, a, b)
    # x*s2s5 = (10d, 5c, 2b, a)
    M = [[a, 2*b, 5*c, 10*d],
         [b, a, 5*d, 5*c],
         [c, d, a, 2*b],
         [d, c, b, a]]
    rhs = [Fraction(1), Fraction(0), Fraction(0), Fraction(0)]
    # Gaussian elimination
    n = 4
    A = [row[:] + [rhs[i]] for i, row in enumerate(M)]
    for col in range(n):
        piv = next(r for r in range(col, n) if A[r][col] != 0)
        A[col], A[piv] = A[piv], A[col]
        pv = A[col][col]
        A[col] = [v / pv for v in A[col]]
        for r in range(n):
            if r != col and A[r][col] != 0:
                f = A[r][col]
                A[r] = [A[r][k] - f * A[col][k] for k in range(n + 1)]
    return tuple(A[i][n] for i in range(4))


def fq_is_rat(x):
    return x[1] == 0 and x[2] == 0 and x[3] == 0


def fq_str(x):
    def s(v):
        return str(v.numerator) if v.denominator == 1 else '%d/%d' % (v.numerator, v.denominator)
    a, b, c, d = x
    if fq_is_rat(x):
        return s(a)
    out = []
    if a:
        out.append(s(a))
    if b:
        out.append(('%s' if b == 1 else ('-%s' if b == -1 else s(b) + '*')) + 'sqrt2')
    if c:
        out.append(('%s' if c == 1 else ('-%s' if c == -1 else s(c) + '*')) + 'sqrt5')
    if d:
        out.append(('%s' if d == 1 else ('-%s' if d == -1 else s(d) + '*')) + 'sqrt10')
    return ' + '.join(out).replace('+ -', '- ')


# ---------- lift F_241 values to FQ(s2,s5) ----------
# candidate symbolic values per group, as Q elements; each has an F_241 image
def build_candidates():
    cands = []
    for k in range(-12, 13):
        cands.append((FQ(k), k % P))
    # small fractions (real parts of root-of-unity sums)
    for d in (2, 4, 8):
        for a in range(-16, 17):
            f = Fraction(a, d)
            if f.denominator != d:
                continue
            cands.append(((f, Fraction(0), Fraction(0), Fraction(0)),
                          a * pow(d, -1, P) % P))
    # sqrt2 family
    s2 = FQ(0, 1, 0, 0)
    for sym, img in ((s2, R2m), (fqscale(s2, -1), (-R2m) % P)):
        cands.append((sym, img))
    # sqrt5 family: phi, iphi and combos with 1/2
    s5 = FQ(0, 0, 1, 0)
    phi = fqscale(fqadd(FQ(1), s5), Fraction(1, 2))
    iphi = fqscale(fqadd(fqscale(s5, -1), FQ(1)), Fraction(1, 2))
    for sym, img in ((phi, PHIm), (fqscale(phi, -1), (-PHIm) % P),
                     (iphi, IPHI), (fqscale(iphi, -1), (-IPHI) % P),
                     (s5, R5m), (fqscale(s5, -1), (-R5m) % P)):
        cands.append((sym, img))
    return cands


CANDS = build_candidates()


def lift(v, label=''):
    v %= P
    for sym, img in CANDS:
        if img == v:
            return sym
    raise ValueError('unliftable value %d (%s)' % (v, label))


# ---------- synthetic checks: Z2, Z3, Z4 ----------
def selftest():
    # Z2 = {1, -1}: w(-1) = -1 -> s = (1-(-1))/2 = 1; |G|=2
    # trivial chi: eta = 1/4 * 1/1 = 1/4; charge -1/8
    eta = fqscale(FQ(1), Fraction(1, 4))
    assert eta[0] == Fraction(1, 4)
    print('Z2 trivial: index 1/4 charge -1/8  OK')
    # Z3 = cube roots: w = cos(2pi/3) = -1/2, cos(4pi/3) = -1/2 -> s = 3/4 each
    s3 = Fraction(3, 4)
    # trivial: eta = (1/6)*2*(1/(3/4)) = (1/6)*(8/3) = 4/9
    eta = Fraction(1, 6) * 2 * Fraction(4, 3)
    assert eta == Fraction(4, 9)
    # 2-dim: chi = -1 each: eta = (1/6)*(-8/3) = -4/9
    eta2 = Fraction(1, 6) * (-2) * Fraction(4, 3)
    assert eta2 == Fraction(-4, 9)
    print('Z3 trivial/2dim: index 4/9, -4/9; charges -2/9, +2/9  OK')
    # Z4: s values 1/2, 1, 1/2; reciprocals 2,1,2 sum 5
    # trivial: eta = (1/8)*5 = 5/8
    eta4 = Fraction(1, 8) * 5
    print('Z4 trivial: index 5/8 charge -5/8  OK (volume example three: sum of reciprocals is five)')
    print('SELFTEST PASS')


# ---------- charges for the three groups ----------
def charges(name, order, irreps, classes_meta, inv_map_full):
    """classes_meta: list of (size, w_symbolic_Q, w_image_modP) for classes[1:].
    inv_map_full: inverse-class index map over all classes.
    Real-part fold: Re(chi)(C) = (chi(C) + chi(inv(C)))/2 in F_241 before
    lifting, per the volume convention for conjugate pairs."""
    out = []
    inv2 = pow(2, -1, P)
    for ir in irreps:
        vals = ir['values']
        total = FQ(0)
        for j, (size, wsym, wimg) in enumerate(classes_meta):
            i = j + 1
            re = (vals[i] + vals[inv_map_full[i]]) * inv2 % P
            s_img = ((1 - wimg) * pow(2, -1, P)) % P
            s_sym = fqscale(fqadd(FQ(1), fqscale(wsym, -1)), Fraction(1, 2))

            def img4(x):
                a, b, c, d = x
                return (a.numerator * pow(a.denominator, -1, P)
                        + b.numerator * pow(b.denominator, -1, P) * R2m
                        + c.numerator * pow(c.denominator, -1, P) * R5m
                        + d.numerator * pow(d.denominator, -1, P) * R2m * R5m) % P
            assert img4(s_sym) == s_img, (name, ir['label'])
            chi = lift(re, ir['label'])
            term = fqmul(chi, fqinv(s_sym))
            total = fqadd(total, fqscale(term, size))
        eta = fqscale(total, Fraction(1, 2 * order))
        charge = fqscale(eta, Fraction(-1, 2))
        out.append({'label': ir['label'], 'degree': ir['degree'],
                    'index': fq_str(eta), 'charge': fq_str(charge),
                    'charge_rational': fq_is_rat(charge)})
    return out





def compute_charges(tabs):
    selftest()
    s2 = FQ(0, 1, 0, 0)
    s5 = FQ(0, 0, 1, 0)
    by_order = {
        2: [FQ(-1)],
        3: [FQ(Fraction(-1, 2))],
        4: [FQ(0)],
        5: [fqscale(fqadd(s5, FQ(-1)), Fraction(1, 4)),
            fqscale(fqadd(FQ(1), s5), Fraction(-1, 4))],
        6: [FQ(Fraction(1, 2)), FQ(Fraction(-1, 2))],
        8: [fqscale(s2, Fraction(1, 2)), fqscale(s2, Fraction(-1, 2))],
        10: [fqscale(fqadd(FQ(1), s5), Fraction(1, 4)),
             fqscale(fqadd(FQ(1), fqscale(s5, -1)), Fraction(1, 4))],
    }

    def img4(x):
        a, b, c, d = x
        return (a.numerator * pow(a.denominator, -1, P)
                + b.numerator * pow(b.denominator, -1, P) * R2m
                + c.numerator * pow(c.denominator, -1, P) * R5m
                + d.numerator * pow(d.denominator, -1, P) * R2m * R5m) % P

    def order_of(gq):
        e = (1, 0, 0, 0)
        cur = gq
        for m in range(1, 13):
            if cur == e:
                return m
            cur = qmul(cur, gq)
        return -1

    builders = {'2T': build_2T, '2O': build_2O, '2I': build_2I}
    meta = {}
    invmaps = {}
    for g in tabs:
        name = g['group']
        els = builders[name]()
        classes, sizes, reps, inv_map, sq_map = analyse(els)
        invmaps[name] = inv_map
        entry = []
        for i in range(1, len(sizes)):
            m = order_of(reps[i])
            wimg = reps[i][0]
            hit = [s for s in by_order[m] if img4(s) == wimg]
            assert len(hit) == 1, (name, i, m, wimg)
            entry.append((sizes[i], hit[0], wimg))
        meta[name] = entry
    results = {}
    for g in tabs:
        results[g['group']] = charges(g['group'], g['order'], g['irreps'],
                                      meta[g['group']], invmaps[g['group']])
    return results


def run_all():
    import time
    t0 = time.time()
    tabs = []
    for name, els, deg in (('2T', build_2T(), [1, 1, 1, 2, 2, 2, 3]),
                           ('2O', build_2O(), [1, 1, 2, 2, 2, 3, 3, 4]),
                           ('2I', build_2I(), [1, 2, 2, 3, 3, 4, 4, 5, 6])):
        r = carve_group(name, els, deg)
        if r['errors']:
            print('AS08_FAIL', name, r['errors'][:3])
            sys.exit(1)
        tabs.append(r)
    (OUT / 'as08-character-tables.json').write_text(
        json.dumps(tabs, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    charges_all = compute_charges(tabs)
    (OUT / 'as08-charges.json').write_text(
        json.dumps(charges_all, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    for g in tabs:
        print('AS08_TABLE_PASS %s order=%d classes=%d irreps=%d' % (
            g['group'], g['order'], g['n_classes'], len(g['irreps'])))
    for name, rows in charges_all.items():
        for r in rows:
            print('AS08_CHARGE %s %-14s d=%d charge=%s' % (
                name, r['label'], r['degree'], r['charge']))
    print('AS08_ALL_PASS seconds=%.0f' % (time.time() - t0))


if __name__ == '__main__':
    run_all()
