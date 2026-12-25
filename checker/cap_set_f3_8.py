#!/usr/bin/env python3
"""A1' checker: cap set in F_3^8 of size >= 513.

Witness JSON: {"points": [[0..2] * 8, ...]}
Exit 0 on PASS, 1 on FAIL. Stdlib only.

Modes:
  <witness.json>  verify a submitted cap witness (target 513)
  --calibrate     run the graded small-case ladder; with no witness it prints
                  status=NO-WITNESS, never CAP_SET_F3_8_PASS
  --selftest      legacy 4-point smoke test
"""
import hashlib
import json
import sys

DIM = 8
TARGET = 513

# Small caps embedded into F_3^8 by zero padding (the last DIM-d coordinates are 0).
SMALL_4 = [[0, 0, 0, 0, 0, 0, 0, 0], [0, 1, 0, 0, 0, 0, 0, 0],
           [1, 0, 0, 0, 0, 0, 0, 0], [1, 1, 0, 0, 0, 0, 0, 0]]
SMALL_9 = [[0, 0, 0, 0, 0, 0, 0, 0], [0, 0, 1, 0, 0, 0, 0, 0],
           [0, 1, 0, 0, 0, 0, 0, 0], [0, 1, 1, 0, 0, 0, 0, 0],
           [1, 0, 0, 0, 0, 0, 0, 0], [1, 0, 1, 0, 0, 0, 0, 0],
           [1, 1, 2, 0, 0, 0, 0, 0], [1, 2, 2, 0, 0, 0, 0, 0],
           [2, 1, 2, 0, 0, 0, 0, 0]]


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


def calibrate():
    """Graded ladder: 4-cap, 9-cap, a line violation, and a short-of-target gate."""
    checks = 0
    ok, why = cap_check(SMALL_4, dim=DIM, target=4)
    checks += 1
    if not ok:
        return False, "small_4: " + why, checks
    ok, why = cap_check(SMALL_9, dim=DIM, target=9)
    checks += 1
    if not ok:
        return False, "small_9: " + why, checks
    # (0,0,2) closes the line (0,0,0)+(0,0,1)+(0,0,2)=0; must be rejected.
    ok, why = cap_check(SMALL_9 + [[0, 0, 2, 0, 0, 0, 0, 0]], dim=DIM, target=10)
    checks += 1
    if ok:
        return False, "negative_line_case was accepted", checks
    # The 9-cap is valid as a cap but must fail against target 10.
    ok, why = cap_check(SMALL_9, dim=DIM, target=10)
    checks += 1
    if ok:
        return False, "short_target_case was accepted", checks
    return True, "ok", checks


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
    if "--calibrate" in argv:
        ok, why, checks = calibrate()
        if not ok:
            print("CAP_SET_F3_8_CALIBRATION_FAIL reason=%s" % why.replace(" ", "_"))
            return 1
        print("CAP_SET_F3_8_CALIBRATION_PASS checks=%d target=%d status=NO-WITNESS" % (checks, TARGET))
        return 0
    if len(argv) != 2:
        print("usage: python checker/cap_set_f3_8.py <witness.json> | --calibrate | --selftest")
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
