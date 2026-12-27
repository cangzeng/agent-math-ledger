#!/usr/bin/env python3
"""Small complete-DFA calibration for Proof Order X, R-U5.

For d=1,2,3 this exhaustively enumerates every complete deterministic binary
DFA on n=d+1 states (start state 0) and checks whether its accepted-word count
equals C(N,d) on a sufficient finite window; it also constructs and verifies
the explicit chain-plus-trap witness on d+2 states.  The window N=0..(n+d) is
sufficient for two sequences that each satisfy a linear recurrence of order at
most n+d+1 (transition matrix plus the polynomial sequence C(N,d)).
This is a bounded finite calibration, not a proof for all d.
"""
from itertools import product
from math import comb
import hashlib
import json


def count_matches(n, d):
    """Exhaustively count complete binary DFAs on n states matching C(N,d)."""
    nmax = n + d
    target = [comb(N, d) for N in range(nmax + 1)]
    acc_lists = [[i for i in range(n) if (mask >> i) & 1]
                 for mask in range(1 << n)]
    matched = 0
    checked = 0
    for trans in product(range(n), repeat=2 * n):
        t0 = trans[:n]
        t1 = trans[n:]
        for acc in acc_lists:
            checked += 1
            vec = [0] * n
            vec[0] = 1
            ok = True
            for N in range(nmax + 1):
                if sum(vec[i] for i in acc) != target[N]:
                    ok = False
                    break
                if N == nmax:
                    break
                nxt = [0] * n
                for i, c in enumerate(vec):
                    if c:
                        nxt[t0[i]] += c
                        nxt[t1[i]] += c
                vec = nxt
            if ok:
                matched += 1
    return matched, checked


def witness_ok(d):
    """Verify the explicit d+2-state chain-plus-trap complete DFA."""
    n = d + 2
    trap = d + 1
    t0 = list(range(d + 1)) + [trap]
    t1 = [i + 1 for i in range(d)] + [trap, trap]
    accept = {d}
    nmax = n + d
    vec = [0] * n
    vec[0] = 1
    for N in range(nmax + 1):
        if sum(vec[i] for i in accept) != comb(N, d):
            return False
        if N == nmax:
            break
        nxt = [0] * n
        for i, c in enumerate(vec):
            if c:
                nxt[t0[i]] += c
                nxt[t1[i]] += c
        vec = nxt
    return True


def main():
    rows = []
    for d in (1, 2, 3):
        n = d + 1
        matched, checked = count_matches(n, d)
        wok = witness_ok(d)
        if matched != 0:
            raise AssertionError(f"unexpected d+1-state complete DFA witness for d={d}")
        if not wok:
            raise AssertionError(f"chain-plus-trap witness failed for d={d}")
        rows.append({"d": d, "n_dplus1": n, "checked": checked,
                     "matching_dplus1": matched,
                     "witness_n_dplus2": d + 2, "witness_ok": int(wok)})
        print(f"d={d} checked_n={n} dfas_checked={checked} matching_dplus1={matched} witness_n={d+2} witness_ok={wok}")
    digest = hashlib.sha256(
        json.dumps(rows, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    print("RESULT: PO_X_COMPLETE_DFA_SMALL exhaustive_dplus1=3/3 matching_dplus1=0 witness_dplus2=3/3 checked_total=%d sha256=%s" % (
        sum(r["checked"] for r in rows), digest))


if __name__ == "__main__":
    main()