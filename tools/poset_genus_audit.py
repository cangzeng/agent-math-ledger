#!/usr/bin/env python3
"""Finite-poset genus audit (GB-L transfer).

For a finite poset P on n elements this tool computes:

  * closure of the strict order relation;
  * width w(P) by Dilworth's theorem (bipartite maximum matching);
  * number e(P) of linear extensions by subset DP (exact for n <= 18);
  * F2-rank r(P) of the strict order matrix Z_P (entry 1 iff x < y);
  * d(P) = n - r(P), delta(P) = d(P) - w(P);
  * the lower bound 2^delta(P) * w(P)! and its quotient e(P)/(2^delta w!);
  * the subextremal equality  e(P) = (w+1)(w-1)!;
  * exact structural-family checks (generalized crown P_{m,r}, antichain
    ordinal sums, rank-one family) and the three withdrawal counterexamples.

The general conjecture e(P) >= 2^delta(P) w(P)! is verified here only on the
finite objects fed to the tool and on the small full enumeration (n <= 4 in
the selftest; optional --enumerate-posets N for N <= 5).  It is not a proof
of the conjecture.

Schema: aml-poset-genus/v1

  {
    "schema": "aml-poset-genus/v1",
    "name": "optional-name",
    "elements": ["a", "b", "c"],
    "less": [["a", "b"], ["b", "c"]]
  }

Run:
  python tools/poset_genus_audit.py --input poset.json --json
  python tools/poset_genus_audit.py --selftest
  python tools/poset_genus_audit.py --poison
  python tools/poset_genus_audit.py --enumerate-posets 4
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import sys
from pathlib import Path

SCHEMA = "aml-poset-genus/v1"
REPORT_SCHEMA = "aml-poset-genus-audit/v1"
MAX_N = 18


class PosetError(ValueError):
    """Malformed poset input (fail closed)."""


def _nonempty_str(value, where):
    if not isinstance(value, str) or not value.strip():
        raise PosetError("%s must be a non-empty string" % where)
    return value.strip()


def _parse_elements_less(elements, less):
    if not isinstance(elements, list) or not elements:
        raise PosetError("elements must be a non-empty list")
    clean = []
    index = {}
    for i, e in enumerate(elements):
        s = _nonempty_str(e, "elements[%d]" % i)
        if s in index:
            raise PosetError("duplicate element: %s" % s)
        index[s] = len(clean)
        clean.append(s)
    n = len(clean)
    if n > MAX_N:
        raise PosetError("at most %d elements supported for exact linear-extension counting" % MAX_N)
    if not isinstance(less, list):
        raise PosetError("less must be a list")
    rel = [0] * n
    input_edges = 0
    for i, pair in enumerate(less):
        if not isinstance(pair, list) or len(pair) != 2:
            raise PosetError("less[%d] must be [u, v]" % i)
        u = _nonempty_str(pair[0], "less[%d][0]" % i)
        v = _nonempty_str(pair[1], "less[%d][1]" % i)
        if u not in index or v not in index:
            raise PosetError("less[%d] refers to unknown element" % i)
        iu, iv = index[u], index[v]
        if iu == iv:
            raise PosetError("self relation at less[%d]: %s < %s" % (i, u, v))
        input_edges += 1
        rel[iu] |= (1 << iv)
    # transitive closure over bitsets
    for k in range(n):
        bit = 1 << k
        rk = rel[k]
        for i in range(n):
            if rel[i] & bit:
                rel[i] |= rk
    for i in range(n):
        if rel[i] & (1 << i):
            raise PosetError("relation contains a directed cycle")
    return clean, index, rel, input_edges


def width_dilworth(n, rel):
    """Maximum matching in bipartite graph x_L -> y_R iff x < y."""
    match_r = [-1] * n

    def aug(u, seen):
        for v in range(n):
            if (rel[u] >> v) & 1 and not seen[v]:
                seen[v] = True
                if match_r[v] == -1 or aug(match_r[v], seen):
                    match_r[v] = u
                    return True
        return False

    matching = 0
    for u in range(n):
        seen = [False] * n
        if aug(u, seen):
            matching += 1
    return n - matching


def linear_extensions(n, rel):
    pred = [0] * n
    for i in range(n):
        bits = rel[i]
        for j in range(n):
            if (bits >> j) & 1:
                pred[j] |= (1 << i)
    size = 1 << n
    dp = [0] * size
    dp[0] = 1
    full = size - 1
    for mask in range(size):
        val = dp[mask]
        if val == 0:
            continue
        remaining = full ^ mask
        bits = remaining
        while bits:
            lsb = bits & -bits
            j = lsb.bit_length() - 1
            bits ^= lsb
            if pred[j] & ~mask == 0:
                dp[mask | lsb] += val
    return dp[full]


def rank_f2(n, rel):
    rows = list(rel)
    rank = 0
    for col in range(n):
        bit = 1 << col
        pivot = None
        for r in range(rank, n):
            if rows[r] & bit:
                pivot = r
                break
        if pivot is None:
            continue
        rows[rank], rows[pivot] = rows[pivot], rows[rank]
        prow = rows[rank]
        for r in range(rank + 1, n):
            if rows[r] & bit:
                rows[r] ^= prow
        rank += 1
    return rank


def _rhs_fraction(delta, w):
    if delta >= 0:
        return math.factorial(w) * (1 << delta), 1
    return math.factorial(w), 2 ** (-delta)


def audit_poset(elements, less, name=""):
    clean, index, rel, input_edges = _parse_elements_less(elements, less)
    n = len(clean)
    w = width_dilworth(n, rel)
    e = linear_extensions(n, rel)
    r = rank_f2(n, rel)
    d = n - r
    delta = d - w
    num, den = _rhs_fraction(delta, w)
    # rhs = num/den; compare e with rhs using integer cross multiplication
    lhs_cmp = e * den
    rhs_cmp = num
    inequality_holds = lhs_cmp >= rhs_cmp
    equality = lhs_cmp == rhs_cmp
    rhs_value = num // den if num % den == 0 else None
    subextremal_rhs = (w + 1) * math.factorial(w - 1) if w >= 1 else None
    # number of nonzero strict-order entries (closure)
    closure_pairs = sum(bin(x).count("1") for x in rel)
    return {
        "name": name,
        "n": n,
        "input_relation_count": input_edges,
        "closure_relation_count": closure_pairs,
        "width": w,
        "linear_extensions": e,
        "rank_f2": r,
        "d": d,
        "delta": delta,
        "rhs_fraction": "%d/%d" % (num, den) if den != 1 else str(num),
        "rhs": rhs_value,
        "quotient": {
            "exact_over_rhs": "%d/%d" % (lhs_cmp, rhs_cmp),
            "float_over_rhs": float(lhs_cmp / rhs_cmp),
        },
        "inequality_holds": inequality_holds,
        "equality": equality,
        "subextremal_rhs": subextremal_rhs,
        "subextremal_equality": (e == subextremal_rhs) if subextremal_rhs is not None else False,
        "labels": clean,
    }


def audit_document(doc):
    if not isinstance(doc, dict):
        raise PosetError("document must be an object")
    if doc.get("schema") != SCHEMA:
        raise PosetError("schema must be %s" % SCHEMA)
    if set(doc) - {"schema", "name", "elements", "less"}:
        raise PosetError("unknown keys: %s" % sorted(set(doc) - {"schema", "name", "elements", "less"}))
    name = doc.get("name", "")
    if not isinstance(name, str):
        raise PosetError("name must be a string")
    if "elements" not in doc or "less" not in doc:
        raise PosetError("elements and less are required")
    report = audit_poset(doc["elements"], doc["less"], name)
    report["schema"] = REPORT_SCHEMA
    return report


# ---------- structural families and finite construction ----------

def ordinal_sum_poset(blocks):
    """Poset A_{b1} (+) ... (+) A_{bk}; blocks are positive block sizes."""
    if not isinstance(blocks, list) or not blocks:
        raise PosetError("blocks must be a non-empty list")
    elements = []
    block_members = []
    for bi, b in enumerate(blocks):
        if isinstance(b, bool) or not isinstance(b, int) or b < 1:
            raise PosetError("block sizes must be positive integers")
        members = ["b%d_%d" % (bi, j) for j in range(b)]
        elements.extend(members)
        block_members.append(members)
    less = []
    for i in range(len(block_members)):
        for j in range(i + 1, len(block_members)):
            for x in block_members[i]:
                for y in block_members[j]:
                    less.append([x, y])
    return elements, less


def crown_poset(m, r):
    if isinstance(m, bool) or isinstance(r, bool) or not isinstance(m, int) or not isinstance(r, int):
        raise PosetError("crown parameters must be integers")
    if m < 1 or r < 0 or r > m:
        raise PosetError("crown requires m >= 1 and 0 <= r <= m")
    elements = ["u%d" % i for i in range(m)] + ["v%d" % i for i in range(m)]
    less = []
    for i in range(m):
        for j in range(m):
            if not (i == j and i < r):
                less.append(["u%d" % i, "v%d" % j])
    return elements, less


def rank_one_poset(a, b, c):
    for x in (a, b, c):
        if isinstance(x, bool) or not isinstance(x, int) or x < 0:
            raise PosetError("rank-one parameters must be non-negative integers")
    if a < 1 or b < 1:
        raise PosetError("rank-one family requires a,b >= 1 for rank 1")
    elems1, less1 = ordinal_sum_poset([a, b])
    elements = list(elems1) + ["c%d" % i for i in range(c)]
    return elements, less1


def check_family_crown(m, r):
    elements, less = crown_poset(m, r)
    rep = audit_poset(elements, less, "crown_%d_%d" % (m, r))
    exp_e = (m * m + r) * (math.factorial(m - 1) ** 2)
    exp_w = m
    if r < m:
        exp_rank = r + 1
        exp_delta = m - r - 1
    else:
        exp_rank = m if m % 2 == 0 else m - 1
        exp_delta = 0 if m % 2 == 0 else 1
    ok = (
        rep["linear_extensions"] == exp_e and
        rep["width"] == exp_w and
        rep["rank_f2"] == exp_rank and
        rep["delta"] == exp_delta and
        rep["inequality_holds"]
    )
    # strict except at (2,0), where equality holds
    expected_equality = (m == 2 and r == 0)
    ok = ok and (rep["equality"] == expected_equality)
    return rep, ok


def check_family_ordinal_sum(blocks):
    elements, less = ordinal_sum_poset(blocks)
    rep = audit_poset(elements, less, "ordinal_sum_" + "_".join(str(b) for b in blocks))
    M = max(blocks)
    k = len(blocks)
    n = sum(blocks)
    exp_e = 1
    for b in blocks:
        exp_e *= math.factorial(b)
    exp_r = k - 1
    exp_d = n - k + 1
    exp_delta = exp_d - M
    # equality iff there is a maximum block f with all other blocks <= 2
    eq = False
    for i, b in enumerate(blocks):
        if b == M and all(blocks[j] <= 2 for j in range(k) if j != i):
            eq = True
            break
    ok = (
        rep["linear_extensions"] == exp_e and
        rep["width"] == M and
        rep["rank_f2"] == exp_r and
        rep["d"] == exp_d and
        rep["delta"] == exp_delta and
        rep["inequality_holds"] and
        rep["equality"] == eq
    )
    return rep, ok


def check_family_rank_one(a, b, c):
    elements, less = rank_one_poset(a, b, c)
    rep = audit_poset(elements, less, "rank_one_%d_%d_%d" % (a, b, c))
    n = a + b + c
    exp_e = math.factorial(n) * math.factorial(a) * math.factorial(b) // math.factorial(a + b)
    exp_w = max(a, b) + c
    exp_r = 1
    exp_d = n - 1
    exp_delta = exp_d - exp_w
    exp_eq = (c == 0 and min(a, b) <= 2)
    ok = (
        rep["linear_extensions"] == exp_e and
        rep["width"] == exp_w and
        rep["rank_f2"] == exp_r and
        rep["d"] == exp_d and
        rep["delta"] == exp_delta and
        rep["inequality_holds"] and
        rep["equality"] == exp_eq
    )
    return rep, ok


def check_counterexamples():
    # (a) A5 (+) A5 (+) A5
    e_a, l_a = ordinal_sum_poset([5, 5, 5])
    ra = audit_poset(e_a, l_a, "A5_sum_A5_sum_A5")
    a_ok = (ra["n"] == 15 and ra["width"] == 5 and ra["rank_f2"] == 2 and
            ra["d"] == 13 and ra["delta"] == 8 and
            ra["delta"] > 15 // 2 - 1 and ra["inequality_holds"])
    # (b) A2 (+) A2 (+) A2
    e_b, l_b = ordinal_sum_poset([2, 2, 2])
    rb = audit_poset(e_b, l_b, "A2_sum_A2_sum_A2")
    b_ok = (rb["n"] == 6 and rb["width"] == 2 and rb["rank_f2"] == 2 and
            rb["d"] == 4 and rb["delta"] == 2 and rb["delta"] > 1 and
            rb["inequality_holds"])
    # (c) add isolated point to A2 (+) A2
    before_elems = ["p0", "p1", "q0", "q1"]
    before_less = [["p0", "q0"], ["p0", "q1"], ["p1", "q0"], ["p1", "q1"]]
    r_before = audit_poset(before_elems, before_less, "A2_sum_A2")
    r_after = audit_poset(before_elems + ["z"], before_less, "A2_sum_A2_plus_isolated")
    c_ok = (r_before["n"] == 4 and r_before["width"] == 2 and r_before["rank_f2"] == 1 and
            r_before["d"] == 3 and r_before["delta"] == 1 and r_before["linear_extensions"] == 4 and
            r_after["n"] == 5 and r_after["width"] == 3 and r_after["rank_f2"] == 1 and
            r_after["d"] == 4 and r_after["delta"] == 1 and
            r_after["linear_extensions"] == 20 and r_after["delta"] == r_before["delta"])
    return {
        "a_A5x3": ra, "a_ok": a_ok,
        "b_A2x3": rb, "b_ok": b_ok,
        "c_before": r_before, "c_after": r_after, "c_ok": c_ok,
    }


def _brute_width(n, rel):
    best = 0
    for mask in range(1 << n):
        elems = [i for i in range(n) if (mask >> i) & 1]
        if len(elems) <= best:
            continue
        antichain = True
        for i in range(len(elems)):
            for j in range(i + 1, len(elems)):
                u, v = elems[i], elems[j]
                if ((rel[u] >> v) & 1) or ((rel[v] >> u) & 1):
                    antichain = False
                    break
            if not antichain:
                break
        if antichain:
            best = len(elems)
    return best


def enumerate_posets(max_n):
    """Enumerate all labelled posets on n=1..max_n elements by pair states.

    For each unordered pair we choose absent, i<j, or j<i from a fixed label
    ordering, take the transitive closure, and keep the assignment iff it is
    already transitive and antisymmetric.  This counts all labelled posets on
    labels 0..n-1 exactly once per labelled order relation.
    """
    if isinstance(max_n, bool) or not isinstance(max_n, int) or max_n < 1 or max_n > 5:
        raise PosetError("enumerate-posets supports 1..5")
    total = 0
    all_hold = True
    per_n = {}
    for n in range(1, max_n + 1):
        pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]
        count = 0
        bad = 0
        for choices in itertools.product((0, 1, 2), repeat=len(pairs)):
            rel = [0] * n
            for (i, j), c in zip(pairs, choices):
                if c == 1:
                    rel[i] |= 1 << j
                elif c == 2:
                    rel[j] |= 1 << i
            original = list(rel)
            for k in range(n):
                bit = 1 << k
                rk = rel[k]
                for i in range(n):
                    if rel[i] & bit:
                        rel[i] |= rk
            if any(rel[i] & (1 << i) for i in range(n)):
                continue
            if rel != original:
                continue
            count += 1
            # audit directly from closure bitsets
            w = width_dilworth(n, rel)
            if n <= 4:
                wb = _brute_width(n, rel)
                if wb != w:
                    bad += 1
            e = linear_extensions(n, rel)
            r = rank_f2(n, rel)
            d = n - r
            delta = d - w
            num, den = _rhs_fraction(delta, w)
            if e * den < num:
                bad += 1
        per_n[str(n)] = {"count": count, "bad": bad}
        total += count
        all_hold = all_hold and bad == 0
    return {"max_n": max_n, "total_labeled_posets": total, "per_n": per_n, "all_hold": all_hold}


def run_selftest():
    cases = []

    def add(name, cond):
        cases.append((name, bool(cond)))

    # 1. basic examples
    r_chain = audit_poset(["a", "b", "c"], [["a", "b"], ["b", "c"]], "chain3")
    add("chain3: e=1,w=1,r=2,delta=0",
        r_chain["linear_extensions"] == 1 and r_chain["width"] == 1 and
        r_chain["rank_f2"] == 2 and r_chain["delta"] == 0 and
        r_chain["equality"])
    r_anti = audit_poset(["a", "b", "c", "d"], [], "antichain4")
    add("antichain4: e=24,w=4,r=0,delta=0",
        r_anti["linear_extensions"] == 24 and r_anti["width"] == 4 and
        r_anti["rank_f2"] == 0 and r_anti["delta"] == 0 and r_anti["equality"])
    # diamond B2: a < b,c < d ; e=2, width=2, rank?
    r_diamond = audit_poset(["a", "b", "c", "d"],
                            [["a", "b"], ["a", "c"], ["b", "d"], ["c", "d"]], "diamond")
    add("diamond: e=2,w=2,inequality holds",
        r_diamond["linear_extensions"] == 2 and r_diamond["width"] == 2 and
        r_diamond["inequality_holds"])
    add("transitive closure fills a<c from a<b and b<c",
        audit_poset(["a", "b", "c"], [["a", "b"], ["b", "c"]])["closure_relation_count"] == 3)

    # 2. generalized crown families
    crown_ok = True
    for m in range(2, 6):
        for r in range(0, m + 1):
            _, ok = check_family_crown(m, r)
            crown_ok = crown_ok and ok
    add("generalized crown closed forms m=2..5 all r", crown_ok)

    # 3. antichain ordinal sums
    ord_ok = True
    for blocks in ([4], [2, 2], [2, 2, 2], [5, 5, 5], [4, 2, 1], [4, 3], [3, 3], [1, 2, 4, 2]):
        _, ok = check_family_ordinal_sum(blocks)
        ord_ok = ord_ok and ok
    add("antichain ordinal-sum closed forms and equality criterion", ord_ok)

    # 4. rank-one family
    ro_ok = True
    for a, b, c in ((1, 1, 0), (2, 1, 0), (2, 2, 0), (3, 2, 0), (3, 2, 1), (1, 3, 2)):
        _, ok = check_family_rank_one(a, b, c)
        ro_ok = ro_ok and ok
    add("rank-one family closed forms and equality criterion", ro_ok)

    # 5. three withdrawal counterexamples
    ce = check_counterexamples()
    add("counterexample A5+A5+A5 delta=8 > floor(15/2)-1",
        ce["a_ok"] and ce["a_A5x3"]["delta"] == 8)
    add("counterexample A2+A2+A2 width 2 delta=2 > 1",
        ce["b_ok"] and ce["b_A2x3"]["delta"] == 2)
    add("isolated point leaves delta unchanged",
        ce["c_ok"] and ce["c_after"]["delta"] == 1)

    # 6. finite full enumeration n<=4
    enum = enumerate_posets(4)
    add("all 242 labelled posets on n=1..4 survive and width matches brute force",
        enum["total_labeled_posets"] == 242 and enum["all_hold"])
    add("per-n labelled counts n=1..4 are 1,3,19,219",
        [enum["per_n"][str(n)]["count"] for n in range(1, 5)] == [1, 3, 19, 219])

    bad = [n for n, ok in cases if not ok]
    for n, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", n))
    print("POSET_GENUS SELFTEST %s %d/%d" % (
        "OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def _expect_reject(name, fn, cases):
    try:
        fn()
    except PosetError:
        cases.append((name, True))
        return
    cases.append((name, False))


def run_poison():
    cases = []
    base = {"schema": SCHEMA, "elements": ["a", "b"], "less": [["a", "b"]]}

    _expect_reject("wrong schema rejected",
                   lambda: audit_document({**base, "schema": "x"}), cases)
    _expect_reject("duplicate element rejected",
                   lambda: audit_document({**base, "elements": ["a", "a"]}), cases)
    _expect_reject("self relation rejected",
                   lambda: audit_document({**base, "less": [["a", "a"]]}), cases)
    _expect_reject("unknown endpoint rejected",
                   lambda: audit_document({**base, "less": [["a", "z"]]}), cases)
    _expect_reject("2-cycle rejected",
                   lambda: audit_document({**base, "less": [["a", "b"], ["b", "a"]]}), cases)
    _expect_reject("3-cycle rejected",
                   lambda: audit_document({**base, "elements": ["a", "b", "c"],
                                           "less": [["a", "b"], ["b", "c"], ["c", "a"]]}), cases)
    _expect_reject("bad pair shape rejected",
                   lambda: audit_document({**base, "less": [["a"]]}), cases)
    _expect_reject("empty elements rejected",
                   lambda: audit_document({**base, "elements": [], "less": []}), cases)
    _expect_reject("too many elements rejected",
                   lambda: audit_document({**base, "elements": ["x%d" % i for i in range(19)], "less": []}), cases)
    _expect_reject("invalid crown parameters rejected",
                   lambda: crown_poset(2, 3), cases)
    _expect_reject("invalid rank-one parameters rejected",
                   lambda: rank_one_poset(0, 2, 0), cases)
    _expect_reject("enumeration above 5 rejected",
                   lambda: enumerate_posets(6), cases)

    # inequality detector works on an artificial failing pair
    num, den = _rhs_fraction(3, 2)
    cases.append(("rhs comparison detects below-bound case", 7 * den < num))

    bad = [n for n, ok in cases if not ok]
    for n, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", n))
    print("POSET_GENUS POISON %s %d/%d" % (
        "OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", help="path to aml-poset-genus/v1 JSON")
    ap.add_argument("--require-ok", action="store_true",
                    help="exit nonzero unless the audited inequality holds")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--poison", action="store_true")
    ap.add_argument("--enumerate-posets", type=int, help="enumerate all labelled posets up to N (1..5)")
    args = ap.parse_args(argv)
    rc = 0
    if args.selftest:
        rc = max(rc, run_selftest())
    if args.poison:
        rc = max(rc, run_poison())
    if args.enumerate_posets is not None:
        try:
            res = enumerate_posets(args.enumerate_posets)
        except PosetError as exc:
            print("POSET_GENUS ERROR: %s" % exc, file=sys.stderr)
            return 2
        print(json.dumps(res, ensure_ascii=False, indent=2, sort_keys=True))
        return 0 if res["all_hold"] else 1
    if args.input:
        try:
            doc = json.loads(Path(args.input).read_text(encoding="utf-8"))
            report = audit_document(doc)
        except (OSError, ValueError) as exc:
            print("POSET_GENUS ERROR: %s" % exc, file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
        else:
            print("POSET_GENUS %s n=%d w=%d e=%d rank=%d delta=%d holds=%s equal=%s" % (
                report["name"] or "-", report["n"], report["width"],
                report["linear_extensions"], report["rank_f2"], report["delta"],
                report["inequality_holds"], report["equality"]))
        if args.require_ok and not report["inequality_holds"]:
            print("POSET_GENUS REQUIRE_OK FAILED", file=sys.stderr)
            return 1
        return rc
    if not (args.selftest or args.poison):
        ap.error("provide --input, --enumerate-posets, or --selftest/--poison")
    return rc


if __name__ == "__main__":
    sys.exit(main())
