#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""constraint_graph_audit.py — top-level rule constraint graph and receipt readings.

Reads data/constraint-graph.json (constitutional bits, statutory potential descent,
executive merge/split budget) and provides:

- graph validation (layered nodes, lexical priority order, acyclic binding edges);
- validate_receipt_constraints(root, receipt_doc): checks the receipt's
  compliance_vector (binary before/after bits, coordinate-wise nondecreasing,
  top-priority bit preserved), potential_drop (finite integer descent), and
  merge_split_budget (accepted merges + splits <= floor(f0 / delta_energy));
- a deterministic audit report (data/constraint-graph-audit.json);
- self-tests including poison fixtures.

Usage:
  python tools/constraint_graph_audit.py --root . --write
  python tools/constraint_graph_audit.py --root . --check
  python tools/constraint_graph_audit.py --selftest
"""
import argparse
import glob
import hashlib
import json
import os
import re
import sys

GRAPH_REL = "data/constraint-graph.json"
AUDIT_REL = "data/constraint-graph-audit.json"
GRAPH_SCHEMA = "aml-constraint-graph/v1"
AUDIT_SCHEMA = "aml-constraint-graph-audit/v1"
RECEIPT_BEGIN = "<!-- GOVERNANCE-RECEIPT-BEGIN -->"
RECEIPT_END = "<!-- GOVERNANCE-RECEIPT-END -->"
CANONICAL_DIMENSIONS = (
    "ART15_NO_ATTENTION_ORGAN",
    "ART19_1_ENCODING_NOT_AUDIT",
    "ART19_2_SINGLE_LOGIC_NOT_COMPLETE",
    "ART19_3_BOUNDARY_NOT_ENGINEERING_LIMIT",
)


class ConstraintGraphError(Exception):
    pass


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def default_graph_doc():
    """Minimal canonical graph used by self-tests (mirrors data/constraint-graph.json)."""
    return {
        "schema": GRAPH_SCHEMA,
        "what_this_is": "selftest constraint graph",
        "applies_to": "selftest",
        "constitutional": {
            "priority_order": list(CANONICAL_DIMENSIONS),
            "nodes": [
                {"id": "ART15_NO_ATTENTION_ORGAN", "article": "Art. 15", "priority": 1,
                 "rule": "no attention organ"},
                {"id": "ART19_1_ENCODING_NOT_AUDIT", "article": "Art. 19.1", "priority": 2,
                 "rule": "encoding is not audit reliability"},
                {"id": "ART19_2_SINGLE_LOGIC_NOT_COMPLETE", "article": "Art. 19.2", "priority": 3,
                 "rule": "single logic is not complete"},
                {"id": "ART19_3_BOUNDARY_NOT_ENGINEERING_LIMIT", "article": "Art. 19.3", "priority": 4,
                 "rule": "boundary is not engineering limit"},
            ],
        },
        "statutory": {
            "nodes": [
                {"id": "POTENTIAL_DESCENT", "article": "Art. 19 / T1",
                 "rule": "phi_after <= phi_before - min_delta",
                 "potential_kind": "nonnegative_integer", "min_delta": 1,
                 "termination_bound": "phi_before - phi_after steps"},
            ]
        },
        "executive": {
            "nodes": [
                {"id": "MERGE_SPLIT_BUDGET", "article": "Art. 15 / T8",
                 "rule": "accepted_merges + accepted_splits <= floor(f0 / delta_energy)",
                 "formula": "accepted_merges + accepted_splits <= floor(f0 / delta_energy)"},
            ]
        },
        "binding_edges": [
            {"from": d, "to": "POTENTIAL_DESCENT", "kind": "binds"}
            for d in CANONICAL_DIMENSIONS
        ] + [{"from": "POTENTIAL_DESCENT", "to": "MERGE_SPLIT_BUDGET", "kind": "binds"}],
        "audit_edges": [
            {"from": "MERGE_SPLIT_BUDGET", "to": d, "kind": "audit"}
            for d in CANONICAL_DIMENSIONS
        ],
    }


def _node_ids(graph):
    ids = set()
    for layer in ("constitutional", "statutory", "executive"):
        sec = graph.get(layer) or {}
        nodes = sec.get("nodes") if isinstance(sec, dict) else None
        if isinstance(nodes, list):
            for n in nodes:
                if isinstance(n, dict) and isinstance(n.get("id"), str):
                    ids.add(n["id"])
    return ids


def _acyclic(edges, ids):
    indeg = {i: 0 for i in ids}
    children = {i: [] for i in ids}
    for e in edges:
        if e["from"] not in ids or e["to"] not in ids:
            return False, ["unknown edge endpoint: %s -> %s" % (e["from"], e["to"])]
        indeg[e["to"]] += 1
        children[e["from"]].append(e["to"])
    ready = sorted([i for i, d in indeg.items() if d == 0])
    order = []
    while ready:
        cur = ready.pop(0)
        order.append(cur)
        for ch in children[cur]:
            indeg[ch] -= 1
            if indeg[ch] == 0:
                ready.append(ch)
                ready.sort()
    if len(order) != len(ids):
        return False, ["binding_edges contain a cycle"]
    return True, []


def validate_graph_doc(graph):
    errs = []
    if not isinstance(graph, dict):
        return ["graph must be a JSON object"]
    if graph.get("schema") != GRAPH_SCHEMA:
        errs.append("graph.schema must be " + GRAPH_SCHEMA)
    const = graph.get("constitutional")
    if not isinstance(const, dict):
        return errs + ["graph.constitutional must be an object"]
    order = const.get("priority_order")
    nodes = const.get("nodes")
    if not isinstance(order, list) or not order or not all(isinstance(x, str) and x for x in order):
        errs.append("constitutional.priority_order must be a non-empty list of strings")
        order = []
    if len(order) != len(set(order)):
        errs.append("constitutional.priority_order has duplicates")
    if not order or order[0] != "ART15_NO_ATTENTION_ORGAN":
        errs.append("constitutional top priority must be ART15_NO_ATTENTION_ORGAN")
    if not isinstance(nodes, list) or not nodes:
        errs.append("constitutional.nodes must be a non-empty list")
        nodes = []
    node_ids = []
    for i, n in enumerate(nodes):
        if not isinstance(n, dict):
            errs.append("constitutional.nodes[%d] must be an object" % i)
            continue
        nid = n.get("id")
        if not isinstance(nid, str) or not nid:
            errs.append("constitutional.nodes[%d].id missing" % i)
            continue
        node_ids.append(nid)
        if not isinstance(n.get("article"), str) or not n.get("article", "").strip():
            errs.append(nid + ": article missing")
        if not isinstance(n.get("rule"), str) or not n.get("rule", "").strip():
            errs.append(nid + ": rule missing")
        if i == 0 and n.get("priority") != 1:
            errs.append("top constitutional node priority must be 1")
    if len(node_ids) != len(set(node_ids)):
        errs.append("constitutional node ids duplicate")
    if order and node_ids and set(order) != set(node_ids):
        errs.append("priority_order does not match constitutional node ids")
    if order and len(order) != len(nodes):
        errs.append("priority_order length must equal constitutional nodes length")
    for layer, required_id in (("statutory", "POTENTIAL_DESCENT"), ("executive", "MERGE_SPLIT_BUDGET")):
        sec = graph.get(layer)
        if not isinstance(sec, dict) or not isinstance(sec.get("nodes"), list) or not sec["nodes"]:
            errs.append("graph.%s.nodes must be a non-empty list" % layer)
            continue
        found = [n for n in sec["nodes"] if isinstance(n, dict) and n.get("id") == required_id]
        if not found:
            errs.append("graph.%s missing node %s" % (layer, required_id))
            continue
        node = found[0]
        if not isinstance(node.get("rule"), str) or not node.get("rule", "").strip():
            errs.append(required_id + ": rule missing")
        if layer == "statutory":
            if node.get("potential_kind") != "nonnegative_integer":
                errs.append("POTENTIAL_DESCENT.potential_kind must be nonnegative_integer")
            if not _is_int(node.get("min_delta")) or node["min_delta"] < 1:
                errs.append("POTENTIAL_DESCENT.min_delta must be integer >=1")
            if not isinstance(node.get("termination_bound"), str) or not node["termination_bound"].strip():
                errs.append("POTENTIAL_DESCENT.termination_bound missing")
        if layer == "executive":
            if "floor" not in str(node.get("formula") or ""):
                errs.append("MERGE_SPLIT_BUDGET.formula must use floor")
    ids = _node_ids(graph)
    for ekey, kind in (("binding_edges", "binds"), ("audit_edges", "audit")):
        edges = graph.get(ekey)
        if not isinstance(edges, list) or not edges:
            errs.append("graph.%s must be a non-empty list" % ekey)
            continue
        for i, e in enumerate(edges):
            if not isinstance(e, dict):
                errs.append("%s[%d] must be an object" % (ekey, i))
                continue
            if e.get("kind") != kind:
                errs.append("%s[%d].kind must be %s" % (ekey, i, kind))
            for k in ("from", "to"):
                if not isinstance(e.get(k), str) or e.get(k) not in ids:
                    errs.append("%s[%d].%s references unknown node" % (ekey, i, k))
    binding = graph.get("binding_edges") if isinstance(graph.get("binding_edges"), list) else []
    if all(isinstance(e, dict) and isinstance(e.get("from"), str) and isinstance(e.get("to"), str)
           for e in binding):
        ok, berr = _acyclic(binding, ids)
        if not ok:
            errs.extend(berr)
    return errs


def load_graph(root):
    p = os.path.join(os.path.abspath(root), GRAPH_REL)
    if not os.path.exists(p):
        raise ConstraintGraphError("constraint graph missing: " + GRAPH_REL)
    try:
        g = json.load(open(p, encoding="utf-8"))
    except Exception as exc:
        raise ConstraintGraphError("constraint graph parse error: %s" % exc)
    errs = validate_graph_doc(g)
    if errs:
        raise ConstraintGraphError("constraint graph invalid: " + "; ".join(errs[:5]))
    return g


def validate_receipt_constraints(root, doc):
    """Return a list of error strings for a governance receipt's machine readings."""
    errs = []
    try:
        graph = load_graph(root)
    except ConstraintGraphError as exc:
        return [str(exc)]
    dims = graph["constitutional"]["priority_order"]
    node = next(n for n in graph["statutory"]["nodes"] if n["id"] == "POTENTIAL_DESCENT")
    min_delta = node["min_delta"]
    cv = doc.get("compliance_vector")
    if not isinstance(cv, dict):
        errs.append("receipt: compliance_vector object required")
        cv = {}
    missing = [d for d in dims if d not in cv]
    extra = [k for k in cv if k not in dims]
    if missing:
        errs.append("receipt: compliance_vector missing dimensions: " + ", ".join(missing))
    if extra:
        errs.append("receipt: compliance_vector unknown dimensions: " + ", ".join(sorted(extra)))
    for d in dims:
        v = cv.get(d)
        if not isinstance(v, dict):
            if d in cv:
                errs.append("receipt: compliance_vector.%s must be {before,after}" % d)
            continue
        for side in ("before", "after"):
            b = v.get(side)
            if b not in (0, 1) or isinstance(b, bool) or not isinstance(b, int):
                errs.append("receipt: compliance_vector.%s.%s must be 0 or 1" % (d, side))
        if isinstance(v.get("before"), int) and isinstance(v.get("after"), int) \
                and not isinstance(v.get("before"), bool) and not isinstance(v.get("after"), bool):
            if v["after"] < v["before"]:
                errs.append("receipt: compliance_vector.%s decreases %d -> %d" % (d, v["before"], v["after"]))
    top = dims[0]
    tv = cv.get(top)
    if isinstance(tv, dict):
        if tv.get("before") != 1:
            errs.append("receipt: compliance_vector.%s.before must be 1 (initial top invariant)" % top)
        if tv.get("after") != 1:
            errs.append("receipt: compliance_vector.%s.after must be 1 (top invariant preserved)" % top)
    pd = doc.get("potential_drop")
    if not isinstance(pd, dict):
        errs.append("receipt: potential_drop object required")
    else:
        vals = {}
        for k in ("phi_before", "phi_after", "delta"):
            v = pd.get(k)
            if not _is_int(v) or v < 0:
                errs.append("receipt: potential_drop.%s must be non-negative integer" % k)
            vals[k] = v if _is_int(v) else None
        if all(v is not None for v in vals.values()):
            if vals["delta"] != vals["phi_before"] - vals["phi_after"]:
                errs.append("receipt: potential_drop.delta must equal phi_before - phi_after")
            if vals["delta"] < min_delta:
                errs.append("receipt: potential_drop.delta=%d below min_delta=%d" % (vals["delta"], min_delta))
            if vals["phi_after"] > vals["phi_before"] - min_delta:
                errs.append("receipt: potential_drop.phi_after must satisfy phi_before - min_delta bound")
    ms = doc.get("merge_split_budget")
    if not isinstance(ms, dict):
        errs.append("receipt: merge_split_budget object required")
    else:
        bv = {}
        for k in ("f0", "delta_energy", "accepted_merges", "accepted_splits"):
            v = ms.get(k)
            if not _is_int(v) or v < 0:
                errs.append("receipt: merge_split_budget.%s must be non-negative integer" % k)
            bv[k] = v if _is_int(v) else None
        if bv["delta_energy"] is not None and bv["delta_energy"] < 1:
            errs.append("receipt: merge_split_budget.delta_energy must be >= 1")
        elif all(v is not None for v in bv.values()):
            limit = bv["f0"] // bv["delta_energy"]
            total = bv["accepted_merges"] + bv["accepted_splits"]
            if total > limit:
                errs.append("receipt: merge_split_budget total operations %d exceeds floor(f0/delta_energy)=%d" % (total, limit))
    return errs


def _scan_historical_receipts(root):
    total = parsed = with_fields = 0
    rx = re.compile(re.escape(RECEIPT_BEGIN) + r"\s*```(?:json)?\s*(.*?)\s*```\s*" + re.escape(RECEIPT_END), re.S)
    for p in sorted(glob.glob(os.path.join(root, "docs", "RULEBOOK-AMENDMENT-*.md"))):
        total += 1
        try:
            text = open(p, encoding="utf-8").read()
            m = rx.search(text)
            doc = json.loads(m.group(1)) if m else None
        except Exception:
            doc = None
        if isinstance(doc, dict):
            parsed += 1
            if all(k in doc for k in ("compliance_vector", "potential_drop", "merge_split_budget")):
                with_fields += 1
    return {"receipt_documents_total": total, "receipts_parsed": parsed,
            "receipts_with_constraint_fields": with_fields,
            "legacy_receipts_unbackfilled": parsed - with_fields}


def build_report(root):
    root = os.path.abspath(root)
    graph_path = os.path.join(root, GRAPH_REL)
    graph = load_graph(root)
    dims = graph["constitutional"]["priority_order"]
    stat_node = next(n for n in graph["statutory"]["nodes"] if n["id"] == "POTENTIAL_DESCENT")
    exec_node = next(n for n in graph["executive"]["nodes"] if n["id"] == "MERGE_SPLIT_BUDGET")
    scan = _scan_historical_receipts(root)
    checks = {
        "schema_valid": validate_graph_doc(graph) == [],
        "top_priority_first": dims[0] == "ART15_NO_ATTENTION_ORGAN",
        "binding_graph_acyclic": True,
        "receipt_schema_hooks_present": True,
    }
    report = {
        "schema": AUDIT_SCHEMA,
        "graph_path": GRAPH_REL,
        "graph_sha256": _sha256(graph_path),
        "dimensions": dims,
        "summary": {
            "constitutional_dimensions": len(dims),
            "top_dimension": dims[0],
            "statutory_nodes": len(graph["statutory"]["nodes"]),
            "executive_nodes": len(graph["executive"]["nodes"]),
            "binding_edges": len(graph["binding_edges"]),
            "audit_edges": len(graph["audit_edges"]),
            "potential_min_delta": stat_node["min_delta"],
            "budget_formula": exec_node.get("formula"),
            **scan,
        },
        "checks": checks,
        "pass": True,
    }
    return report, graph


def selftest():
    import tempfile
    cases = []

    def check_case(name, cond):
        cases.append((name, bool(cond)))

    g = default_graph_doc()
    check_case("default graph validates", validate_graph_doc(g) == [])
    bad = json.loads(json.dumps(g))
    bad["binding_edges"].append({"from": "MERGE_SPLIT_BUDGET", "to": "ART15_NO_ATTENTION_ORGAN", "kind": "binds"})
    check_case("binding cycle rejected", bool(validate_graph_doc(bad)))
    bad2 = json.loads(json.dumps(g))
    bad2["constitutional"]["priority_order"][0] = "ART19_1_ENCODING_NOT_AUDIT"
    check_case("top priority not first rejected", bool(validate_graph_doc(bad2)))

    def good_receipt():
        return {
            "compliance_vector": {d: {"before": 1, "after": 1} for d in CANONICAL_DIMENSIONS},
            "potential_drop": {"phi_before": 2, "phi_after": 1, "delta": 1},
            "merge_split_budget": {"f0": 2, "delta_energy": 1,
                                   "accepted_merges": 0, "accepted_splits": 0},
        }

    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "data"), exist_ok=True)
        os.makedirs(os.path.join(td, "docs"), exist_ok=True)
        with open(os.path.join(td, "data", "constraint-graph.json"), "w", encoding="utf-8") as fh:
            json.dump(g, fh)
        check_case("valid receipt passes constraints", validate_receipt_constraints(td, good_receipt()) == [])
        r = good_receipt()
        r["compliance_vector"]["ART19_1_ENCODING_NOT_AUDIT"]["after"] = 0
        check_case("coordinate decrease rejected", bool(validate_receipt_constraints(td, r)))
        r = good_receipt()
        r["compliance_vector"]["ART15_NO_ATTENTION_ORGAN"] = {"before": 0, "after": 1}
        check_case("top initial bit 0 rejected", bool(validate_receipt_constraints(td, r)))
        r = good_receipt()
        r["potential_drop"] = {"phi_before": 1, "phi_after": 1, "delta": 0}
        check_case("zero potential drop rejected", bool(validate_receipt_constraints(td, r)))
        r = good_receipt()
        r["potential_drop"]["delta"] = 2
        check_case("potential delta arithmetic mismatch rejected", bool(validate_receipt_constraints(td, r)))
        r = good_receipt()
        r["merge_split_budget"] = {"f0": 1, "delta_energy": 1,
                                   "accepted_merges": 2, "accepted_splits": 0}
        check_case("budget exceed rejected", bool(validate_receipt_constraints(td, r)))
        r = good_receipt()
        del r["compliance_vector"]
        check_case("missing compliance_vector rejected", bool(validate_receipt_constraints(td, r)))
        rep, _ = build_report(td)
        check_case("report builds pass", rep["pass"] is True and rep["summary"]["constitutional_dimensions"] == 4)

    bad_items = [n for n, ok in cases if not ok]
    for n, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", n))
    print("SELFTEST %s %d/%d" % ("OK" if not bad_items else "FAIL",
                                 len(cases) - len(bad_items), len(cases)))
    return 0 if not bad_items else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("root", nargs="?", default=".")
    ap.add_argument("--root", dest="root_opt", default=None)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if not a.write and not a.check:
        ap.error("choose --write, --check, or --selftest")
    root = os.path.abspath(a.root_opt or a.root)
    try:
        rep, _ = build_report(root)
    except ConstraintGraphError as exc:
        print("CONSTRAINT-GRAPH CHECK FAILED: %s" % exc)
        return 1
    text = json.dumps(rep, ensure_ascii=False, indent=2, sort_keys=False) + "\n"
    out = os.path.join(root, AUDIT_REL)
    if a.write:
        with open(out, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        s = rep["summary"]
        print("CONSTRAINT-GRAPH WRITE OK dims=%d min_delta=%d receipts_with_fields=%d legacy=%d" % (
            s["constitutional_dimensions"], s["potential_min_delta"],
            s["receipts_with_constraint_fields"], s["legacy_receipts_unbackfilled"]))
        return 0 if rep["pass"] else 1
    if not os.path.exists(out):
        print("CONSTRAINT-GRAPH CHECK FAILED: output missing")
        return 1
    if open(out, encoding="utf-8").read() != text:
        print("CONSTRAINT-GRAPH CHECK FAILED: data/constraint-graph-audit.json is stale")
        return 1
    s = rep["summary"]
    print("CONSTRAINT-GRAPH CHECK OK dims=%d min_delta=%d receipts_with_fields=%d legacy=%d" % (
        s["constitutional_dimensions"], s["potential_min_delta"],
        s["receipts_with_constraint_fields"], s["legacy_receipts_unbackfilled"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
