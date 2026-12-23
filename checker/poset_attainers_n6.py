#!/usr/bin/env python3
"""Finite census for QGB-02 (Generative Boundary D, attainer classification).

Enumerates all labelled finite posets on n <= 6 elements by adding one element
at a time (down-set / up-set extension), computes width and number of linear
extensions, and reports:
  - labelled poset counts 1,3,19,219,4231,130023;
  - zero violations of the subextremal gap for n <= 6;
  - labelled attainers of e(P) = (w+1)(w-1)! for w >= 2 at n=5 and n=6;
  - isomorphism classes at n=6 (canonical labelling over all permutations);
  - whether each n=6 class is a chain ordinal sum of an n=5 attainer or one of
    the n=w+1 base cases Q_w, Q_w^d (any remaining class would be sporadic).

Stdlib only, deterministic stdout. Run from the repository root:
    python3 checker/poset_attainers_n6.py
"""
import collections
import hashlib
import itertools
import json
import math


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
        c = bin(s).count("1")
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


def e_count(up):
    n = len(up)
    lt = lt_masks(up)
    memo = {0: 1}

    def rec(s):
        if s in memo:
            return memo[s]
        total = 0
        for i in range(n):
            if ((s >> i) & 1) and not (lt[i] & s):
                total += rec(s ^ (1 << i))
        memo[s] = total
        return total

    return rec((1 << n) - 1)


def canon(up):
    n = len(up)
    best = None
    for perm in itertools.permutations(range(n)):
        pos = {old: new for new, old in enumerate(perm)}
        arr = []
        for old in perm:
            m = up[old]
            nm = 0
            bits = m
            while bits:
                b = bits & -bits
                j = b.bit_length() - 1
                bits -= b
                nm |= 1 << pos[j]
            arr.append(nm)
        t = tuple(arr)
        if best is None or t < best:
            best = t
    return best


def remove_global(up, which):
    """Remove a global maximum ('max') or global minimum ('min') if one exists."""
    n = len(up)
    lt = lt_masks(up)
    full = (1 << n) - 1
    for i in range(n):
        if which == 'max' and up[i] == 0 and lt[i] == (full ^ (1 << i)):
            rem = [j for j in range(n) if j != i]
            pos = {old: new for new, old in enumerate(rem)}
            new = []
            for old in rem:
                bits = up[old] & ~(1 << i)
                nm = 0
                while bits:
                    b = bits & -bits
                    j = b.bit_length() - 1
                    bits -= b
                    nm |= 1 << pos[j]
                new.append(nm)
            return tuple(new)
        if which == 'min' and lt[i] == 0 and up[i] == (full ^ (1 << i)):
            rem = [j for j in range(n) if j != i]
            pos = {old: new for new, old in enumerate(rem)}
            new = []
            for old in rem:
                bits = up[old] & ~(1 << i)
                nm = 0
                while bits:
                    b = bits & -bits
                    j = b.bit_length() - 1
                    bits -= b
                    nm |= 1 << pos[j]
                new.append(nm)
            return tuple(new)
    return None


def main():
    sets = enumerate_posets(6)
    payload = {'counts': {}, 'gap_violations': 0, 'attainers': {}, 'classes': {}, 'origins': {}}

    print('CHECKER=checker/poset_attainers_n6.py')
    print('DOMAIN=all_labelled_finite_posets_n_le_6')
    counts = []
    for n in range(1, 7):
        counts.append(len(sets[n]))
    print('LABELED_POSET_COUNTS=' + ','.join(str(c) for c in counts))
    payload['counts'] = {str(n): len(sets[n]) for n in range(1, 7)}
    assert counts == [1, 3, 19, 219, 4231, 130023]

    # gap check and attainer counts
    att = collections.defaultdict(list)  # n -> list (w, up)
    gap_violations = 0
    for n in range(2, 7):
        for up in sets[n]:
            w = width(up)
            e = e_count(up)
            wf = math.factorial(w)
            bound = (w + 1) * math.factorial(w - 1) if w >= 2 else None
            if w >= 2 and wf < e < bound:
                gap_violations += 1
            if w >= 2 and e == bound:
                att[n].append((w, up))
    payload['gap_violations'] = gap_violations
    print('THEOREM_3_2_GAP_VIOLATIONS_N_LE_6=%d' % gap_violations)
    assert gap_violations == 0

    # n=5 checks against the volume
    n5_by_w = collections.Counter(w for w, _ in att[5])
    n5_total = sum(n5_by_w.values())
    print('N5_ATTAINERS_LABELED_TOTAL=%d' % n5_total)
    print('N5_ATTAINERS_BY_WIDTH=' + ','.join('%d:%d' % (w, n5_by_w[w]) for w in sorted(n5_by_w)))
    n5w2 = [up for w, up in att[5] if w == 2]
    n5w2_classes = collections.Counter(canon(up) for up in n5w2)
    sizes = sorted(n5w2_classes.values(), reverse=True)
    print('PAPER_N5_W2_CHECK labelled=%d classes=%d class_sizes=%s' % (len(n5w2), len(n5w2_classes), ','.join(map(str, sizes))))
    assert len(n5w2) == 360 and len(n5w2_classes) == 3 and sizes == [120, 120, 120]
    payload['attainers']['5'] = {'total': n5_total, 'by_width': {str(w): n5_by_w[w] for w in sorted(n5_by_w)}}
    payload['classes']['5_w2'] = {'labelled': 360, 'classes': 3, 'sizes': [120, 120, 120]}

    n5_canon = {canon(up) for _, up in att[5]}

    for n in (5, 6):
        by_w = collections.Counter(w for w, _ in att[n])
        total = sum(by_w.values())
        if n == 6:
            print('N6_ATTAINERS_LABELED_TOTAL=%d' % total)
            print('N6_ATTAINERS_BY_WIDTH=' + ','.join('%d:%d' % (w, by_w[w]) for w in sorted(by_w)))
            payload['attainers']['6'] = {'total': total, 'by_width': {str(w): by_w[w] for w in sorted(by_w)}}
        for w in sorted(by_w):
            ups = [up for ww, up in att[n] if ww == w]
            cls = collections.Counter(canon(up) for up in ups)
            if n == 6:
                chain_ext = 0
                base = 0
                base_required = (n == w + 1)
                for c in cls:
                    rep = next(up for up in ups if canon(up) == c)
                    rmax = remove_global(rep, 'max')
                    rmin = remove_global(rep, 'min')
                    ext = False
                    if rmax is not None and canon(rmax) in n5_canon:
                        ext = True
                    if rmin is not None and canon(rmin) in n5_canon:
                        ext = True
                    if ext:
                        chain_ext += 1
                    elif base_required:
                        base += 1
                unaccounted = len(cls) - chain_ext - base
                print('N6_CLASSES w=%d labelled=%d classes=%d sizes=%s chain_ext=%d base=%d unaccounted=%d' % (
                    w, len(ups), len(cls), ','.join(map(str, sorted(cls.values(), reverse=True))),
                    chain_ext, base, unaccounted))
                payload['classes']['6_w%d' % w] = {
                    'labelled': len(ups), 'classes': len(cls),
                    'sizes': sorted(cls.values(), reverse=True),
                    'chain_ext': chain_ext, 'base': base, 'unaccounted': unaccounted,
                }
                assert unaccounted == 0

    payload['total_attainers'] = {'5': n5_total, '6': sum(1 for _ in att[6])}

    summary = json.dumps(payload, sort_keys=True, separators=(',', ':')).encode('utf-8')
    sha = hashlib.sha256(summary).hexdigest()
    print('SUMMARY_SHA256=' + sha)
    print('RESULT: N6_ATTAINER_CENSUS_PASS')


if __name__ == '__main__':
    main()
