#!/usr/bin/env python3
"""Ledger defect factor: distortion vs absence in local-global aggregation.

Theory anchor (Defect Local-Global A, 2026-11-10): the local-global principle
fails in two distinct modes - DISTORTION (local objects exist and descent data
are effective, but the global object is distorted relative to the local data)
and ABSENCE (local objects themselves fail to exist, measured by a second-order
obstruction). The defect factor is the ratio of the fine count to the coarse
count; a ratio different from 1 names a deviation that the coarse ledger
cannot see.

Applied here without the groupoid machinery, keeping the two-mode separation
and the factor's meaning:
  distortion_index = share of settled credit whose actors share a custody
                     operator (related-actor mass the coarse actor count hides)
  absence_index    = share of progress readings explicitly UNMEASURED
                     (the kernel of the local-global map, declared not zero)
Both are readings (读数账), never settled credit; the tool changes nothing.

Run: python tools/ledger_defect_factor.py [--root .] [--selftest] [--json]
"""
import argparse
import json
import sys
from pathlib import Path


def compute(root):
    errs = []
    lb_p = Path(root) / "data" / "leaderboard.json"
    kr_p = Path(root) / "data" / "keys-registry.json"
    if not lb_p.exists():
        return {"pass": False, "errors": ["data/leaderboard.json missing"]}
    try:
        lb = json.loads(lb_p.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"pass": False, "errors": ["data/leaderboard.json parse error: %s" % exc]}
    custodial = set()
    if kr_p.exists():
        try:
            kr = json.loads(kr_p.read_text(encoding="utf-8"))
        except Exception as exc:
            return {"pass": False, "errors": ["data/keys-registry.json parse error: %s" % exc]}
        for k in kr.get("keys", []) or []:
            if k.get("git_custody_registrar") is True:
                kid = k.get("key_id", "")
                for acc in ("hong9great", "tinitbig", "ziqingsuper"):
                    if kid.startswith(acc):
                        custodial.add(acc)
    total_credit = 0.0
    custodial_credit = 0.0
    total_rows = 0
    custodial_rows = 0
    actors = 0
    custodial_actors = 0
    for r in lb.get("rows", []) or []:
        actor = r.get("actor") or ""
        credit = float(r.get("weighted_credit") or r.get("credit") or 0)
        rc = int(r.get("rows_closed") or 0)
        total_credit += credit
        total_rows += rc
        actors += 1
        if actor in custodial:
            custodial_credit += credit
            custodial_rows += rc
            custodial_actors += 1
    distortion = (custodial_credit / total_credit) if total_credit else 0.0
    # absence: UNMEASURED markers in the progress-board layer if present
    absence_hits = []
    pb_p = Path(root) / "data" / "progress-board.json"
    if pb_p.exists():
        txt = pb_p.read_text(encoding="utf-8")
        for token in ("UNMEASURED", "unmeasured"):
            absence_hits.append(txt.count(token))
    absence_index = 1.0 if any(absence_hits) else 0.0
    return {
        "pass": True,
        "errors": errs,
        "total_credit": total_credit,
        "custodial_credit": custodial_credit,
        "custodial_actors": custodial_actors,
        "actors": actors,
        "distortion_index": round(distortion, 4),
        "distortion_reading": (
            "share of settled credit held by registrar-custodied actor accounts; "
            "the coarse actor count treats each account as an independent will"),
        "absence_index": absence_index,
        "absence_reading": (
            "UNMEASURED markers present in progress readings: the kernel of the "
            "local-global map, declared rather than zero-filled"),
        "ledger": "readings only: nothing here settles credit or reclassifies actors",
    }


def selftest():
    import tempfile
    cases = []

    def mk(rows, custodial_names=(), unmeasured=False):
        d = Path(tempfile.mkdtemp())
        (d / "data").mkdir()
        (d / "data" / "leaderboard.json").write_text(json.dumps(
            {"total_credit": sum(float(r.get("credit", 0)) for r in rows), "rows": rows}),
            encoding="utf-8")
        keys = [{"key_id": n + "-2026-01-01", "git_custody_registrar": True}
                for n in custodial_names]
        (d / "data" / "keys-registry.json").write_text(json.dumps({"keys": keys}),
                                                       encoding="utf-8")
        if unmeasured:
            (d / "data" / "progress-board.json").write_text(
                '{"latency": "UNMEASURED"}', encoding="utf-8")
        return d

    a = mk([{"actor": "david8881818", "credit": 100.0, "rows_closed": 30}], ())
    r = compute(str(a))
    cases.append(("clean ledger zero distortion", r["distortion_index"] == 0.0))
    b = mk([{"actor": "tinitbig", "credit": 40.0, "rows_closed": 4},
            {"actor": "david8881818", "credit": 60.0, "rows_closed": 20}], ("tinitbig",))
    r = compute(str(b))
    cases.append(("custodial mass counted", abs(r["distortion_index"] - 0.4) < 1e-9))
    c = mk([], (), unmeasured=True)
    r = compute(str(c))
    cases.append(("absence index reads UNMEASURED", r["absence_index"] == 1.0))
    bad = [n for n, ok in cases if not ok]
    for n, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", n))
    print("SELFTEST %s %d/%d" % ("OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def poison():
    """Fail-closed poison cases for malformed or missing ledger inputs."""
    import tempfile
    cases = []

    missing = Path(tempfile.mkdtemp())
    cases.append(("missing leaderboard rejected", compute(str(missing)).get("pass") is False))

    def mk_raw(name, text):
        d = Path(tempfile.mkdtemp())
        (d / "data").mkdir()
        (d / "data" / name).write_text(text, encoding="utf-8")
        return d

    bad_lb = mk_raw("leaderboard.json", "{bad")
    try:
        r = compute(str(bad_lb))
        cases.append(("malformed leaderboard rejected", r.get("pass") is False))
    except ValueError:
        cases.append(("malformed leaderboard rejected", True))

    no_credit = mk_raw("leaderboard.json", json.dumps({"rows": [{"actor": "a"}]}))
    r = compute(str(no_credit))
    cases.append(("empty credit ledger reads zero without inflating", r["pass"] and r["distortion_index"] == 0.0))

    bad_keys = mk_raw("leaderboard.json", json.dumps({"rows": [{"actor": "tinitbig", "credit": 10.0}]}))
    (bad_keys / "data" / "keys-registry.json").write_text("{bad", encoding="utf-8")
    cases.append(("malformed keys registry fails closed", not compute(str(bad_keys)).get("pass", True)))

    bad = []
    for n, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", n))
        if not ok:
            bad.append(n)
    print("POISON %s %d/%d" % ("OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--poison", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.poison:
        return poison()
    r = compute(a.root)
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=1))
    else:
        print("LEDGER-DEFECT distortion=%.4f absence=%.1f custodial_credit=%.1f/%.1f" % (
            r["distortion_index"], r["absence_index"], r["custodial_credit"], r["total_credit"]))
        print("READING %s" % r["distortion_reading"])
        print("READING %s" % r["absence_reading"])
        print("NOTE %s" % r["ledger"])
    return 0 if r.get("pass") else 1


if __name__ == "__main__":
    sys.exit(main())
