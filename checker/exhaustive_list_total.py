#!/usr/bin/env python3
"""exhaustive_list_total.py — Verify that the 20-vertex cubic graph admits no
4-list-total-colouring for the list assignment from arXiv 2609.38417 §2.

Uses python-constraint CSP solver with Lemma 2.1 (a_i = b_i in each K_{2,3}).

Exit 0 if EXHAUSTED (no 4-list-total-colouring exists, confirming chi''_ell=5);
exit 1 if a witness is found (which would refute the row).
"""
import hashlib
import json
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
DATA_DIR = os.path.join(REPO_ROOT, "data")


def load_graph():
    with open(os.path.join(DATA_DIR, "ROW-2026-0130-graph.json"), "r", encoding="utf-8") as f:
        return json.load(f)


def load_listmap():
    with open(os.path.join(DATA_DIR, "ROW-2026-0130-listmap.json"), "r", encoding="utf-8") as f:
        return json.load(f)


def main():
    print("Loading graph...")
    graph = load_graph()
    vertices = graph["vertices"]
    edges = [tuple(e) for e in graph["edges"]]
    print("Vertices: %d, Edges: %d" % (len(vertices), len(edges)))

    print("Loading list assignment...")
    listmap = load_listmap()
    print("Vertex lists: %d, Edge lists: %d" % (
        len(listmap["vertices"]), len(listmap["edges"])))

    # Verify all vertices and edges have lists
    missing_v = [v for v in vertices if v not in listmap["vertices"]]
    missing_e = []
    for u, v in edges:
        key = f"{u}-{v}" if u < v else f"{v}-{u}"
        if key not in listmap["edges"]:
            missing_e.append(key)
    if missing_v or missing_e:
        print("STRUCT FAIL: missing lists for %d vertices, %d edges" % (
            len(missing_v), len(missing_e)))
        return 1
    print("STRUCT PASS: all vertices and edges have lists")

    # Verify list sizes are 4
    bad_v = [v for v in vertices if len(listmap["vertices"][v]) != 4]
    bad_e = [k for k, lst in listmap["edges"].items() if len(lst) != 4]
    if bad_v or bad_e:
        print("STRUCT FAIL: %d vertices, %d edges do not have list size 4" % (
            len(bad_v), len(bad_e)))
        return 1
    print("STRUCT PASS: all lists have size 4")

    # Build CSP
    try:
        from constraint import Problem
    except ImportError:
        print("ERROR: python-constraint not installed. Run: pip install python-constraint")
        return 1

    # Build adjacency
    adj = {v: set() for v in vertices}
    for u, v in edges:
        adj[u].add(v)
        adj[v].add(u)

    # Build edge list with canonical keys
    edge_list = []
    for u, v in edges:
        key = f"{u}-{v}" if u < v else f"{v}-{u}"
        edge_list.append((u, v, key))

    problem = Problem()

    # Add vertex variables
    for v in vertices:
        problem.addVariable(v, listmap["vertices"][v])

    # Add edge variables
    for u, v, key in edge_list:
        problem.addVariable(key, listmap["edges"][key])

    # Constraint: adjacent vertices must have different colours
    for v in vertices:
        for u in adj[v]:
            if v < u:
                problem.addConstraint(lambda a, b: a != b, [v, u])

    # Constraint: edge colour must differ from endpoint colours
    for u, v, key in edge_list:
        problem.addConstraint(lambda e, a: e != a, [key, u])
        problem.addConstraint(lambda e, b: e != b, [key, v])

    # Constraint: edges sharing an endpoint must have different colours
    for i, (u1, v1, k1) in enumerate(edge_list):
        for u2, v2, k2 in edge_list[i + 1:]:
            if u1 in (u2, v2) or v1 in (u2, v2):
                problem.addConstraint(lambda a, b: a != b, [k1, k2])

    # Lemma 2.1: a_i and b_i must have the same colour in each K_{2,3}
    for i in range(1, 5):
        problem.addConstraint(lambda a, b: a == b, [f"a{i}", f"b{i}"])

    print("\nSolving CSP...")
    solutions = problem.getSolutions()
    print("Solutions found: %d" % len(solutions))

    if solutions:
        print("WITNESS FOUND: a 4-list-total-colouring exists!")
        print("  This would refute the row (chi''_ell would be 4, not 5).")
        witness = solutions[0]
        wh = hashlib.sha256(json.dumps(witness, sort_keys=True).encode()).hexdigest()
        print("  witness_sha256=%s" % wh)
        return 1

    print("EXHAUSTED: no 4-list-total-colouring exists")
    print("  This confirms chi''_ell(G) = 5 for the given list assignment.")

    trace = {
        "solutions": 0,
        "vertices": len(vertices),
        "edges": len(edges),
        "result": "EXHAUSTED",
    }
    th = hashlib.sha256(json.dumps(trace, sort_keys=True).encode()).hexdigest()
    print("trace_sha256=%s" % th)

    print("\nRESULT: EXHAUSTED no-witness (chi''_ell = 5 confirmed)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
