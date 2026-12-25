#!/usr/bin/env python3
"""Crown family and the equality d(P)=w(P) for QGB-13 (ROW-2026-0347/A1-artifact).

Conventions (identical to checker/twoboundary_census_n6.py):
    d(P) = n - rank_{F2}(Z_P), where Z_P is the strict-order matrix (rows = upper sets);
    w(P) = width, i.e. the largest antichain.

What this checker establishes, and nothing more:

  (A) For every k with 2 <= k <= 30 the crown S_k (k lower elements a_i, k upper
      elements b_j, a_i < b_i and a_i < b_{i+1}, indices mod k) satisfies
          d(S_k) = k + 1  and  w(S_k) = k,
      hence d - w = 1 for infinitely many posets. The family is explicit, so the
      equality d(P) = w(P) is not a theorem about all posets, and any structural
      characterisation must exclude every S_k.

  (B) Over all 4473 labelled posets on n <= 5 elements exactly 266 have d > w
      (this reproduces the count recorded in Volume K), and every one of them
      contains an induced 2+2 (the diamond).

  (C) Over all 130023 labelled posets on 6 elements exactly 11690 have d > w;
      120 of them contain no induced 2+2, and those 120 are exactly the labelled
      copies of S_3 (120 = 6!/6, the index of Aut(S_3) in S_6).

The width search uses the theorem d >= w (Volume K, Theorem 2.3): to decide
d == w it is enough to exhibit an antichain of size d. Only when no such antichain
exists is the full width computed, via Dilworth's theorem (width = n - maximum
matching of the comparability bipartite graph).

Stdlib only, deterministic stdout. Run from the repository root:
    python3 checker/crown_family.py
"""

K_MAX = 30


# ---------------------------------------------------------------- poset basics

def lt_masks(up):
    n = len(up)
    lt = [0] * n
    for i, u in enumerate(up):
        x = u
        while x:
            b = x & -x
            j = b.bit_length() - 1
            x -= b
            lt[j] |= 1 << i
    return lt


def rank_f2(rows):
    basis = []
    for v in rows:
        x = v
        for b in basis:
            x = min(x, x ^ b)
        if x:
            basis.append(x)
            basis.sort(reverse=True)
    return len(basis)


def d_of(up):
    return len(up) - rank_f2(list(up))


def has_antichain_of_size(up, k):
    """True iff up has an antichain of size exactly k (early-exit search)."""
    n = len(up)
    if k <= 1:
        return k == 1 or k == 0
    if k > n:
        return False
    lt = lt_masks(up)
    from itertools import combinations
    for sub in combinations(range(n), k):
        ok = True
        for i in range(k):
            a = sub[i]
            for j in range(i + 1, k):
                b = sub[j]
                if ((up[a] >> b) & 1) or ((up[b] >> a) & 1):
                    ok = False
                    break
            if not ok:
                break
        if ok:
            return True
    return False


def width_matching(up):
    """Width by Dilworth: n minus the maximum matching of the comparability graph."""
    n = len(up)
    adj = [[j for j in range(n) if (up[i] >> j) & 1] for i in range(n)]
    match_r = [-1] * n

    def augment(i, seen):
        for j in adj[i]:
            if not seen[j]:
                seen[j] = True
                if match_r[j] == -1 or augment(match_r[j], seen):
                    match_r[j] = i
                    return True
        return False

    m = 0
    for i in range(n):
        if augment(i, [False] * n):
            m += 1
    return n - m


# ---------------------------------------------------------------- crown family

def crown(k):
    """Upper-set masks of the crown S_k on 2k elements: a_i < b_i, a_i < b_{i+1}."""
    n = 2 * k
    up = [0] * n
    for i in range(k):
        up[i] = (1 << (k + i)) | (1 << (k + (i + 1) % k))
    return tuple(up)


# ---------------------------------------------------------------- 2+2 detector

def has_22(up):
    """True iff up contains an induced 2+2: incomparable a,b below incomparable c,d."""
    n = len(up)
    for a in range(n):
        for b in range(a + 1, n):
            if ((up[a] >> b) & 1) or ((up[b] >> a) & 1):
                continue
            common = up[a] & up[b]
            cand = [c for c in range(n) if (common >> c) & 1]
            for i in range(len(cand)):
                for j in range(i + 1, len(cand)):
                    c, dd = cand[i], cand[j]
                    if not (((up[c] >> dd) & 1) or ((up[dd] >> c) & 1)):
                        return True
    return False


def is_crown3(up):
    """True iff up is isomorphic to S_3: three lower elements a_i and three upper
    elements b_j with a_i < b_i, a_i < b_{i+1} (indices mod 3) and no further
    comparabilities. Detection: the lower elements are exactly those with two
    upper covers forming a 6-cycle on the 3 + 3 split."""
    n = len(up)
    if n != 6:
        return False
    low = []
    high = []
    for i in range(n):
        uppers = [j for j in range(n) if (up[i] >> j) & 1]
        if len(uppers) == 2 and not (((up[uppers[0]] >> uppers[1]) & 1)
                                     or ((up[uppers[1]] >> uppers[0]) & 1)):
            low.append(i)
        elif not uppers:
            high.append(i)
        else:
            return False
    if len(low) != 3 or len(high) != 3:
        return False
    lowset = set(low)
    # every upper element must be covered by exactly two lower elements
    for j in high:
        cnt = sum(1 for i in low if (up[i] >> j) & 1)
        if cnt != 2:
            return False
    # the 2-regular bipartite graph on low/high must be a single 6-cycle
    seen = {low[0]}
    stack = [low[0]]
    while stack:
        x = stack.pop()
        for j in range(n):
            if not ((up[x] >> j) & 1):
                continue
            for i in low:
                if i not in seen and ((up[i] >> j) & 1):
                    seen.add(i)
                    stack.append(i)
    return len(seen) == 3


# ---------------------------------------------------------------- poset census

def enumerate_posets(maxn):
    sets = {0: {()}}
    for n in range(1, maxn + 1):
        prev = sets[n - 1]
        cur = set()
        newbit = 1 << (n - 1)
        full = newbit - 1
        for up in prev:
            lt = [0] * (n - 1)
            for i, u in enumerate(up):
                x = u
                while x:
                    b = x & -x
                    j = b.bit_length() - 1
                    x -= b
                    lt[j] |= 1 << i
            is_ideal = [False] * (1 << (n - 1))
            is_filter = [False] * (1 << (n - 1))
            for s in range(1 << (n - 1)):
                ok = okf = True
                for i in range(n - 1):
                    if (s >> i) & 1:
                        if lt[i] & ~s:
                            ok = False
                        if up[i] & ~s:
                            okf = False
                is_ideal[s] = ok
                is_filter[s] = okf
            for dd in range(1 << (n - 1)):
                if not is_ideal[dd]:
                    continue
                allow = full
                x = dd
                while x:
                    b = x & -x
                    i = b.bit_length() - 1
                    x -= b
                    allow &= up[i]
                u = allow & ~dd
                sub = u
                while True:
                    if is_filter[sub]:
                        nu = list(up) + [sub]
                        for i in range(n - 1):
                            if (dd >> i) & 1:
                                nu[i] |= newbit
                        cur.add(tuple(nu))
                    if sub == 0:
                        break
                    sub = (sub - 1) & u
        sets[n] = cur
    return sets


def classify(up):
    """Return (d, w). Uses d == w iff an antichain of size d exists."""
    n = len(up)
    d = d_of(up)
    if has_antichain_of_size(up, d):
        return d, d
    return d, width_matching(up)


def main():
    print('CHECKER=submissions/ROW-2026-0347/A1-artifact/crown_family.py')
    print('DOMAIN=crown_family_k_2_to_%d_plus_labelled_posets_n_le_6' % K_MAX)

    # (A) the infinite family
    ok_crown = True
    for k in range(2, K_MAX + 1):
        up = crown(k)
        n = 2 * k
        r = rank_f2(list(up))
        d = n - r
        w = width_matching(up)
        print('K=%d N=%d W=%d RANK=%d D=%d EXCESS=%d' % (k, n, w, r, d, d - w))
        if not (d == k + 1 and w == k):
            ok_crown = False
    print('CROWN_ALL_EXCESS_ONE=%s' % ('yes' if ok_crown else 'no'))

    # (B) n <= 5: every strict-excess poset contains an induced 2+2
    sets = enumerate_posets(6)
    n5_total = n5_strict = n5_strict_22 = 0
    for n in range(1, 6):
        for up in sets[n]:
            n5_total += 1
            d, w = classify(up)
            if d > w:
                n5_strict += 1
                if has_22(up):
                    n5_strict_22 += 1
    print('N1_TO_5_TOTAL=%d N1_TO_5_STRICT=%d N1_TO_5_STRICT_WITH_22=%d'
          % (n5_total, n5_strict, n5_strict_22))

    # (C) n = 6: the 2+2-free strict-excess posets are exactly the copies of S_3
    n6_total = n6_strict = n6_strict_no22 = n6_strict_no22_s3 = 0
    for up in sorted(sets[6]):
        n6_total += 1
        d, w = classify(up)
        if d > w:
            n6_strict += 1
            if not has_22(up):
                n6_strict_no22 += 1
                if is_crown3(up):
                    n6_strict_no22_s3 += 1
    print('N6_TOTAL=%d N6_STRICT=%d N6_STRICT_NO_22=%d N6_STRICT_NO_22_S3=%d'
          % (n6_total, n6_strict, n6_strict_no22, n6_strict_no22_s3))

    passed = (
        ok_crown
        and (n5_total, n5_strict, n5_strict_22) == (4473, 266, 266)
        and (n6_total, n6_strict, n6_strict_no22, n6_strict_no22_s3) == (130023, 11690, 120, 120)
    )
    print('RESULT: CROWN_FAMILY_AND_CENSUS_%s' % ('PASS' if passed else 'FAIL'))


if __name__ == '__main__':
    main()
