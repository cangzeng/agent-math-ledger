#!/usr/bin/env python3
"""Finite census for QGB-13 (Generative Boundary K, equality d(P)=w(P)).

For all labelled finite posets on n <= 6 elements:
  - d(P) = n - rank_{F2}(Z_P), where Z_P is the strict-order matrix;
  - w(P) = width;
  - verifies d(P) >= w(P) for every poset (Theorem 2.3);
  - reports the n <= 5 totals and the count of strict inequality d > w,
    which Volume K records as "all but 266 of the 4473" posets;
  - reports the n = 6 extension counts and per-width breakdown.

Stdlib only, deterministic stdout. Run from the repository root:
    python3 checker/twoboundary_census_n6.py
"""
import collections
import hashlib
import json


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
            for d in range(1 << (n - 1)):
                if not is_ideal[d]:
                    continue
                allow = full
                x = d
                while x:
                    b = x & -x
                    i = b.bit_length() - 1
                    x -= b
                    allow &= up[i]
                u = allow & ~d
                sub = u
                while True:
                    if is_filter[sub]:
                        nu = list(up) + [sub]
                        for i in range(n - 1):
                            if (d >> i) & 1:
                                nu[i] |= newbit
                        cur.add(tuple(nu))
                    if sub == 0:
                        break
                    sub = (sub - 1) & u
        sets[n] = cur
    return sets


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


def width(up):
    n = len(up)
    lt = lt_masks(up)
    best = 1
    for s in range(1, 1 << n):
        c = s.bit_count()
        if c <= best:
            continue
        ok = True
        x = s
        while x:
            b = x & -x
            i = b.bit_length() - 1
            x -= b
            if (up[i] | lt[i]) & s:
                ok = False
                break
        if ok:
            best = c
    return best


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


def main():
    sets = enumerate_posets(6)
    payload = {'counts': {}, 'per_n': {}, 'd_lt_w_violations': 0}
    print('CHECKER=checker/twoboundary_census_n6.py')
    print('DOMAIN=all_labelled_finite_posets_n_le_6')
    counts = [len(sets[n]) for n in range(1, 7)]
    print('LABELED_POSET_COUNTS=' + ','.join(map(str, counts)))
    payload['counts'] = {str(n): len(sets[n]) for n in range(1, 7)}
    assert counts == [1, 3, 19, 219, 4231, 130023]

    violations = 0
    for n in range(1, 7):
        total = len(sets[n])
        pos = 0
        eq = 0
        byw = collections.Counter()
        pos_byw = collections.Counter()
        for up in sets[n]:
            w = width(up)
            r = rank_f2(list(up))
            d = n - r
            byw[w] += 1
            if d < w:
                violations += 1
            elif d > w:
                pos += 1
                pos_byw[w] += 1
            else:
                eq += 1
        print('N=%d TOTAL=%d D_GT_W=%d D_EQ_W=%d' % (n, total, pos, eq))
        print('N=%d TOTAL_BY_WIDTH=%s' % (n, ','.join('%d:%d' % (w, byw[w]) for w in sorted(byw))))
        if pos:
            print('N=%d D_GT_W_BY_WIDTH=%s' % (n, ','.join('%d:%d' % (w, pos_byw[w]) for w in sorted(pos_byw))))
        payload['per_n'][str(n)] = {'total': total, 'd_gt_w': pos, 'd_eq_w': eq,
                                    'total_by_width': {str(w): byw[w] for w in sorted(byw)},
                                    'd_gt_w_by_width': {str(w): pos_byw[w] for w in sorted(pos_byw)}}
    payload['d_lt_w_violations'] = violations
    print('THEOREM_2_3_D_LT_W_VIOLATIONS_N_LE_6=%d' % violations)
    assert violations == 0

    le5_total = sum(payload['per_n'][str(n)]['total'] for n in range(1, 6))
    le5_pos = sum(payload['per_n'][str(n)]['d_gt_w'] for n in range(1, 6))
    print('N_LE_5_TOTAL=%d D_GT_W=%d D_EQ_W=%d' % (le5_total, le5_pos, le5_total - le5_pos))
    assert le5_total == 4473 and le5_pos == 266

    summary = json.dumps(payload, sort_keys=True, separators=(',', ':')).encode('utf-8')
    print('SUMMARY_SHA256=' + hashlib.sha256(summary).hexdigest())
    print('RESULT: N6_TWOBOUNDARY_CENSUS_PASS')


if __name__ == '__main__':
    main()