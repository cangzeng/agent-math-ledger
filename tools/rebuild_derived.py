#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rebuild_derived.py — one-command rebuild DAG for the math-ledger derived views.

Executes the derived-view generators in a declared partial order, then refreshes the
published-readings sidecar manifest for artifacts whose bytes changed. The node table
below is also the single source consumed by tools/gate_order_audit.py, which checks
that every overlapping read/write pair is ordered by the DAG.

Usage:
  python tools/rebuild_derived.py --root . --write
  python tools/rebuild_derived.py --root . --print-dag
  python tools/rebuild_derived.py --selftest

Optional extra not in the core math-repo DAG: when sibling physics/falsification roots
are mounted, rebuild feed separately with tools/make_feed.py (it depends on external
root paths and is not part of this local DAG).
"""
import argparse
import datetime
import json
import os
import subprocess
import sys
from pathlib import Path

# Each node: id, kind, cmd template (root-relative scripts), after ids, reads/writes globs.
# Order in this list is the deterministic tie-breaker for topological execution.
NODES = [
    {
        "id": "tasks", "kind": "cmd",
        "cmd": ["tools/make_tasks.py", "{root}"],
        "after": [],
        "reads": ["rows/*.json", "data/decay-classes.json", "data/decay-events.json"],
        "writes": ["tasks.json"],
    },
    {
        "id": "decay_window", "kind": "cmd",
        "cmd": ["tools/decay_scan.py", "--root", "{root}", "--write-window-report"],
        "after": ["tasks"],
        "reads": ["data/decay-classes.json", "data/decay-events.json", "tasks.json"],
        "writes": ["data/decay-window-report.json"],
    },
    {
        "id": "work_orders", "kind": "cmd",
        "cmd": ["tools/work_orders.py", "{root}"],
        "after": ["tasks"],
        "reads": ["tasks.json", "data/decay-classes.json"],
        "writes": ["WORK-ORDERS.md", "data/work-orders.json"],
    },
    {
        "id": "starters", "kind": "cmd",
        "cmd": ["tools/build_starters.py", "{root}", "--write"],
        "after": ["work_orders"],
        "reads": ["data/work-orders.json", "feed/physics.json"],
        "writes": ["WORK-ORDER-STARTERS.md", "data/work-order-starters.json"],
    },
    {
        "id": "recognition", "kind": "cmd",
        "cmd": ["tools/build_recognition_board.py", "--root", "{root}", "--write"],
        "after": ["tasks"],
        "reads": ["tasks.json", "rows/*.json"],
        "writes": ["ALL-TASK-RECOGNITION.md", "data/recognition-board.json", "recognition.html"],
    },
    {
        "id": "leaderboard", "kind": "cmd",
        "cmd": ["tools/build_leaderboard.py", "--rulebook-tag", "{rulebook_tag}", "--root", "{root}"],
        "after": ["tasks"],
        "reads": ["tasks.json", "rows/*.json"],
        "writes": ["data/leaderboard.json", "index.html"],
    },
    {
        "id": "progress_board", "kind": "cmd",
        "cmd": ["tools/build_progress_board.py", "{root}", "--write"],
        "after": ["tasks", "leaderboard"],
        "reads": ["tasks.json", "data/leaderboard.json"],
        "writes": ["HALL-OF-PROGRESS.md", "data/progress-board.json"],
    },
    {
        "id": "onboarding_metrics", "kind": "cmd",
        "cmd": ["tools/onboarding_metrics.py", "{root}", "--write"],
        "after": ["tasks"],
        "reads": ["tasks.json", "rows/*.json"],
        "writes": ["data/onboarding-metrics.json"],
    },
    {
        "id": "status", "kind": "cmd",
        "cmd": ["tools/build_status.py", "--root", "{root}"],
        "after": ["tasks", "leaderboard"],
        "reads": ["tasks.json", "data/leaderboard.json"],
        "writes": ["data/status.json"],
    },
    {
        "id": "evidence_rank", "kind": "cmd",
        "cmd": ["tools/evidence_rank_report.py", "--root", "{root}", "--write"],
        "after": ["tasks"],
        "reads": ["tasks.json", "rows/*.json"],
        "writes": ["data/evidence-rank-report.json"],
    },
    {
        "id": "five_board", "kind": "cmd",
        "cmd": ["tools/five_board_recognition.py", "--root", "{root}", "--write"],
        "after": ["leaderboard"],
        "reads": ["data/leaderboard.json", "data/service-ledger.json", "data/thanks-ledger.json"],
        "writes": ["FIVE-BOARD-RECOGNITION.md", "data/five-board-recognition.json"],
    },
    {
        "id": "cross_ledger", "kind": "cmd",
        "cmd": ["tools/cross_ledger_obstruction.py", "--root", "{root}", "--write"],
        "after": ["tasks"],
        "reads": ["tasks.json", "feed/falsification.json", "feed/physics.json"],
        "writes": ["data/cross-ledger-obstruction.json"],
    },
    {
        "id": "gate_support", "kind": "cmd",
        "cmd": ["tools/gate_support_audit.py", "--root", "{root}", "--write"],
        "after": ["tasks"],
        "reads": [".github/workflows/*.yml", "tools/*.py"],
        "writes": ["data/gate-support-audit.json"],
    },
    {
        "id": "proof_skeletons", "kind": "cmd",
        "cmd": ["tools/proof_skeleton_audit.py", "--root", "{root}", "--write"],
        "after": ["tasks"],
        "reads": ["rows/*.json", "data/proof-skeleton-registry.json"],
        "writes": ["data/proof-skeleton-audit.json"],
    },
    {
        "id": "constraint_graph", "kind": "cmd",
        "cmd": ["tools/constraint_graph_audit.py", "--root", "{root}", "--write"],
        "after": ["tasks"],
        "reads": ["data/constraint-graph.json", "docs/RULEBOOK-AMENDMENT-*.md"],
        "writes": ["data/constraint-graph-audit.json"],
    },
    {
        "id": "published_readings_stamp", "kind": "stamp",
        "cmd": [],
        "after": ["tasks", "leaderboard", "progress_board", "onboarding_metrics", "status"],
        "reads": ["data/published-readings.json", "tasks.json", "data/leaderboard.json",
                  "data/progress-board.json", "data/onboarding-metrics.json", "data/status.json"],
        "writes": ["data/published-readings.json"],
    },
    {
        "id": "gate_order", "kind": "cmd",
        "cmd": ["tools/gate_order_audit.py", "--root", "{root}", "--write"],
        "after": ["published_readings_stamp", "proof_skeletons", "constraint_graph", "gate_support",
                  "cross_ledger", "five_board", "evidence_rank", "recognition",
                  "starters", "work_orders", "decay_window"],
        "reads": ["tools/rebuild_derived.py", "tools/gate_order_audit.py"],
        "writes": ["data/gate-order-audit.json"],
    },
]
NODE_BY_ID = {n["id"]: n for n in NODES}


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def topo_order(nodes=None):
    nodes = NODES if nodes is None else nodes
    index = {n["id"]: i for i, n in enumerate(nodes)}
    if len(index) != len(nodes):
        raise ValueError("duplicate node id")
    indeg = {n["id"]: 0 for n in nodes}
    children = {n["id"]: [] for n in nodes}
    for n in nodes:
        for dep in n.get("after", []):
            if dep not in index:
                raise ValueError("%s: unknown dependency %s" % (n["id"], dep))
            indeg[n["id"]] += 1
            children[dep].append(n["id"])
    ready = sorted([i for i, d in indeg.items() if d == 0], key=lambda x: index[x])
    order = []
    while ready:
        cur = ready.pop(0)
        order.append(cur)
        for ch in children[cur]:
            indeg[ch] -= 1
            if indeg[ch] == 0:
                ready.append(ch)
                ready.sort(key=lambda x: index[x])
    if len(order) != len(nodes):
        raise ValueError("cycle in rebuild DAG")
    return order


def resolve_rulebook_tag(root):
    proc = subprocess.run(["git", "-C", str(root), "rev-parse", "v0.3-rulebook^{commit}"],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if proc.returncode != 0:
        raise RuntimeError("cannot resolve v0.3-rulebook tag: " + proc.stderr.strip())
    return "v0.3-rulebook@" + proc.stdout.strip()


def _sha256(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def stamp_changed_readings(root, verified_at=None, verified_commit=None):
    root = Path(root).resolve()
    sys.path.insert(0, os.path.join(str(root), "tools"))
    import published_readings_stamp as prs
    import published_readings_check as prc
    manifest_path = root / prc.MANIFEST_REL
    if not manifest_path.exists():
        raise RuntimeError("missing %s" % prc.MANIFEST_REL)
    doc = json.loads(manifest_path.read_text(encoding="utf-8"))
    if doc.get("schema") != prc.SCHEMA:
        raise RuntimeError("manifest schema mismatch")
    changed = []
    for entry in doc.get("readings") or []:
        rel = entry.get("path")
        if not rel or rel == prc.MANIFEST_REL:
            continue
        p = root / rel
        if not p.exists():
            raise RuntimeError("published reading missing on disk: " + rel)
        if _sha256(p) != entry.get("sha256"):
            changed.append(rel)
    if not changed:
        return {"changed_paths": [], "verified_at": None, "verified_commit": None}
    commit = verified_commit
    if not commit:
        proc = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if proc.returncode != 0:
            raise RuntimeError("cannot resolve HEAD for stamp")
        commit = proc.stdout.strip()
    stamp_time = verified_at or utc_now()
    doc = prs.update_manifest(root, doc, changed, stamp_time, commit)
    prc.write_manifest(root, doc)
    return {"changed_paths": sorted(changed), "verified_at": stamp_time, "verified_commit": commit}


def run_dag(root, rulebook_tag=None, verbose=True):
    root = Path(root).resolve()
    tag = rulebook_tag or resolve_rulebook_tag(root)
    order = topo_order()
    if order != [n["id"] for n in NODES]:
        raise RuntimeError("declaration order is not topological: " + ",".join(order))
    results = []
    for idx, nid in enumerate(order, start=1):
        node = NODE_BY_ID[nid]
        if verbose:
            print("[%d/%d] %s" % (idx, len(order), nid))
        if node["kind"] == "stamp":
            res = stamp_changed_readings(root)
            results.append({"id": nid, "kind": "stamp", **res})
            if verbose:
                print("  stamp changed=%s" % (",".join(res["changed_paths"]) or "(none)"))
        else:
            argv = [sys.executable]
            for tok in node["cmd"]:
                argv.append(tok.format(root=str(root), rulebook_tag=tag))
            proc = subprocess.run(argv, cwd=str(root))
            if proc.returncode != 0:
                raise RuntimeError("node %s failed rc=%d" % (nid, proc.returncode))
            results.append({"id": nid, "kind": "cmd", "cmd": node["cmd"], "rc": 0})
    return results


def selftest():
    cases = []

    def check_case(name, cond):
        cases.append((name, bool(cond)))

    order = topo_order()
    pos = {nid: i for i, nid in enumerate(order)}
    check_case("declared order is topological", order == [n["id"] for n in NODES])
    check_case("all dependencies precede dependents",
               all(pos[d] < pos[n["id"]] for n in NODES for d in n.get("after", [])))
    cyclic = [
        {"id": "a", "after": ["b"], "reads": [], "writes": []},
        {"id": "b", "after": ["a"], "reads": [], "writes": []},
    ]
    raised = False
    try:
        topo_order(cyclic)
    except ValueError:
        raised = True
    check_case("cycle rejected", raised)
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
    ap.add_argument("--print-dag", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--rulebook-tag", default=None)
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    root = os.path.abspath(a.root_opt or a.root)
    if a.list or a.print_dag:
        for i, nid in enumerate(topo_order(), start=1):
            n = NODE_BY_ID[nid]
            print("%02d %-24s after=%s" % (i, nid, ",".join(n.get("after", [])) or "-"))
        return 0
    if not a.write:
        ap.error("choose --write, --print-dag, --list, or --selftest")
    try:
        results = run_dag(root, rulebook_tag=a.rulebook_tag)
    except Exception as exc:
        print("REBUILD FAILED: %s" % exc)
        return 1
    print("REBUILD OK nodes=%d" % len(results))
    return 0


if __name__ == "__main__":
    sys.exit(main())
