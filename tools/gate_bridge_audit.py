#!/usr/bin/env python3
"""Gate bridge audit: which gate's failure disconnects the claim graph?

Theory anchor (Sheaf Constraint Networks L, 2026-10-24): for a constraint
network as a sheaf on a hypergraph skeleton, the multiplicity of the zero
Laplacian eigenvalue is a nondecreasing integer step function of failure
density, and bridge-edge failure jumps by the codimension. Operationally:
coverage does not erode continuously - it falls in discrete jumps at bridge
gates. The two failure models map to register practice: deletion (gate gone,
its covered claims revert) and stalk-preserving accounting (gate marked
failed, claims keep a flagged residual).

Model here (declared coverage, no guessing): data/gate-coverage.json
(aml-gate-coverage/v1) declares gates and the claim-classes they cover.
The audit computes, per single-gate failure: connected components of the
claim graph that lose ALL coverage -> islands; gates whose failure raises
the island count are bridges. This is a reading (读数账): it changes nothing.

Run: python tools/gate_bridge_audit.py [--root .] [--selftest] [--json]
"""
import argparse
import json
import sys
from pathlib import Path

SCHEMA = "aml-gate-coverage/v1"


def load(root):
    p = Path(root) / "data" / "gate-coverage.json"
    if not p.exists():
        return None, ["data/gate-coverage.json missing: coverage must be declared, not guessed"]
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:
        return None, ["gate-coverage.json parse error: %s" % e]
    if doc.get("schema") != SCHEMA:
        return None, ["schema must be %s" % SCHEMA]
    return doc, []


def audit(root):
    doc, errs = load(root)
    if doc is None:
        return {"schema": SCHEMA, "pass": False, "errors": errs,
                "claims_total": 0, "gates_total": 0, "bridges": []}
    errs = []
    claims = doc.get("claims") or {}
    gates = doc.get("gates") or {}
    if not claims or not gates:
        errs.append("empty claims or gates: declare both")
    # coverage: claim -> set of covering gates
    cover = {c: set() for c in claims}
    for g, gs in gates.items():
        for c in gs.get("covers") or []:
            if c not in cover:
                errs.append("gate %s covers unknown claim-class %s" % (g, c))
            else:
                cover[c].add(g)
    uncovered = [c for c, s in cover.items() if not s]
    if uncovered:
        errs.append("claim-classes with no covering gate: %s" % ", ".join(uncovered))
    # adjacency: gates sharing a claim-class
    adj = {g: set() for g in gates}
    for c, gs in cover.items():
        for a in gs:
            for b in gs:
                if a != b:
                    adj[a].add(b)
    # per single-gate failure: claim -> remaining cover; island = claim-class losing all cover
    bridges = []
    base_islands = len(uncovered)
    for g in gates:
        islands = base_islands
        for c, gs in cover.items():
            remaining = gs - {g}
            if not remaining:
                islands += 1
        if islands > base_islands:
            bridges.append({"gate": g, "islands_after_failure": islands,
                            "jump": islands - base_islands})
    bridges.sort(key=lambda b: -b["jump"])
    return {"schema": SCHEMA, "pass": not errs, "errors": errs,
            "claims_total": len(claims), "gates_total": len(gates),
            "base_uncovered": base_islands, "bridges": bridges,
            "reading": ("islands = claim-classes losing all coverage when the gate "
                        "fails; jump = codimension of the bridge (SCN-L step function)")}


def selftest():
    import tempfile
    cases = []

    def mk(claims, gates):
        d = Path(tempfile.mkdtemp())
        (d / "data").mkdir()
        (d / "data" / "gate-coverage.json").write_text(json.dumps(
            {"schema": SCHEMA, "claims": {c: {} for c in claims},
             "gates": gates}), encoding="utf-8")
        return d

    # diamond: A,B share claims so no single failure splits; C is a leaf bridge
    d = mk(["c1", "c2", "c3"],
           {"gA": {"covers": ["c1", "c2"]}, "gB": {"covers": ["c1", "c2"]},
            "gC": {"covers": ["c3"]}})
    r = audit(str(d))
    cases.append(("redundant pair not a bridge",
                  all(b["gate"] != "gA" and b["gate"] != "gB" for b in r["bridges"])))
    cases.append(("sole-cover gate is a bridge",
                  any(b["gate"] == "gC" and b["jump"] == 1 for b in r["bridges"])))
    # single point of failure shared by all
    d2 = mk(["c1", "c2"], {"gS": {"covers": ["c1", "c2"]}})
    r = audit(str(d2))
    cases.append(("shared sole gate jumps by both", any(
        b["gate"] == "gS" and b["jump"] == 2 for b in r["bridges"])))
    # uncovered claim refused
    d3 = mk(["c1", "cx"], {"gA": {"covers": ["c1"]}})
    r = audit(str(d3))
    cases.append(("uncovered claim-class refused", not r["pass"]))
    bad = [n for n, ok in cases if not ok]
    for n, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", n))
    print("SELFTEST %s %d/%d" % ("OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    r = audit(a.root)
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=1))
    else:
        print("GATE-BRIDGE %s claims=%d gates=%d bridges=%d base_uncovered=%d" % (
            "PASS" if r["pass"] else "FAIL", r["claims_total"], r["gates_total"],
            len(r["bridges"]), r.get("base_uncovered", 0)))
        for e in r["errors"]:
            print("  ERR %s" % e)
        for b in r["bridges"]:
            print("  BRIDGE %s jump=%d islands_after=%d" % (
                b["gate"], b["jump"], b["islands_after_failure"]))
        print("READING %s" % r["reading"])
    return 0 if r["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
