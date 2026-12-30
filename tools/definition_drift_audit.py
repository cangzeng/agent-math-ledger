#!/usr/bin/env python3
"""Definition drift audit: six-dimension pins for every named definition.

Theory anchor (Dynamic Curry-Howard R, 2026-10-29): one name with mutually
incompatible definitions across a series is a systematic risk; every variant
is fully characterized by its coordinates on six dimensions - scope domain,
loss law, complexity budget, value domain, closure class, edge-map type.
Drift between two objects sharing a name is then a *checkable* property:
same name, different coordinates -> alarm, with the differing dimensions
as the address.

Source of truth: data/definition-pins.json (aml-definition-pins/v1):
{"schema":..., "pins":[{"name","kind","coordinates":{"scope_domain","loss_law",
"complexity_budget","value_domain","closure_class","edge_map"},"ref"}]}
Two pins with the same (name, kind) must have identical coordinates.

Run: python tools/definition_drift_audit.py [--root .] [--selftest] [--json]
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

SCHEMA = "aml-definition-pins/v1"
DIMS = ("scope_domain", "loss_law", "complexity_budget",
        "value_domain", "closure_class", "edge_map")


def load_pins(root):
    p = Path(root) / "data" / "definition-pins.json"
    if not p.exists():
        return None, ["data/definition-pins.json missing: run with no pins is a FAIL (silence is not a pin)"]
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:
        return None, ["definition-pins.json parse error: %s" % e]
    if doc.get("schema") != SCHEMA:
        return None, ["schema must be %s" % SCHEMA]
    return doc, []


def audit(root):
    doc, errs = load_pins(root)
    if doc is None:
        return {"schema": SCHEMA, "pass": False, "errors": errs,
                "drift": [], "pins": 0}
    errs = []
    seen = {}
    drift = []
    pins = doc.get("pins") or []
    if not pins:
        errs.append("zero pins registered: every named definition must carry six-dim coordinates")
    for i, pin in enumerate(pins):
        name = pin.get("name")
        kind = pin.get("kind", "definition")
        coords = pin.get("coordinates") or {}
        kid = "%s/%s" % (kind, name)
        for d in DIMS:
            if d not in coords:
                errs.append("%s: missing coordinate %s" % (kid, d))
        key = (name, kind)
        if key in seen:
            other, oi = seen[key]
            diffs = [d for d in DIMS if other.get("coordinates", {}).get(d) != coords.get(d)]
            if diffs:
                drift.append({"name": name, "kind": kind,
                              "first_pin": oi, "second_pin": i,
                              "differing_dimensions": diffs})
        else:
            seen[key] = (pin, i)
    ok = not errs and not drift
    return {"schema": SCHEMA, "pass": ok, "errors": errs,
            "drift": drift, "pins": len(pins),
            "dimensions": list(DIMS)}


def selftest():
    import tempfile
    cases = []

    def mk(pins, schema=SCHEMA):
        d = Path(tempfile.mkdtemp())
        (d / "data").mkdir()
        doc = {"schema": schema, "pins": pins}
        (d / "data" / "definition-pins.json").write_text(json.dumps(doc), encoding="utf-8")
        return d

    good = mk([{"name": "canon-lf-v1", "kind": "canon",
                "coordinates": {d: "x" for d in DIMS}, "ref": "tools/canons/canon_lf_v1.py"}])
    r = audit(str(good))
    cases.append(("clean single pin passes", r["pass"] is True))
    two_same = mk([{"name": "w", "kind": "row-def",
                    "coordinates": {d: "a" for d in DIMS}},
                   {"name": "w", "kind": "row-def",
                    "coordinates": {d: "a" for d in DIMS}}])
    r = audit(str(two_same))
    cases.append(("identical twin pins pass", r["pass"] is True))
    two_diff = mk([{"name": "w", "kind": "row-def",
                    "coordinates": {**{d: "a" for d in DIMS}, "loss_law": "linear"}},
                   {"name": "w", "kind": "row-def",
                    "coordinates": {d: "a" for d in DIMS}}])
    r = audit(str(two_diff))
    cases.append(("dimension drift detected with address",
                  (not r["pass"]) and r["drift"] and r["drift"][0]["differing_dimensions"] == ["loss_law"]))
    missing = mk([{"name": "w", "kind": "row-def", "coordinates": {"scope_domain": "a"}}])
    r = audit(str(missing))
    cases.append(("missing dimensions refused", not r["pass"]))
    bad = mk([], schema="wrong/v0")
    r = audit(str(bad))
    cases.append(("schema enforced", not r["pass"]))
    bad = []
    for n, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", n))
        if not ok:
            bad.append(n)
    print("SELFTEST %s %d/%d" % ("OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def poison():
    """Fail-closed poison cases for malformed or empty pin data."""
    import tempfile
    cases = []

    def mk_raw(text):
        d = Path(tempfile.mkdtemp())
        (d / "data").mkdir()
        (d / "data" / "definition-pins.json").write_text(text, encoding="utf-8")
        return d

    missing = Path(tempfile.mkdtemp())
    cases.append(("missing pins file rejected", not audit(str(missing))["pass"]))
    r = audit(str(mk_raw(json.dumps({"schema": SCHEMA, "pins": []}))))
    cases.append(("zero pins rejected", not r["pass"]))
    r = audit(str(mk_raw("{bad")))
    cases.append(("malformed JSON rejected", not r["pass"]))
    r = audit(str(mk_raw(json.dumps({
        "schema": "wrong/v0",
        "pins": [{"name": "x", "coordinates": {d: "v" for d in DIMS}}],
    }))))
    cases.append(("wrong schema rejected", not r["pass"]))
    r = audit(str(mk_raw(json.dumps({
        "schema": SCHEMA,
        "pins": [{"name": "x", "coordinates": {"scope_domain": "v"}}],
    }))))
    cases.append(("missing coordinate rejected", not r["pass"]))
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
    r = audit(a.root)
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=1))
    else:
        print("DEFINITION-DRIFT %s pins=%d drift=%d" % (
            "PASS" if r["pass"] else "FAIL", r["pins"], len(r["drift"])))
        for e in r["errors"]:
            print("  ERR %s" % e)
        for d in r["drift"]:
            print("  DRIFT %s/%s dims=%s" % (d["kind"], d["name"], ",".join(d["differing_dimensions"])))
    return 0 if r["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
