#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gate_order_audit.py — static commutativity/order audit for the rebuild DAG.

Reads the node table in tools/rebuild_derived.py and checks:
- unique writer per derived path;
- acyclic graph and declared list order is topological;
- every read/write overlap is oriented by an actual DAG path from writer to reader;
- no reverse overlap (a reader appearing before the writer that feeds it);
- reports file-disjoint node pairs as candidate commuting pairs (file-level, not a proof
  of semantic commutation).

Usage:
  python tools/gate_order_audit.py --root . --write
  python tools/gate_order_audit.py --root . --check
  python tools/gate_order_audit.py --selftest
"""
import argparse
import glob
import hashlib
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rebuild_derived as rd

SCHEMA = "aml-gate-order-audit/v1"
OUT_REL = "data/gate-order-audit.json"


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _expand(root, patterns):
    out = set()
    for pat in patterns or []:
        if any(ch in pat for ch in "*?["):
            for p in glob.glob(os.path.join(root, pat), recursive=True):
                if os.path.isfile(p):
                    out.add(os.path.relpath(p, root).replace(os.sep, "/"))
        else:
            out.add(pat)
    return sorted(out)


def _reachability(ids, after_map):
    adj = {i: set() for i in ids}
    for nid, deps in after_map.items():
        for dep in deps:
            adj[dep].add(nid)
    reach = {}
    for start in ids:
        seen = set()
        stack = list(adj[start])
        while stack:
            cur = stack.pop()
            if cur in seen:
                continue
            seen.add(cur)
            stack.extend(adj[cur] - seen)
        reach[start] = seen
    return reach


def build_report(root, nodes=None):
    root = os.path.abspath(root)
    nodes = rd.NODES if nodes is None else nodes
    ids = [n["id"] for n in nodes]
    pos = {nid: i for i, nid in enumerate(ids)}
    after_map = {n["id"]: list(n.get("after", [])) for n in nodes}
    order = rd.topo_order(nodes)
    errors = []
    if order != ids:
        errors.append("declared list order is not the canonical topological order")
    edges = []
    for n in nodes:
        for dep in n.get("after", []):
            edges.append([dep, n["id"]])
    edges.sort()
    reach = _reachability(ids, after_map)
    reads = {n["id"]: _expand(root, n.get("reads")) for n in nodes}
    writes = {n["id"]: _expand(root, n.get("writes")) for n in nodes}
    writer_map = {}
    for nid in ids:
        for path in writes[nid]:
            writer_map.setdefault(path, []).append(nid)
    duplicate_writers = [
        {"path": p, "writers": sorted(ws)} for p, ws in sorted(writer_map.items()) if len(ws) > 1
    ]
    for dup in duplicate_writers:
        errors.append("duplicate writer for %s: %s" % (dup["path"], ",".join(dup["writers"])))
    overlaps = {}
    reverse_overlaps = []
    missing_dependencies = []
    for path, ws in sorted(writer_map.items()):
        if len(ws) != 1:
            continue
        w = ws[0]
        for r in ids:
            if r == w or path not in reads[r]:
                continue
            key = (w, r)
            if pos[w] < pos[r]:
                overlaps.setdefault(key, []).append(path)
                if r not in reach[w]:
                    missing_dependencies.append({"writer": w, "reader": r, "path": path})
                    errors.append("overlap %s -> %s (%s) lacks a DAG dependency path" % (w, r, path))
            else:
                reverse_overlaps.append({"writer": w, "reader": r, "path": path})
                errors.append("reverse overlap: reader %s precedes writer %s for %s" % (r, w, path))
    overlap_list = [
        {"writer": w, "reader": r, "paths": sorted(paths)}
        for (w, r), paths in sorted(overlaps.items())
    ]
    disjoint_pairs = 0
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            wa = set(writes[a])
            wb = set(writes[b])
            if wa & wb:
                continue
            if any(p in wb for p in reads[a]) or any(p in wa for p in reads[b]):
                continue
            if any(p in reads[a] and p in reads[b] for p in set(reads[a]) & set(reads[b])):
                pass
            disjoint_pairs += 1
    checks = {
        "acyclic": True,
        "unique_writer": not duplicate_writers,
        "declared_order_is_topological": order == ids,
        "all_overlaps_have_dag_path": not missing_dependencies,
        "no_reverse_overlaps": not reverse_overlaps,
        "pass": not errors,
    }
    report = {
        "schema": SCHEMA,
        "source": "tools/rebuild_derived.py",
        "source_sha256": _sha256(os.path.join(root, "tools", "rebuild_derived.py"))
        if os.path.exists(os.path.join(root, "tools", "rebuild_derived.py")) else None,
        "nodes": ids,
        "edges": edges,
        "canonical_order": order,
        "summary": {
            "nodes": len(nodes),
            "edges": len(edges),
            "overlap_pairs": len(overlap_list),
            "reverse_overlaps": len(reverse_overlaps),
            "missing_dependencies": len(missing_dependencies),
            "duplicate_writers": len(duplicate_writers),
            "file_disjoint_pairs": disjoint_pairs,
            "errors": len(errors),
        },
        "overlaps": overlap_list,
        "reverse_overlaps": reverse_overlaps,
        "missing_dependencies": missing_dependencies,
        "duplicate_writers": duplicate_writers,
        "errors": errors,
        "checks": checks,
        "pass": not errors,
    }
    return report


def selftest():
    cases = []

    def check_case(name, cond):
        cases.append((name, bool(cond)))

    def make_tree(td, paths):
        for rel in paths:
            p = os.path.join(td, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True) if os.path.dirname(p) else None
            open(p, "w").write("x\n")

    with tempfile.TemporaryDirectory() as td:
        make_tree(td, ["a.txt", "b.txt"])
        rep_ok = build_report(td, [
            {"id": "a", "after": [], "reads": [], "writes": ["a.txt"]},
            {"id": "b", "after": ["a"], "reads": ["a.txt"], "writes": ["b.txt"]},
        ])
        check_case("valid chain has one ordered overlap",
                   rep_ok["pass"] and len(rep_ok["overlaps"]) == 1)
        rep_no_edge = build_report(td, [
            {"id": "a", "after": [], "reads": [], "writes": ["a.txt"]},
            {"id": "b", "after": [], "reads": ["a.txt"], "writes": ["b.txt"]},
        ])
        check_case("overlap without DAG path rejected",
                   bool(rep_no_edge["missing_dependencies"]) and not rep_no_edge["pass"])

    with tempfile.TemporaryDirectory() as td:
        make_tree(td, ["x.txt"])
        rep = build_report(td, [
            {"id": "reader", "after": [], "reads": ["x.txt"], "writes": []},
            {"id": "writer", "after": [], "reads": [], "writes": ["x.txt"]},
        ])
        check_case("reverse overlap rejected", bool(rep["reverse_overlaps"]) and not rep["pass"])

    with tempfile.TemporaryDirectory() as td:
        make_tree(td, ["x.txt"])
        rep = build_report(td, [
            {"id": "a", "after": [], "reads": [], "writes": ["x.txt"]},
            {"id": "b", "after": [], "reads": [], "writes": ["x.txt"]},
        ])
        check_case("duplicate writer rejected", bool(rep["duplicate_writers"]) and not rep["pass"])

    with tempfile.TemporaryDirectory() as td:
        make_tree(td, ["x.txt", "y.txt"])
        rep = build_report(td, [
            {"id": "a", "after": [], "reads": [], "writes": ["x.txt"]},
            {"id": "b", "after": [], "reads": [], "writes": ["y.txt"]},
        ])
        check_case("disjoint nodes counted as file-disjoint",
                   rep["pass"] and rep["summary"]["file_disjoint_pairs"] == 1)

    bad = [n for n, ok in cases if not ok]
    for n, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", n))
    print("SELFTEST %s %d/%d" % ("OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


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
    rep = build_report(root)
    text = json.dumps(rep, ensure_ascii=False, indent=2, sort_keys=False) + "\n"
    out_path = os.path.join(root, OUT_REL)
    if a.write:
        with open(out_path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        s = rep["summary"]
        print("GATE-ORDER WRITE %s nodes=%d overlaps=%d reverse=%d missing_dep=%d dup=%d" % (
            "OK" if rep["pass"] else "FAIL", s["nodes"], s["overlap_pairs"],
            s["reverse_overlaps"], s["missing_dependencies"], s["duplicate_writers"]))
        return 0 if rep["pass"] else 1
    if not os.path.exists(out_path):
        print("GATE-ORDER CHECK FAILED: output missing")
        return 1
    disk = open(out_path, encoding="utf-8").read()
    if disk != text:
        print("GATE-ORDER CHECK FAILED: data/gate-order-audit.json is stale")
        return 1
    if not rep["pass"]:
        for e in rep["errors"]:
            print("GATE-ORDER ERROR:", e)
        return 1
    s = rep["summary"]
    print("GATE-ORDER CHECK OK nodes=%d overlaps=%d disjoint_pairs=%d" % (
        s["nodes"], s["overlap_pairs"], s["file_disjoint_pairs"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
