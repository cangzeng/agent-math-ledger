#!/usr/bin/env python3
"""A1' draft checker: cap set in F_3^8 of size >= 513.

Witness JSON: {"points": [[0..2] * 8, ...]}
Exit 0 on PASS, 1 on FAIL. Stdlib only.
"""
import hashlib
import json
import sys

DIM = 8
TARGET = 513


def canonical(points):
    return json.dumps(sorted(points), separators=(",", ":")).encode("utf-8")


def cap_check(points, dim=DIM, target=TARGET):
    if not isinstance(points, list) or not points:
        return False, "witness has no points"
    seen = set()
    for p in points:
        if not isinstance(p, list) or len(p) != dim:
            return False, "point dimension is not %d" % dim
        if any((not isinstance(c, int)) or c < 0 or c > 2 for c in p):
            return False, "coordinate outside {0,1,2}"
        t = tuple(p)
        if t in seen:
            return False, "duplicate point"
        seen.add(t)
    if len(seen) < target:
        return False, "size %d < target %d" % (len(seen), target)
    for x in seen:
        for y in seen:
            if x == y:
                continue
            z = tuple((-(x[i] + y[i])) % 3 for i in range(dim))
            if z != x and z != y and z in seen:
                return False, "three-term line detected"
    return True, "ok"


def main(argv):
    if "--selftest" in argv:
        small = [[0, 0] + [0] * 6, [1, 0] + [0] * 6, [0, 1] + [0] * 6, [1, 1] + [0] * 6]
        ok, why = cap_check(small, dim=8, target=4)
        bad, _ = cap_check(small + [[2, 2] + [0] * 6], dim=8, target=4)
        if not ok or bad:
            print("CAP_SET_F3_8_SELFTEST_FAIL", why)
            return 1
        print("CAP_SET_F3_8_SELFTEST_PASS")
        return 0
    if len(argv) != 2:
        print("usage: python checker/cap_set_f3_8.py <witness.json> | --selftest")
        return 2
    try:
        d = json.load(open(argv[1], encoding="utf-8"))
    except Exception as e:
        print("CAP_SET_F3_8_FAIL reason=unreadable_witness:%s" % e)
        return 1
    points = d.get("points") if isinstance(d, dict) else None
    ok, why = cap_check(points)
    if not ok:
        print("CAP_SET_F3_8_FAIL reason=%s" % why.replace(" ", "_"))
        return 1
    sha = hashlib.sha256(canonical(points)).hexdigest()
    print("CAP_SET_F3_8_PASS size=%d target=%d sha256=%s" % (len(points), TARGET, sha))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))