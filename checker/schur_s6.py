#!/usr/bin/env python3
"""B1' draft checker: 6-colouring of [1,N] with sum-free colour classes.

Pinned baseline: arXiv:2610.31362v1 gives a six-colour sum-free partition of [1,537]
(N=537); the first open target is N=538.

Witness JSON: {"n": 538, "colors": [[...], [...], [...], [...], [...], [...]]}
Exit 0 on PASS, 1 on FAIL. Stdlib only.
"""
import hashlib
import json
import sys

TARGET_N = 538
COLORS = 6


def canonical(n, colors):
    return json.dumps({"n": n, "colors": [sorted(c) for c in colors]}, separators=(",", ":")).encode("utf-8")


def schur_check(n, colors, target_n=TARGET_N, color_count=COLORS):
    if not isinstance(n, int) or n < target_n:
        return False, "n %r < target %d" % (n, target_n)
    if not isinstance(colors, list) or len(colors) != color_count:
        return False, "expected %d color classes" % color_count
    seen = set()
    sets = []
    for c in colors:
        if not isinstance(c, list):
            return False, "color class is not a list"
        s = set()
        for x in c:
            if not isinstance(x, int) or x < 1 or x > n:
                return False, "element outside [1,n]"
            if x in seen or x in s:
                return False, "duplicate element"
            s.add(x)
            seen.add(x)
        sets.append(s)
    if len(seen) != n:
        return False, "classes do not cover [1,%d]" % n
    for s in sets:
        vals = sorted(s)
        for i, x in enumerate(vals):
            for y in vals[i:]:
                z = x + y
                if z > n:
                    break
                if z in s:
                    return False, "sum-free violation: %d + %d = %d" % (x, y, z)
    return True, "ok"


def main(argv):
    if "--selftest" in argv:
        ok, why = schur_check(4, [[1, 4], [2, 3], [], [], [], []], target_n=4)
        bad, _ = schur_check(5, [[1, 4], [2, 3, 5], [], [], [], []], target_n=4)
        if not ok or bad:
            print("SCHUR_S6_SELFTEST_FAIL", why)
            return 1
        print("SCHUR_S6_SELFTEST_PASS")
        return 0
    if len(argv) != 2:
        print("usage: python checker/schur_s6.py <witness.json> | --selftest")
        return 2
    try:
        d = json.load(open(argv[1], encoding="utf-8"))
    except Exception as e:
        print("SCHUR_S6_FAIL reason=unreadable_witness:%s" % e)
        return 1
    ok, why = schur_check(d.get("n") if isinstance(d, dict) else None,
                           d.get("colors") if isinstance(d, dict) else None)
    if not ok:
        print("SCHUR_S6_FAIL reason=%s" % why.replace(" ", "_"))
        return 1
    n = d["n"]
    sha = hashlib.sha256(canonical(n, d["colors"])).hexdigest()
    print("SCHUR_S6_PASS n=%d colors=%d target=%d sha256=%s" % (n, COLORS, TARGET_N, sha))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))