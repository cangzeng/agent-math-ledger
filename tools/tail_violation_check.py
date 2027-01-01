#!/usr/bin/env python3
"""Tail-violation topology and measure audit (SG-19 transfer).

Transfers the finite-type part of the symbolic record-space results:

  * finite directed graph G = (V, E), start q0, nonempty defect set D,
    admissible infinite paths from q0;
  * pruning premise: every reachable vertex has an outgoing edge;
  * CanD: vertices with a directed path to D (reverse BFS);
  * SafeReach: vertices reachable from q0 without visiting D (forward BFS);
  * SafeReach_m: vertices reachable at exactly m steps while staying safe;
  * int(W_m) nonempty  <=>  SafeReach_m intersects CanD;
  * int(E) nonempty    <=>  SafeReach is not contained in CanD;
  * E nowhere dense    <=>  SafeReach is contained in CanD;
  * E nonempty         <=>  a reachable directed cycle avoids D;
  * independent product measure: mu(F_m)=prod_{i<=m}(1-q_i), mu(E) is the
    infinite safe product (zero when the defect probabilities do not sum),
    mu(W_m)=mu(F_m)-mu(E);
  * finite irreducible Markov chain: mu(F_m)=pi_S Q^m 1, mu(E)=0,
    expected hitting time pi_S (I-Q)^(-1) 1, and rho(Q)<1.

The checker reports witness paths for the interior decisions and exact
rational values where the input measure is rational.  It does not decide the
Sigma^0_2 completeness results (those are proof-level, not finite checks).

Schema: aml-tail-violation/v1

  {
    "schema": "aml-tail-violation/v1",
    "model_id": "optional-name",
    "vertices": ["q0", "q1", "d"],
    "start": "q0",
    "edges": [["q0", "q1"], ["q1", "d"], ["d", "d"]],
    "defects": ["d"],
    "m": 1,
    "measure": { "mode": "constant_product", "q": 0.1 }
  }

  measure modes:
    {"mode": "constant_product", "q": number}
    {"mode": "level_list", "q_levels": [..], "q_tail": number}
    {"mode": "markov", "transition": [[..]], "initial": [..]}

Run:
  python tools/tail_violation_check.py --input model.json --json
  python tools/tail_violation_check.py --selftest
  python tools/tail_violation_check.py --poison
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import deque
from fractions import Fraction
from pathlib import Path

SCHEMA = "aml-tail-violation/v1"
REPORT_SCHEMA = "aml-tail-violation-audit/v1"


class TailError(ValueError):
    """Malformed tail-violation input (fail closed)."""


def _nonempty_str(value, where):
    if not isinstance(value, str) or not value.strip():
        raise TailError("%s must be a non-empty string" % where)
    return value.strip()


def _nonneg_int(value, where):
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise TailError("%s must be a non-negative integer" % where)
    return value


def _fraction_prob(value, where):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TailError("%s must be a number" % where)
    if value < 0 or value > 1:
        raise TailError("%s must lie in [0, 1]" % where)
    return Fraction(str(value))


def _frac_str(x):
    return "%d/%d" % (x.numerator, x.denominator) if x.denominator != 1 else str(x.numerator)


def _bfs_path(adj, start, targets):
    """Shortest path from start to any target; target may equal start."""
    targets = set(targets)
    if start in targets:
        return [start]
    q = deque([start])
    prev = {start: None}
    while q:
        u = q.popleft()
        for v in adj.get(u, []):
            if v in prev:
                continue
            prev[v] = u
            if v in targets:
                path = [v]
                while prev[path[-1]] is not None:
                    path.append(prev[path[-1]])
                return list(reversed(path))
            q.append(v)
    return None


def _reach(adj, start):
    seen = {start}
    q = deque([start])
    while q:
        u = q.popleft()
        for v in adj.get(u, []):
            if v not in seen:
                seen.add(v)
                q.append(v)
    return seen


def _has_cycle(adj, vertices):
    """Directed cycle inside the induced subgraph on `vertices`."""
    allowed = set(vertices)
    color = {v: 0 for v in allowed}

    def dfs(u):
        color[u] = 1
        for v in adj.get(u, []):
            if v not in allowed:
                continue
            if color[v] == 1:
                return True
            if color[v] == 0 and dfs(v):
                return True
        color[u] = 2
        return False

    for v in allowed:
        if color[v] == 0 and dfs(v):
            return True
    return False


def analyze_graph(vertices, start, edges, defects, m):
    vset = set(vertices)
    dset = set(defects)
    adj = {v: [] for v in vertices}
    rev = {v: [] for v in vertices}
    for u, v in edges:
        if v not in adj[u]:
            adj[u].append(v)
            rev[v].append(u)
    reachable = _reach(adj, start)
    pruned = all(len(adj[v]) > 0 for v in reachable)
    # reverse BFS from defects
    can_d = set(dset)
    q = deque(dset)
    while q:
        v = q.popleft()
        for u in rev[v]:
            if u not in can_d:
                can_d.add(u)
                q.append(u)
    # safe reachability
    if start in dset:
        safe_reach = set()
        safe_layers = {0: []}
    else:
        safe_set = vset - dset
        safe_reach = _reach(adj, start)
        safe_reach &= safe_set
        layers = [{start}]
        cur = {start}
        for _ in range(m):
            nxt = set()
            for u in cur:
                for v in adj[u]:
                    if v not in dset:
                        nxt.add(v)
            layers.append(nxt)
            cur = nxt
        safe_layers = {i: sorted(layers[i]) for i in range(len(layers))}
    safe_m = set(safe_layers.get(m, []))
    interior_w = bool(safe_m & can_d)
    interior_e = bool(safe_reach - can_d) if pruned else False
    if not pruned:
        branch = "premise_failed"
    elif interior_e:
        branch = "A_open_E"
    else:
        branch = "B_nowhere_dense"
    e_cycle = _has_cycle(adj, safe_reach) if safe_reach else False

    witness_w = None
    if pruned and interior_w:
        # find an actual m-step safe path ending in safe_m & can_d
        target = sorted(safe_m & can_d)[0]
        # dynamic programming over layers storing one predecessor per layer
        cur_paths = {start: [start]} if start not in dset else {}
        for _ in range(m):
            nxt_paths = {}
            for u, path in cur_paths.items():
                for v in adj[u]:
                    if v not in dset and v not in nxt_paths:
                        nxt_paths[v] = path + [v]
            cur_paths = nxt_paths
        prefix = cur_paths.get(target)
        tail_path = _bfs_path(adj, target, dset)
        if prefix is not None and tail_path is not None:
            witness_w = prefix + tail_path[1:]
    witness_e = None
    if pruned and interior_e:
        witness_e = _bfs_path(adj, start, safe_reach - can_d)
    graph = {
        "vertex_count": len(vertices),
        "edge_count": sum(len(adj[v]) for v in vertices),
        "start": start,
        "defects": sorted(dset),
        "m": m,
        "pruned_from_start": pruned,
        "theorem_applicable": pruned,
        "reachable_vertices": sorted(reachable),
        "can_reach_defect": sorted(can_d),
        "safe_reachable": sorted(safe_reach),
        "safe_reachable_m": sorted(safe_m),
        "safe_layers": safe_layers if m <= 64 else {m: sorted(safe_m)},
        "interior_W_m_nonempty": interior_w,
        "interior_E_nonempty": interior_e,
        "E_nowhere_dense": (safe_reach <= can_d) if pruned else None,
        "E_nonempty": e_cycle if pruned else None,
        "branch": branch,
        "witness_W_m": witness_w,
        "witness_E_cylinder": witness_e,
        "witness_W_m_length": len(witness_w) - 1 if witness_w else None,
        "certificate_depth_upper_bound": m + len(vertices) if interior_w else None,
    }
    return graph


def _mat_mul(a, b):
    n = len(a)
    out = [[Fraction(0) for _ in range(n)] for _ in range(n)]
    for i in range(n):
        for k in range(n):
            if a[i][k] == 0:
                continue
            aik = a[i][k]
            for j in range(n):
                if b[k][j] != 0:
                    out[i][j] += aik * b[k][j]
    return out


def _mat_pow(a, e):
    n = len(a)
    out = [[Fraction(1 if i == j else 0) for j in range(n)] for i in range(n)]
    base = a
    while e:
        if e & 1:
            out = _mat_mul(out, base)
        base = _mat_mul(base, base)
        e >>= 1
    return out


def _inv_matrix(a):
    n = len(a)
    aug = [list(a[i]) + [Fraction(1 if i == j else 0) for j in range(n)] for i in range(n)]
    for col in range(n):
        pivot = None
        for r in range(col, n):
            if aug[r][col] != 0:
                pivot = r
                break
        if pivot is None:
            raise TailError("matrix is singular; expected I-Q invertible")
        if pivot != col:
            aug[col], aug[pivot] = aug[pivot], aug[col]
        pv = aug[col][col]
        aug[col] = [x / pv for x in aug[col]]
        for r in range(n):
            if r != col and aug[r][col] != 0:
                factor = aug[r][col]
                aug[r] = [aug[r][j] - factor * aug[col][j] for j in range(2 * n)]
    return [row[n:] for row in aug]


def _strongly_connected(vertices, transition_frac):
    n = len(vertices)
    adj = {i: [j for j in range(n) if transition_frac[i][j] > 0] for i in range(n)}
    rev = {i: [] for i in range(n)}
    for i in range(n):
        for j in adj[i]:
            rev[j].append(i)

    def reach_from(start, graph):
        seen = {start}
        dq = deque([start])
        while dq:
            u = dq.popleft()
            for v in graph[u]:
                if v not in seen:
                    seen.add(v)
                    dq.append(v)
        return seen

    return len(reach_from(0, adj)) == n and len(reach_from(0, rev)) == n


def analyze_measure(vertices, defects, m, measure):
    if measure is None:
        return None
    if not isinstance(measure, dict):
        raise TailError("measure must be an object")
    mode = measure.get("mode")
    if mode == "constant_product":
        if set(measure) != {"mode", "q"}:
            raise TailError("constant_product requires exactly mode and q")
        q = _fraction_prob(measure["q"], "measure.q")
        mu_f = (1 - q) ** m
        mu_e = Fraction(1) if q == 0 else Fraction(0)
        mu_w = mu_f - mu_e
        return {
            "mode": mode,
            "m": m,
            "q": float(q),
            "mu_F_m": float(mu_f),
            "mu_E": float(mu_e),
            "mu_W_m": float(mu_w),
            "exact": {"mu_F_m": _frac_str(mu_f), "mu_E": _frac_str(mu_e), "mu_W_m": _frac_str(mu_w)},
            "sum_q_diverges": q > 0,
            "borel_cantelli_branch": "mu_E_zero" if q > 0 else "mu_E_positive",
        }
    if mode == "level_list":
        if set(measure) != {"mode", "q_levels", "q_tail"}:
            raise TailError("level_list requires exactly mode, q_levels, q_tail")
        raw_levels = measure["q_levels"]
        if not isinstance(raw_levels, list):
            raise TailError("measure.q_levels must be a list")
        levels = [_fraction_prob(x, "measure.q_levels[%d]" % i) for i, x in enumerate(raw_levels)]
        q_tail = _fraction_prob(measure["q_tail"], "measure.q_tail")
        mu_f = Fraction(1)
        for i in range(m):
            qi = levels[i] if i < len(levels) else q_tail
            mu_f *= (1 - qi)
        prefix_product = Fraction(1)
        for qv in levels:
            prefix_product *= (1 - qv)
        mu_e = prefix_product if q_tail == 0 else Fraction(0)
        mu_w = mu_f - mu_e
        if mu_w < 0:
            raise TailError("level_list measure yields negative W_m mass")
        return {
            "mode": mode,
            "m": m,
            "q_levels": [float(x) for x in levels],
            "q_tail": float(q_tail),
            "mu_F_m": float(mu_f),
            "mu_E": float(mu_e),
            "mu_W_m": float(mu_w),
            "exact": {"mu_F_m": _frac_str(mu_f), "mu_E": _frac_str(mu_e), "mu_W_m": _frac_str(mu_w)},
            "sum_q_diverges": q_tail > 0,
            "sum_q_converges": q_tail == 0,
            "borel_cantelli_branch": "mu_E_positive" if (q_tail == 0 and mu_e > 0) else "mu_E_zero",
        }
    if mode == "markov":
        if set(measure) != {"mode", "transition", "initial"}:
            raise TailError("markov requires exactly mode, transition, initial")
        n = len(vertices)
        if n > 16:
            raise TailError("markov mode supports at most 16 vertices")
        raw_t = measure["transition"]
        raw_pi = measure["initial"]
        if not isinstance(raw_t, list) or len(raw_t) != n:
            raise TailError("measure.transition must be an n x n matrix")
        if not isinstance(raw_pi, list) or len(raw_pi) != n:
            raise TailError("measure.initial must have length n")
        trans = []
        for i, row in enumerate(raw_t):
            if not isinstance(row, list) or len(row) != n:
                raise TailError("measure.transition[%d] must have length n" % i)
            prow = [_fraction_prob(x, "measure.transition[%d][%d]" % (i, j)) for j, x in enumerate(row)]
            if sum(prow) != 1:
                raise TailError("measure.transition[%d] row sum must equal 1" % i)
            trans.append(prow)
        pi = [_fraction_prob(x, "measure.initial[%d]" % i) for i, x in enumerate(raw_pi)]
        if sum(pi) != 1:
            raise TailError("measure.initial probabilities must sum to 1")
        irreducible = _strongly_connected(vertices, trans)
        dset = set(defects)
        safe_idx = [i for i, v in enumerate(vertices) if v not in dset]
        pi_s = [pi[i] for i in safe_idx]
        qmat = [[trans[i][j] for j in safe_idx] for i in safe_idx]
        # mu(F_m) = pi_S Q^m 1
        if safe_idx:
            qm = _mat_pow(qmat, m)
            row = [Fraction(0)] * len(safe_idx)
            for a, pa in enumerate(pi_s):
                if pa:
                    for b in range(len(safe_idx)):
                        row[b] += pa * qm[a][b]
            mu_f = sum(row)
        else:
            mu_f = Fraction(0)
        theorem_applicable = irreducible and bool(dset)
        mu_e = Fraction(0) if theorem_applicable else None
        mu_w = mu_f - mu_e if mu_e is not None else None
        expected_tau = None
        rho_approx = None
        rho_lt_1 = None
        if theorem_applicable:
            if safe_idx:
                i_minus_q = [
                    [Fraction(1 if i == j else 0) - qmat[i][j] for j in range(len(safe_idx))]
                    for i in range(len(safe_idx))
                ]
                inv = _inv_matrix(i_minus_q)
                vec = [sum(pi_s[i] * inv[i][j] for i in range(len(safe_idx))) for j in range(len(safe_idx))]
                expected_tau = sum(vec)
                # power iteration on Q^T for spectral radius approximation
                v = [1.0 / len(safe_idx)] * len(safe_idx)
                rho = 0.0
                for _ in range(500):
                    w = [sum(float(qmat[j][i]) * v[j] for j in range(len(safe_idx))) for i in range(len(safe_idx))]
                    norm = max(abs(x) for x in w) if w else 0.0
                    if norm == 0:
                        rho = 0.0
                        break
                    v = [x / norm for x in w]
                    if abs(norm - rho) < 1e-13:
                        rho = norm
                        break
                    rho = norm
                rho_approx = rho
                rho_lt_1 = rho < 1.0
            else:
                expected_tau = Fraction(0)
                rho_approx = 0.0
                rho_lt_1 = True
        return {
            "mode": mode,
            "m": m,
            "irreducible": irreducible,
            "theorem_applicable": theorem_applicable,
            "mu_F_m": float(mu_f),
            "mu_E": float(mu_e) if mu_e is not None else None,
            "mu_W_m": float(mu_w) if mu_w is not None else None,
            "exact": {
                "mu_F_m": _frac_str(mu_f),
                "mu_E": _frac_str(mu_e) if mu_e is not None else None,
                "mu_W_m": _frac_str(mu_w) if mu_w is not None else None,
            },
            "expected_hitting_time": float(expected_tau) if expected_tau is not None else None,
            "expected_hitting_time_exact": _frac_str(expected_tau) if expected_tau is not None else None,
            "spectral_radius_approx": rho_approx,
            "spectral_radius_lt_1": rho_lt_1,
        }
    raise TailError("unknown measure mode: %r" % (mode,))


def audit_document(doc):
    if not isinstance(doc, dict):
        raise TailError("document must be an object")
    if doc.get("schema") != SCHEMA:
        raise TailError("schema must be %s" % SCHEMA)
    allowed = {"schema", "model_id", "vertices", "start", "edges", "defects", "m", "measure"}
    if set(doc) - allowed:
        raise TailError("unknown keys: %s" % sorted(set(doc) - allowed))
    model_id = doc.get("model_id", "")
    if not isinstance(model_id, str):
        raise TailError("model_id must be a string")
    raw_vertices = doc.get("vertices")
    if not isinstance(raw_vertices, list) or not raw_vertices:
        raise TailError("vertices must be a non-empty list")
    vertices = []
    seen = set()
    for i, v in enumerate(raw_vertices):
        s = _nonempty_str(v, "vertices[%d]" % i)
        if s in seen:
            raise TailError("duplicate vertex: %s" % s)
        seen.add(s)
        vertices.append(s)
    if "start" not in doc:
        raise TailError("start is required")
    start = _nonempty_str(doc["start"], "start")
    if start not in seen:
        raise TailError("start is not a vertex")
    raw_edges = doc.get("edges")
    if not isinstance(raw_edges, list):
        raise TailError("edges must be a list")
    edges = []
    for i, e in enumerate(raw_edges):
        if not isinstance(e, list) or len(e) != 2:
            raise TailError("edges[%d] must be [u, v]" % i)
        u = _nonempty_str(e[0], "edges[%d][0]" % i)
        v = _nonempty_str(e[1], "edges[%d][1]" % i)
        if u not in seen or v not in seen:
            raise TailError("edges[%d] refers to unknown vertex" % i)
        edges.append((u, v))
    raw_defects = doc.get("defects")
    if not isinstance(raw_defects, list) or not raw_defects:
        raise TailError("defects must be a non-empty list")
    defects = []
    dseen = set()
    for i, d in enumerate(raw_defects):
        s = _nonempty_str(d, "defects[%d]" % i)
        if s not in seen:
            raise TailError("defect %s is not a vertex" % s)
        if s in dseen:
            raise TailError("duplicate defect: %s" % s)
        dseen.add(s)
        defects.append(s)
    m = _nonneg_int(doc.get("m", 0), "m")
    graph = analyze_graph(vertices, start, edges, defects, m)
    measure = analyze_measure(vertices, defects, m, doc.get("measure"))
    report = {
        "schema": REPORT_SCHEMA,
        "model_id": model_id,
        "graph": graph,
        "measure": measure,
    }
    report["summary"] = {
        "pruned_from_start": graph["pruned_from_start"],
        "theorem_applicable": graph["theorem_applicable"],
        "interior_W_m_nonempty": graph["interior_W_m_nonempty"],
        "interior_E_nonempty": graph["interior_E_nonempty"],
        "E_nowhere_dense": graph["E_nowhere_dense"],
        "E_nonempty": graph["E_nonempty"],
        "branch": graph["branch"],
        "measure_mode": measure["mode"] if measure else None,
        "measure_theorem_applicable": measure.get("theorem_applicable") if measure and measure["mode"] == "markov" else None,
    }
    return report


def _gdoc(**kw):
    base = {
        "schema": SCHEMA,
        "vertices": ["q0", "d"],
        "start": "q0",
        "edges": [["q0", "d"], ["d", "d"]],
        "defects": ["d"],
        "m": 0,
    }
    base.update(kw)
    return base


def run_selftest():
    cases = []

    def add(name, cond):
        cases.append((name, bool(cond)))

    # paper example: q0 -> d, q0 -> q, q -> q, d -> d; D={d}
    paper = audit_document({
        "schema": SCHEMA,
        "vertices": ["q0", "q", "d"],
        "start": "q0",
        "edges": [["q0", "q"], ["q0", "d"], ["q", "q"], ["d", "d"]],
        "defects": ["d"],
        "m": 0,
    })
    add("paper example pruned", paper["graph"]["pruned_from_start"])
    add("paper example interior W_0 at q0", paper["graph"]["interior_W_m_nonempty"])
    add("paper example interior E through trap q",
        paper["graph"]["interior_E_nonempty"] and paper["graph"]["branch"] == "A_open_E")
    add("paper example E nonempty via safe cycle", paper["graph"]["E_nonempty"])
    add("paper example witness E path", paper["graph"]["witness_E_cylinder"] == ["q0", "q"])
    add("paper example witness W_0 path reaches d",
        paper["graph"]["witness_W_m"] is not None and paper["graph"]["witness_W_m"][-1] == "d")

    paper1 = audit_document({
        "schema": SCHEMA,
        "vertices": ["q0", "q", "d"],
        "start": "q0",
        "edges": [["q0", "q"], ["q0", "d"], ["q", "q"], ["d", "d"]],
        "defects": ["d"],
        "m": 1,
    })
    add("paper example m=1 loses interior W_m but keeps interior E",
        not paper1["graph"]["interior_W_m_nonempty"] and paper1["graph"]["interior_E_nonempty"])

    sc = audit_document(_gdoc(
        vertices=["q0", "d"], edges=[["q0", "d"], ["d", "q0"]], defects=["d"], m=0))
    add("strongly connected: E nowhere dense, branch B",
        sc["graph"]["E_nowhere_dense"] and sc["graph"]["branch"] == "B_nowhere_dense" and
        not sc["graph"]["interior_E_nonempty"])
    add("strongly connected: interior W_0 exists", sc["graph"]["interior_W_m_nonempty"])
    sc1 = audit_document(_gdoc(
        vertices=["q0", "d"], edges=[["q0", "d"], ["d", "q0"]], defects=["d"], m=1))
    add("strongly connected: m=1 safe_reach empty", sc1["graph"]["safe_reachable_m"] == [])

    trap = audit_document(_gdoc(
        vertices=["q0", "d"], edges=[["q0", "q0"], ["d", "d"]], defects=["d"], m=0))
    add("unreachable defect leaves open E cylinder",
        trap["graph"]["interior_E_nonempty"] and trap["graph"]["branch"] == "A_open_E")
    add("unreachable defect: witness E", trap["graph"]["witness_E_cylinder"] == ["q0"])

    cycle_exit = audit_document(_gdoc(
        vertices=["q0", "q1", "d"],
        edges=[["q0", "q1"], ["q1", "q0"], ["q1", "d"], ["d", "d"]],
        defects=["d"], m=1))
    add("safe cycle with exit: E nonempty but no interior E",
        cycle_exit["graph"]["E_nonempty"] and not cycle_exit["graph"]["interior_E_nonempty"] and
        cycle_exit["graph"]["E_nowhere_dense"] and cycle_exit["graph"]["interior_W_m_nonempty"])

    chain = audit_document(_gdoc())
    add("acyclic safe part has E empty", chain["graph"]["E_nonempty"] is False)
    add("chain has interior W_0", chain["graph"]["interior_W_m_nonempty"])

    # product measures
    m1 = audit_document(_gdoc(measure={"mode": "constant_product", "q": 0.25}, m=2))
    add("constant product q=0.25 m=2",
        abs(m1["measure"]["mu_F_m"] - 0.5625) < 1e-12 and
        m1["measure"]["mu_E"] == 0.0 and
        abs(m1["measure"]["mu_W_m"] - 0.5625) < 1e-12)
    m2 = audit_document(_gdoc(measure={"mode": "constant_product", "q": 0.0}, m=3))
    add("constant product q=0 is sure safety",
        m2["measure"]["mu_E"] == 1.0 and m2["measure"]["mu_W_m"] == 0.0 and
        not m2["measure"]["sum_q_diverges"])
    m3 = audit_document(_gdoc(measure={"mode": "constant_product", "q": 1.0}, m=1))
    add("constant product q=1 kills F_m", m3["measure"]["mu_F_m"] == 0.0 and m3["measure"]["mu_W_m"] == 0.0)
    m4 = audit_document(_gdoc(
        measure={"mode": "level_list", "q_levels": [0.1, 0.2], "q_tail": 0.0}, m=1))
    add("level list convergent sum keeps positive E mass",
        abs(m4["measure"]["mu_F_m"] - 0.9) < 1e-12 and
        abs(m4["measure"]["mu_E"] - 0.72) < 1e-12 and
        abs(m4["measure"]["mu_W_m"] - 0.18) < 1e-12 and
        m4["measure"]["borel_cantelli_branch"] == "mu_E_positive")
    m5 = audit_document(_gdoc(
        measure={"mode": "level_list", "q_levels": [0.1, 0.2], "q_tail": 0.1}, m=2))
    add("level list divergent tail gives zero E mass",
        abs(m5["measure"]["mu_F_m"] - 0.72) < 1e-12 and
        m5["measure"]["mu_E"] == 0.0 and
        abs(m5["measure"]["mu_W_m"] - 0.72) < 1e-12 and
        m5["measure"]["borel_cantelli_branch"] == "mu_E_zero")

    markov = audit_document(_gdoc(
        vertices=["a", "d"], start="a", edges=[["a", "a"], ["a", "d"], ["d", "a"], ["d", "d"]],
        defects=["d"], m=2,
        measure={"mode": "markov", "transition": [[0.5, 0.5], [0.5, 0.5]], "initial": [1.0, 0.0]}))
    add("2-state Markov mu(F_2)=1/4",
        abs(markov["measure"]["mu_F_m"] - 0.25) < 1e-12 and
        markov["measure"]["mu_E"] == 0.0 and markov["measure"]["irreducible"])
    add("2-state Markov expected hitting time 2",
        abs(markov["measure"]["expected_hitting_time"] - 2.0) < 1e-12 and
        markov["measure"]["expected_hitting_time_exact"] == "2")
    add("2-state Markov spectral radius below 1",
        markov["measure"]["spectral_radius_lt_1"] and
        abs(markov["measure"]["spectral_radius_approx"] - 0.5) < 1e-9)

    markov_det = audit_document(_gdoc(
        vertices=["a", "d"], start="a", edges=[["a", "d"], ["d", "a"]],
        defects=["d"], m=1,
        measure={"mode": "markov", "transition": [[0.0, 1.0], [1.0, 0.0]], "initial": [1.0, 0.0]}))
    add("deterministic alternating chain: mu(F_1)=0, E[tau]=1",
        markov_det["measure"]["mu_F_m"] == 0.0 and
        abs(markov_det["measure"]["expected_hitting_time"] - 1.0) < 1e-12)

    nonirr = audit_document(_gdoc(
        vertices=["a", "d"], start="a", edges=[["a", "a"], ["d", "d"]],
        defects=["d"], m=1,
        measure={"mode": "markov", "transition": [[1.0, 0.0], [0.0, 1.0]], "initial": [1.0, 0.0]}))
    add("reducible Markov marked not applicable",
        nonirr["measure"]["irreducible"] is False and
        nonirr["measure"]["theorem_applicable"] is False)
    add("graph with unreachable defect still pruned", nonirr["graph"]["pruned_from_start"])

    bad = [n for n, ok in cases if not ok]
    for n, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", n))
    print("TAIL_VIOLATION SELFTEST %s %d/%d" % (
        "OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def _expect_reject(name, fn, cases):
    try:
        fn()
    except TailError:
        cases.append((name, True))
        return
    cases.append((name, False))


def run_poison():
    cases = []
    _expect_reject("wrong schema rejected",
                   lambda: audit_document({**_gdoc(), "schema": "x"}), cases)
    _expect_reject("empty vertices rejected",
                   lambda: audit_document({**_gdoc(), "vertices": [], "start": "q0", "edges": [], "defects": ["d"]}), cases)
    _expect_reject("duplicate vertex rejected",
                   lambda: audit_document(_gdoc(vertices=["q0", "q0", "d"])), cases)
    _expect_reject("unknown edge endpoint rejected",
                   lambda: audit_document(_gdoc(edges=[["q0", "zzz"]])), cases)
    _expect_reject("empty defects rejected",
                   lambda: audit_document(_gdoc(defects=[])), cases)
    _expect_reject("defect outside vertices rejected",
                   lambda: audit_document(_gdoc(defects=["zzz"])), cases)
    _expect_reject("negative m rejected",
                   lambda: audit_document(_gdoc(m=-1)), cases)
    _expect_reject("probability above one rejected",
                   lambda: audit_document(_gdoc(measure={"mode": "constant_product", "q": 1.2})), cases)
    _expect_reject("negative probability rejected",
                   lambda: audit_document(_gdoc(measure={"mode": "constant_product", "q": -0.1})), cases)
    _expect_reject("unknown measure mode rejected",
                   lambda: audit_document(_gdoc(measure={"mode": "nope"})), cases)
    _expect_reject("Markov row sum mismatch rejected",
                   lambda: audit_document(_gdoc(
                       measure={"mode": "markov", "transition": [[0.5, 0.4], [0.5, 0.5]], "initial": [1.0, 0.0]})), cases)
    _expect_reject("Markov initial sum mismatch rejected",
                   lambda: audit_document(_gdoc(
                       measure={"mode": "markov", "transition": [[0.5, 0.5], [0.5, 0.5]], "initial": [0.5, 0.0]})), cases)
    _expect_reject("level list negative probability rejected",
                   lambda: audit_document(_gdoc(
                       measure={"mode": "level_list", "q_levels": [-0.1], "q_tail": 0.0})), cases)

    # Non-pruned graph: reachable sink without outgoing edge.
    nonpruned = audit_document(_gdoc(
        vertices=["q0", "q1", "d"], start="q0", edges=[["q0", "q1"], ["q1", "d"]], defects=["d"], m=0))
    cases.append(("non-pruned sink reported false",
                  nonpruned["graph"]["pruned_from_start"] is False and
                  nonpruned["graph"]["theorem_applicable"] is False and
                  nonpruned["graph"]["branch"] == "premise_failed"))

    # Negative mass sanity: m smaller than list still nonnegative.
    mm = audit_document(_gdoc(
        measure={"mode": "level_list", "q_levels": [0.9, 0.9], "q_tail": 0.0}, m=0))
    cases.append(("level list m=0 gives W=1-E", abs(mm["measure"]["mu_W_m"] - 0.99) < 1e-12))

    bad = [n for n, ok in cases if not ok]
    for n, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", n))
    print("TAIL_VIOLATION POISON %s %d/%d" % (
        "OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", help="path to aml-tail-violation/v1 JSON")
    ap.add_argument("--require-ok", action="store_true",
                    help="exit nonzero unless graph and measure premises pass")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--poison", action="store_true")
    args = ap.parse_args(argv)
    rc = 0
    if args.selftest:
        rc = max(rc, run_selftest())
    if args.poison:
        rc = max(rc, run_poison())
    if args.input:
        try:
            doc = json.loads(Path(args.input).read_text(encoding="utf-8"))
            report = audit_document(doc)
        except (OSError, ValueError) as exc:
            print("TAIL_VIOLATION ERROR: %s" % exc, file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
        else:
            g = report["summary"]
            print("TAIL_VIOLATION %s branch=%s interior_W=%s interior_E=%s E_nowhere_dense=%s" % (
                report["model_id"] or "-", g["branch"],
                g["interior_W_m_nonempty"], g["interior_E_nonempty"], g["E_nowhere_dense"]))
        if args.require_ok:
            ok = report["graph"]["theorem_applicable"]
            if report["measure"] is not None and report["measure"]["mode"] == "markov":
                ok = ok and report["measure"]["theorem_applicable"]
            if not ok:
                print("TAIL_VIOLATION REQUIRE_OK FAILED", file=sys.stderr)
                return 1
        return rc
    if not (args.selftest or args.poison):
        ap.error("provide --input or --selftest/--poison")
    return rc


if __name__ == "__main__":
    sys.exit(main())
