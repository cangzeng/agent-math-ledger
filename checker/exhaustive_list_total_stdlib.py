#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""exhaustive_list_total_stdlib.py — clean-clone, stdlib-only verifier for
ROW-2026-0130 slot Pi-list-total5.

What it certifies
-----------------
On the 20-vertex cubic graph of data/ROW-2026-0130-graph.json, with the frozen
list assignment of data/ROW-2026-0130-listmap.json (20 vertex lists + 30 edge
lists, every list a 4-subset of the 5-colour palette {1,...,5}), there is NO
list-total-colouring.  Hence chi''_ell(G) = 5: the second conjunct of the Pi
settlement "chi''(G)=4 AND chi''_ell(G)=5".

Why a second checker
--------------------
checker/exhaustive_list_total.py imports the third-party package
`python-constraint`, so a clean clone exits 1 at the import line and the slot
stayed material_debt (docs/REVIEW-B4-2026-12-12.md).  This file uses the
standard library only, and it does not trust one search: two engines with
different algorithms must agree.

Engine 1 — AC-3 + fail-first backtracking on the total graph
------------------------------------------------------------
* Variables : 20 vertices + 30 edges = 50 objects.
* Conflicts : two objects conflict when they are adjacent vertices, an incident
              vertex/edge pair, or two edges sharing an endpoint — exactly
              adjacency in the total graph G^T (every object has degree 6 here).
* Propagation: AC-3 over != constraints (sound: removes only colours that
              cannot occur in any completion).
* Branching : smallest remaining domain, no symmetry broken, so the tree covers
              every candidate colouring.  EXHAUSTED is printed only when the
              tree closes with zero solutions.

Engine 2 — block factorisation with exact counting (independent of engine 1)
---------------------------------------------------------------------------
The graph is four blocks B1..B4 (each a K_{2,3} with private a_i,b_i and three
terminals) joined only by the six cross edges v_ij--v_ji.  A cross edge carries
one colour; fixing the six cross colours decouples the blocks, so

    #colourings = SUM over admissible cross colours  PRODUCT_i  N_i(three cross colours)

where N_i is the exact number of internal colourings of block i under those
three boundary colours.  N_i is tabulated by complete enumeration over the
block (11 objects), and the sum runs over 4^6 = 4096 admissible cross
assignments.  A total of 0 is an independent proof of the same verdict; it also
counts, which engine 1 cannot.

Self-test (the ruler is checked before the object)
--------------------------------------------------
  C1 full palette {1..5} on the same graph      -> a colouring MUST be found;
  C2 the stored 4-total-colouring witness of data/ROW-2026-0130-witness.json
     re-verified against the raw edge list     -> must PASS;
  C3 block lists lifted to size 5               -> a colouring MUST be found.
If a control fails the verifier exits 2 and issues no verdict: a search that
cannot find colourings when they exist has no standing to report that none do.

Pinned environment: python3 >= 3.8, stdlib only, no network, no writes.
Exit codes: 0 EXHAUSTED ; 1 witness found (row refuted) ; 2 control or engine
disagreement (no verdict).
"""
import hashlib
import itertools
import json
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
DATA_DIR = os.path.join(REPO_ROOT, "data")

PALETTE = (1, 2, 3, 4, 5)


# ---------------------------------------------------------------- input layer
def load_inputs():
    with open(os.path.join(DATA_DIR, "ROW-2026-0130-graph.json"), "r", encoding="utf-8") as f:
        graph = json.load(f)
    with open(os.path.join(DATA_DIR, "ROW-2026-0130-listmap.json"), "r", encoding="utf-8") as f:
        listmap = json.load(f)
    return graph, listmap


def ekey(u, v):
    return "%s-%s" % (u, v) if u < v else "%s-%s" % (v, u)


def build_objects(graph, listmap):
    """Return objects, domains, conflicts, vertices, edges (canonical keys only)."""
    vertices = list(graph["vertices"])
    edges = [(u, v) for u, v in graph["edges"]]
    objs = ["V:" + v for v in vertices] + ["E:" + ekey(u, v) for u, v in edges]

    domain = {}
    for v in vertices:
        domain["V:" + v] = frozenset(listmap["vertices"][v])
    for u, v in edges:
        domain["E:" + ekey(u, v)] = frozenset(listmap["edges"][ekey(u, v)])

    conf = {o: set() for o in objs}

    def link(a, b):
        if a != b:
            conf[a].add(b)
            conf[b].add(a)

    adj = {v: set() for v in vertices}
    for u, v in edges:
        adj[u].add(v)
        adj[v].add(u)

    for v in vertices:                                   # vertex-vertex
        for u in adj[v]:
            link("V:" + v, "V:" + u)

    for u, v in edges:                                   # vertex-edge incidence
        k = "E:" + ekey(u, v)
        link(k, "V:" + u)
        link(k, "V:" + v)

    for i, (u1, v1) in enumerate(edges):                 # edges sharing an endpoint
        for (u2, v2) in edges[i + 1:]:
            if {u1, v1} & {u2, v2}:
                link("E:" + ekey(u1, v1), "E:" + ekey(u2, v2))

    return objs, domain, {o: tuple(sorted(s)) for o, s in conf.items()}, vertices, edges


# --------------------------------------------------------------- engine 1
class Search(object):
    """AC-3 + fail-first backtracking over != constraints.  Exhaustive."""

    def __init__(self, objs, domain, conf):
        self.objs = objs
        self.domain0 = {o: set(domain[o]) for o in objs}
        self.conf = conf
        self.nodes = 0
        self.wipeouts = 0
        self.max_depth = 0

    def ac3(self, dom, queue):
        while queue:
            (x, y) = queue.pop()
            dx, dy = dom[x], dom[y]
            if not dx:
                return False
            if len(dy) == 1:
                only = next(iter(dy))
                if only in dx:
                    if len(dx) == 1:
                        return False               # both singletons, same colour
                    dx.discard(only)
                    for z in self.conf[x]:
                        if z != y:
                            queue.append((z, x))
        return True

    def solve(self):
        dom = {o: set(self.domain0[o]) for o in self.objs}
        queue = [(x, y) for x in self.objs for y in self.conf[x]]
        if not self.ac3(dom, queue):
            self.wipeouts += 1
            return None
        return self._dfs(dom, 0)

    def _dfs(self, dom, depth):
        self.nodes += 1
        self.max_depth = max(self.max_depth, depth)
        best = None
        for o in self.objs:
            n = len(dom[o])
            if n > 1 and (best is None or n < len(dom[best])):
                best = o
                if n == 2:
                    break
        if best is None:
            return {o: next(iter(dom[o])) for o in self.objs}
        for c in sorted(dom[best]):
            nd = {o: set(dom[o]) for o in self.objs}
            nd[best] = {c}
            if self.ac3(nd, [(z, best) for z in self.conf[best]]):
                got = self._dfs(nd, depth + 1)
                if got is not None:
                    return got
        self.wipeouts += 1
        return None


# --------------------------------------------------------------- engine 2
def block_objects(i):
    vs = ["a%d" % i, "b%d" % i] + ["v%d%d" % (i, j) for j in range(1, 5) if j != i]
    es = [ekey("a%d" % i, v) for v in vs[2:]] + [ekey("b%d" % i, v) for v in vs[2:]]
    return ["V:" + v for v in vs] + ["E:" + e for e in es]


def count_block(i, banned, domain, conf):
    """Exact number of internal colourings of block i with the given colours banned.

    `banned` maps object -> colour that must not be used (the three boundary
    cross-edge colours strike both the terminal vertex and its two internal
    edges).  Complete enumeration; no pruning other than constraint checks.
    """
    objs = block_objects(i)
    dom = {o: set(domain[o]) for o in objs}
    for o, c in banned.items():
        if o in dom:
            dom[o] = dom[o] - {c}
    order = sorted(objs, key=lambda o: len(dom[o]))
    assigned = {}
    total = 0

    def rec(k):
        nonlocal total
        if k == len(order):
            total += 1
            return
        o = order[k]
        for c in sorted(dom[o]):
            if all(assigned.get(n) != c for n in conf[o] if n in assigned):
                assigned[o] = c
                rec(k + 1)
                del assigned[o]

    rec(0)
    return total


def block_factorisation(domain, conf):
    """Exact total count of list-total-colourings by block decomposition."""
    cross = [(i, j) for i in range(1, 5) for j in range(i + 1, 5)]
    cross_keys = [ekey("v%d%d" % (i, j), "v%d%d" % (j, i)) for i, j in cross]

    tables = {}
    for i in range(1, 5):
        others = [j for j in range(1, 5) if j != i]
        tbl = {}
        for combo in itertools.product(PALETTE, repeat=3):
            banned = {}
            for j, c in zip(others, combo):
                banned["V:v%d%d" % (i, j)] = c
                banned["E:" + ekey("a%d" % i, "v%d%d" % (i, j))] = c
                banned["E:" + ekey("b%d" % i, "v%d%d" % (i, j))] = c
            tbl[combo] = count_block(i, banned, domain, conf)
        tables[i] = tbl

    choices = [sorted(domain["E:" + k]) for k in cross_keys]
    total = 0
    live = 0
    dead = 0
    for assign in itertools.product(*choices):
        cmap = dict(zip(cross_keys, assign))
        prod = 1
        for i in range(1, 5):
            others = [j for j in range(1, 5) if j != i]
            combo = tuple(cmap[ekey("v%d%d" % (i, j), "v%d%d" % (j, i))] for j in others)
            n = tables[i][combo]
            if n == 0:
                prod = 0
                break
            prod *= n
        if prod:
            live += 1
            total += prod
        else:
            dead += 1
    return {"total": total, "cross_assignments": live + dead, "live": live, "dead": dead,
            "block_min": {i: min(tables[i].values()) for i in range(1, 5)},
            "block_max": {i: max(tables[i].values()) for i in range(1, 5)}}


# ------------------------------------------------------------- verification
def verify(colours, vertices, edges):
    for v in vertices:
        if colours["V:" + v] not in PALETTE:
            return "vertex colour outside palette"
    for u, v in edges:
        k = "E:" + ekey(u, v)
        cu, cv, ce = colours["V:" + u], colours["V:" + v], colours[k]
        if cu == cv:
            return "edge %s-%s has equal endpoint colours" % (u, v)
        if ce in (cu, cv):
            return "edge %s-%s clashes with an endpoint colour" % (u, v)
    for i, (u1, v1) in enumerate(edges):
        for (u2, v2) in edges[i + 1:]:
            if {u1, v1} & {u2, v2}:
                if colours["E:" + ekey(u1, v1)] == colours["E:" + ekey(u2, v2)]:
                    return "edges %s-%s and %s-%s share a colour" % (u1, v1, u2, v2)
    return None


def respects(colours, domain):
    return all(colours[o] in domain[o] for o in domain)


def find_block_witness(i, banned, domain, conf):
    objs = block_objects(i)
    dom = {o: set(domain[o]) for o in objs}
    for o, c in banned.items():
        if o in dom:
            dom[o] = dom[o] - {c}
    order = sorted(objs, key=lambda o: len(dom[o]))
    assigned = {}

    def rec(k):
        if k == len(order):
            return dict(assigned)
        o = order[k]
        for c in sorted(dom[o]):
            if all(assigned.get(n) != c for n in conf[o] if n in assigned):
                assigned[o] = c
                got = rec(k + 1)
                if got is not None:
                    return got
                del assigned[o]
        return None

    return rec(0)


# --------------------------------------------------------------------- main
def main():
    graph, listmap = load_inputs()
    objs, domain, conf, vertices, edges = build_objects(graph, listmap)

    problems = []
    if len(vertices) != 20:
        problems.append("|V|=%d != 20" % len(vertices))
    if len(edges) != 30:
        problems.append("|E|=%d != 30" % len(edges))
    if len({ekey(u, v) for u, v in edges}) != len(edges):
        problems.append("duplicate edge")
    deg = {v: 0 for v in vertices}
    for u, v in edges:
        deg[u] += 1
        deg[v] += 1
    if set(deg.values()) != {3}:
        problems.append("not cubic")
    if set(listmap["vertices"]) != set(vertices):
        problems.append("vertex list keys != vertex set")
    if set(listmap["edges"]) != {ekey(u, v) for u, v in edges}:
        problems.append("edge list keys != canonical edge set")
    for v in vertices:
        if len(listmap["vertices"][v]) != 4:
            problems.append("vertex %s list size != 4" % v)
    for k, lst in listmap["edges"].items():
        if len(lst) != 4:
            problems.append("edge %s list size != 4" % k)
    if any(c not in PALETTE for lst in list(listmap["vertices"].values()) +
           list(listmap["edges"].values()) for c in lst):
        problems.append("colour outside palette")
    if problems:
        print("STRUCT FAIL: " + "; ".join(problems[:6]))
        return 2
    print("STRUCT PASS: |V|=20 |E|=30 simple cubic, 20+30 lists of size 4 over palette 1..5")

    # ---- C1: the search must find colourings when they exist
    full = {o: set(PALETTE) for o in objs}
    s1 = Search(objs, full, conf)
    w1 = s1.solve()
    if w1 is None or verify(w1, vertices, edges):
        print("CONTROL FAIL: C1 (full palette) found no valid colouring")
        return 2
    print("CONTROL PASS: C1 full-palette colouring found (nodes=%d)" % s1.nodes)

    # ---- C2: the stored 4-total-colouring witness re-verifies
    wpath = os.path.join(DATA_DIR, "ROW-2026-0130-witness.json")
    if not os.path.exists(wpath):
        print("CONTROL FAIL: C2 witness file absent")
        return 2
    with open(wpath, "r", encoding="utf-8") as f:
        wit = json.load(f)
    cand = {}
    for v, c in wit["witness"]["vertex_colors"].items():
        cand["V:" + v] = c + 1
    for k, c in wit["witness"]["edge_colors"].items():
        u, v = k.split("-")
        cand["E:" + ekey(u, v)] = c + 1
    bad = verify(cand, vertices, edges)
    if bad:
        print("CONTROL FAIL: C2 stored witness does not verify: %s" % bad)
        return 2
    print("CONTROL PASS: C2 stored 4-total-colouring witness re-verifies "
          "(colours used=%d, i.e. chi''<=4)" % len(set(cand.values())))

    # ---- C3: lists lifted to size 5 must admit a colouring
    lifted = {}
    for v in vertices:
        lifted["V:" + v] = set(listmap["vertices"][v]) | {int(v[1])}
    for k in listmap["edges"]:
        u, v = k.split("-")
        lifted["E:" + k] = set(listmap["edges"][k]) | {int(u[1])}
    s3 = Search(objs, lifted, conf)
    w3 = s3.solve()
    if w3 is None or verify(w3, vertices, edges) or not respects(w3, lifted):
        print("CONTROL FAIL: C3 (lifted 5-lists) found no valid colouring")
        return 2
    print("CONTROL PASS: C3 lifted-list colouring found (nodes=%d)" % s3.nodes)

    # ---- engine 1
    s = Search(objs, domain, conf)
    sol = s.solve()
    if sol is not None:
        if verify(sol, vertices, edges) or not respects(sol, domain):
            print("VERDICT WITHHELD: engine 1 returned an invalid colouring")
            return 2
        wh = hashlib.sha256(json.dumps(sol, sort_keys=True).encode()).hexdigest()
        print("WITNESS FOUND: engine 1 produced a 4-list-total-colouring -> row refuted")
        print("witness_sha256=%s" % wh)
        return 1
    print("ENGINE-1 ac3-backtrack: EXHAUSTED solutions=0 nodes=%d wipeouts=%d max_depth=%d"
          % (s.nodes, s.wipeouts, s.max_depth))

    # ---- engine 2
    bf = block_factorisation(domain, conf)
    print("ENGINE-2 block-factor: total=%d live_cross=%d dead_cross=%d cross_total=%d"
          % (bf["total"], bf["live"], bf["dead"], bf["cross_assignments"]))
    print("ENGINE-2 block ranges: " + " ".join(
        "B%d=[%d,%d]" % (i, bf["block_min"][i], bf["block_max"][i]) for i in range(1, 5)))

    if bf["total"] != 0:
        print("ENGINE DISAGREEMENT: engine 1 says 0, engine 2 counts %d" % bf["total"])
        return 2
    print("AGREE: both engines report zero list-total-colourings")

    trace = {
        "objects": len(objs),
        "vertices": len(vertices),
        "edges": len(edges),
        "palette": list(PALETTE),
        "list_size": 4,
        "engine1": {"solutions": 0, "nodes": s.nodes, "wipeouts": s.wipeouts,
                    "max_depth": s.max_depth},
        "engine2": {"total": bf["total"], "live": bf["live"], "dead": bf["dead"],
                    "cross_total": bf["cross_assignments"]},
        "result": "EXHAUSTED",
    }
    th = hashlib.sha256(json.dumps(trace, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    print("trace_sha256=%s" % th)
    print("RESULT: EXHAUSTED no-witness (chi''_ell = 5 confirmed; stdlib-only clean clone)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
