#!/usr/bin/env python3
"""Finite multi-writer merge-poset checker (advisory, read-only).

Input JSON (`aml-merge-poset/v1`):

  {
    "schema": "aml-merge-poset/v1",
    "writers": ["w1", "w2"],
    "events": [
      {"id": "w1-1", "writer": "w1", "seq": 1, "key": "slot/a", "deps": []},
      {"id": "w2-1", "writer": "w2", "seq": 1, "key": "slot/a", "deps": ["w1-1"]}
    ]
  }

Local writer chains are formed from consecutive `seq` values.  `deps` adds
cross-writer dependency edges (dependency -> event).  The checker reports:

  * whether the event poset is acyclic (a global linearization exists);
  * the lexicographically smallest topological merge (canonical order);
  * the consistent-cut lattice as local prefix vectors (when small enough to
    enumerate exactly);
  * conflict freedom: same-key events are pairwise comparable, and the first
    conflict witness in the canonical order;
  * the active version per key for a conflict-free poset;
  * the number of linearizations (exact for small inputs).

This tool is advisory and does not mutate any repository file when evaluating
an input.  It has no scoring or external side effects.

Run:
  python tools/merge_poset_check.py --input design.json --json
  python tools/merge_poset_check.py --selftest
  python tools/merge_poset_check.py --poison
"""

from __future__ import annotations

import argparse
import heapq
import json
import sys
from functools import lru_cache
from pathlib import Path

INPUT_SCHEMA = "aml-merge-poset/v1"
REPORT_SCHEMA = "aml-merge-poset-report/v1"
MAX_EXACT_EVENTS = 18


class MergePosetError(ValueError):
    """Malformed merge-poset input (fail closed)."""


def _nonempty_str(value, where):
    if not isinstance(value, str) or not value.strip():
        raise MergePosetError("%s must be a non-empty string" % where)
    return value.strip()


def validate_document(doc):
    """Validate and normalize a merge-poset document."""
    if not isinstance(doc, dict):
        raise MergePosetError("document must be an object")
    if doc.get("schema") != INPUT_SCHEMA:
        raise MergePosetError("schema must be %s" % INPUT_SCHEMA)
    raw_events = doc.get("events")
    if not isinstance(raw_events, list) or not raw_events:
        raise MergePosetError("events must be a non-empty list")

    events = []
    seen_ids = set()
    for i, item in enumerate(raw_events):
        where = "events[%d]" % i
        if not isinstance(item, dict):
            raise MergePosetError("%s must be an object" % where)
        eid = _nonempty_str(item.get("id"), where + ".id")
        if eid in seen_ids:
            raise MergePosetError("duplicate event id: %s" % eid)
        seen_ids.add(eid)
        writer = _nonempty_str(item.get("writer"), where + ".writer")
        seq = item.get("seq")
        if isinstance(seq, bool) or not isinstance(seq, int) or seq < 1:
            raise MergePosetError("%s.seq must be a positive integer" % where)
        key = _nonempty_str(item.get("key"), where + ".key")
        deps = item.get("deps", [])
        if not isinstance(deps, list) or not all(isinstance(d, str) and d.strip() for d in deps):
            raise MergePosetError("%s.deps must be a list of non-empty strings" % where)
        events.append({
            "id": eid,
            "writer": writer,
            "seq": seq,
            "key": key,
            "deps": sorted(set(d.strip() for d in deps)),
        })

    explicit_writers = doc.get("writers")
    derived_writers = sorted(set(e["writer"] for e in events))
    if explicit_writers is not None:
        if not isinstance(explicit_writers, list) or not explicit_writers:
            raise MergePosetError("writers must be a non-empty list when provided")
        if not all(isinstance(w, str) and w.strip() for w in explicit_writers):
            raise MergePosetError("writers must contain non-empty strings")
        explicit_norm = sorted(set(w.strip() for w in explicit_writers))
        if len(explicit_norm) != len(explicit_writers):
            raise MergePosetError("writers must be unique")
        if explicit_norm != derived_writers:
            raise MergePosetError("writers list must match event writers exactly")
        writers = explicit_norm
    else:
        writers = derived_writers

    by_id = {e["id"]: e for e in events}
    for e in events:
        for dep in e["deps"]:
            if dep not in by_id:
                raise MergePosetError("event %s depends on unknown event %s" % (e["id"], dep))
            if dep == e["id"]:
                raise MergePosetError("event %s depends on itself" % e["id"])

    for writer in writers:
        chain = sorted((e for e in events if e["writer"] == writer), key=lambda x: x["seq"])
        seqs = [e["seq"] for e in chain]
        if seqs != list(range(1, len(chain) + 1)):
            raise MergePosetError("writer %s seq values must be 1..%d" % (writer, len(chain)))

    return writers, events, by_id


def _cycle_nodes(nodes, adjacency):
    """Tarjan SCCs: return sorted nodes participating in a directed cycle."""
    index = {}
    low = {}
    stack = []
    on_stack = set()
    counter = [0]
    cyclic = set()

    def visit(v):
        index[v] = low[v] = counter[0]
        counter[0] += 1
        stack.append(v)
        on_stack.add(v)
        for w in sorted(adjacency.get(v, ())):
            if w not in nodes:
                continue
            if w not in index:
                visit(w)
                low[v] = min(low[v], low[w])
            elif w in on_stack:
                low[v] = min(low[v], index[w])
        if low[v] == index[v]:
            comp = []
            while True:
                w = stack.pop()
                on_stack.remove(w)
                comp.append(w)
                if w == v:
                    break
            if len(comp) > 1 or (len(comp) == 1 and v in adjacency.get(v, ())):
                cyclic.update(comp)

    for node in sorted(nodes):
        if node not in index:
            visit(node)
    return sorted(cyclic)


def _canonical_topological_order(events, adjacency, indegree):
    """Lexicographically smallest topological order by event id."""
    ready = [e["id"] for e in events if indegree[e["id"]] == 0]
    heapq.heapify(ready)
    order = []
    indeg = dict(indegree)
    while ready:
        node = heapq.heappop(ready)
        order.append(node)
        for nxt in sorted(adjacency[node]):
            indeg[nxt] -= 1
            if indeg[nxt] == 0:
                heapq.heappush(ready, nxt)
    return order


def evaluate(doc):
    """Evaluate a merge-poset document and return a plain report dict."""
    writers, events, by_id = validate_document(doc)
    event_ids = [e["id"] for e in events]
    nodes = set(event_ids)

    adjacency = {eid: set() for eid in nodes}
    indegree = {eid: 0 for eid in nodes}

    def add_edge(src, dst):
        if dst not in adjacency[src]:
            adjacency[src].add(dst)
            indegree[dst] += 1

    for writer in writers:
        chain = sorted((e for e in events if e["writer"] == writer), key=lambda x: x["seq"])
        for prev, cur in zip(chain, chain[1:]):
            add_edge(prev["id"], cur["id"])
    for e in events:
        for dep in e["deps"]:
            add_edge(dep, e["id"])

    cyclic = _cycle_nodes(nodes, adjacency)
    if cyclic:
        return {
            "schema": REPORT_SCHEMA,
            "status": "cycle_rejected",
            "mergeable": False,
            "acyclic": False,
            "cycle_nodes": cyclic,
            "canonical_order": [],
            "writers": writers,
            "consistent_cut_count": None,
            "consistent_cut_vectors": None,
            "cut_enumeration_exact": False,
            "linearization_count": 0,
            "conflict_free": None,
            "same_key_pairwise_comparable": None,
            "conflicts_count": None,
            "conflicts": [],
            "first_conflict": None,
            "active_rows": None,
            "active_rows_linearization_independent": None,
        }

    order = _canonical_topological_order(events, adjacency, indegree)
    if len(order) != len(events):
        raise MergePosetError("internal error: acyclic graph did not topologically sort")

    pos = {eid: i + 1 for i, eid in enumerate(order)}

    # Descendant bitsets over canonical-order indices.
    idx_of = {eid: i for i, eid in enumerate(order)}
    descendants = {eid: 0 for eid in order}
    for eid in reversed(order):
        bits = 0
        for nxt in adjacency[eid]:
            bits |= (1 << idx_of[nxt]) | descendants[nxt]
        descendants[eid] = bits

    def comparable(a, b):
        return bool((descendants[a] >> idx_of[b]) & 1) or bool((descendants[b] >> idx_of[a]) & 1)

    # Same-key conflict pairs.
    by_key = {}
    for e in events:
        by_key.setdefault(e["key"], []).append(e["id"])
    conflicts = []
    for key in sorted(by_key):
        ids = sorted(by_key[key])
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                if not comparable(ids[i], ids[j]):
                    conflicts.append({"key": key, "a": ids[i], "b": ids[j]})
    conflicts.sort(key=lambda c: (c["key"], c["a"], c["b"]))
    conflict_free = len(conflicts) == 0

    first_conflict = None
    if conflicts:
        best = None
        for c in conflicts:
            position = max(pos[c["a"]], pos[c["b"]])
            key = (position, c["key"], c["a"], c["b"])
            if best is None or key < best[0]:
                best = (key, {"position": position, "key": c["key"], "witness": [c["a"], c["b"]]})
        first_conflict = best[1]

    active_rows = None
    if conflict_free:
        active_rows = {}
        for key in sorted(by_key):
            ids = by_key[key]
            winner = None
            for candidate in ids:
                if not any(candidate != other and comparable(candidate, other) and pos[candidate] < pos[other]
                           for other in ids):
                    winner = candidate
                    break
            if winner is None:
                raise MergePosetError("internal error: conflict-free key has no maximal event")
            active_rows[key] = winner

    # Exact ideal (consistent cut) enumeration and linearization count for small inputs.
    exact_ok = len(order) <= MAX_EXACT_EVENTS
    cut_vectors = None
    cut_count = None
    linearization_count = None
    if exact_ok:
        idx = {eid: i for i, eid in enumerate(order)}
        full = (1 << len(order)) - 1
        pred_mask = {eid: 0 for eid in order}
        for eid in order:
            # Every direct predecessor in the DAG must already be in the ideal.
            for src in order:
                if eid in adjacency[src]:
                    pred_mask[eid] |= 1 << idx[src]

        cuts = set()

        def walk(mask):
            if mask in cuts:
                return
            cuts.add(mask)
            for eid in order:
                bit = 1 << idx[eid]
                if mask & bit:
                    continue
                if pred_mask[eid] & ~mask:
                    continue
                walk(mask | bit)

        walk(0)
        cut_count = len(cuts)
        writer_pos = {w: [] for w in writers}
        for e in events:
            writer_pos[e["writer"]].append((e["id"], e["seq"]))
        vectors = []
        for mask in cuts:
            vec = []
            for w in writers:
                k = 0
                for eid, seq in sorted(writer_pos[w], key=lambda x: x[1]):
                    if mask & (1 << idx[eid]):
                        k += 1
                    else:
                        break
                vec.append(k)
            vectors.append(tuple(vec))
        # Unique local prefix vectors must match the number of cuts.
        if len(set(vectors)) != len(cuts):
            raise MergePosetError("internal error: consistent cuts did not have unique prefix vectors")
        cut_vectors = [list(v) for v in sorted(set(vectors))]

        @lru_cache(maxsize=None)
        def count_orders(mask):
            if mask == full:
                return 1
            total = 0
            for eid in order:
                bit = 1 << idx[eid]
                if mask & bit:
                    continue
                if pred_mask[eid] & ~mask:
                    continue
                total += count_orders(mask | bit)
            return total

        linearization_count = count_orders(0)

    return {
        "schema": REPORT_SCHEMA,
        "status": "conflict_free" if conflict_free else "conflict_detected",
        "mergeable": True,
        "acyclic": True,
        "cycle_nodes": [],
        "canonical_order": order,
        "writers": writers,
        "consistent_cut_count": cut_count,
        "consistent_cut_vectors": cut_vectors,
        "cut_enumeration_exact": exact_ok,
        "linearization_count": linearization_count,
        "conflict_free": conflict_free,
        "same_key_pairwise_comparable": conflict_free,
        "conflicts_count": len(conflicts),
        "conflicts": conflicts[:50],
        "conflicts_truncated": len(conflicts) > 50,
        "first_conflict": first_conflict,
        "active_rows": active_rows,
        "active_rows_linearization_independent": conflict_free,
    }


def run_selftest():
    cases = []

    def add(name, ok):
        cases.append((name, bool(ok)))

    # 1. Conflict-free cross-writer ordering of the same key.
    doc = {
        "schema": INPUT_SCHEMA,
        "writers": ["w1", "w2"],
        "events": [
            {"id": "w1-1", "writer": "w1", "seq": 1, "key": "slot/a"},
            {"id": "w2-1", "writer": "w2", "seq": 1, "key": "slot/a", "deps": ["w1-1"]},
            {"id": "w2-2", "writer": "w2", "seq": 2, "key": "slot/b"},
        ],
    }
    r = evaluate(doc)
    add("ordered same-key is conflict-free", r["conflict_free"] is True and r["mergeable"])
    add("canonical order is lexicographic topo order", r["canonical_order"] == ["w1-1", "w2-1", "w2-2"])
    add("active row selects maximal same-key event", r["active_rows"] == {"slot/a": "w2-1", "slot/b": "w2-2"})
    add("consistent cuts use prefix vectors", r["consistent_cut_count"] == 4 and r["consistent_cut_vectors"] is not None)
    add("linearization count for a chain of 3 is 1", r["linearization_count"] == 1)

    # 2. Same-key concurrent events: conflict + witness.
    doc = {
        "schema": INPUT_SCHEMA,
        "events": [
            {"id": "a1", "writer": "a", "seq": 1, "key": "k"},
            {"id": "b1", "writer": "b", "seq": 1, "key": "k"},
        ],
    }
    r = evaluate(doc)
    add("concurrent same-key conflict detected", r["conflict_free"] is False and r["status"] == "conflict_detected")
    add("first conflict witness is recorded", r["first_conflict"] == {"position": 2, "key": "k", "witness": ["a1", "b1"]})
    add("conflicted poset has no single active row", r["active_rows"] is None)
    add("two independent events have two cuts and two linearizations", r["consistent_cut_count"] == 4 and r["linearization_count"] == 2)

    # 3. Two local chains: cuts form a product grid, linearizations are multinomial.
    doc = {
        "schema": INPUT_SCHEMA,
        "writers": ["w1", "w2"],
        "events": [
            {"id": "w1-1", "writer": "w1", "seq": 1, "key": "a1"},
            {"id": "w1-2", "writer": "w1", "seq": 2, "key": "a2"},
            {"id": "w2-1", "writer": "w2", "seq": 1, "key": "b1"},
            {"id": "w2-2", "writer": "w2", "seq": 2, "key": "b2"},
        ],
    }
    r = evaluate(doc)
    add("two independent chains give 9 consistent cuts", r["consistent_cut_count"] == 9)
    add("two independent chains give C(4,2)=6 linearizations", r["linearization_count"] == 6)
    add("two independent chains are conflict-free", r["conflict_free"] is True)

    # 4. Cross-writer dependency reduces cuts and linearizations.
    doc = {
        "schema": INPUT_SCHEMA,
        "events": [
            {"id": "w1-1", "writer": "w1", "seq": 1, "key": "a1"},
            {"id": "w1-2", "writer": "w1", "seq": 2, "key": "a2"},
            {"id": "w2-1", "writer": "w2", "seq": 1, "key": "b1", "deps": ["w1-1"]},
            {"id": "w2-2", "writer": "w2", "seq": 2, "key": "b2"},
        ],
    }
    r = evaluate(doc)
    add("cross-writer dependency gives 7 consistent cuts", r["consistent_cut_count"] == 7)
    add("cross-writer dependency gives 3 linearizations", r["linearization_count"] == 3)

    # 5. Cycle is rejected, not treated as a linearization.
    doc = {
        "schema": INPUT_SCHEMA,
        "events": [
            {"id": "w1-1", "writer": "w1", "seq": 1, "key": "x", "deps": ["w2-1"]},
            {"id": "w2-1", "writer": "w2", "seq": 1, "key": "y", "deps": ["w1-1"]},
        ],
    }
    r = evaluate(doc)
    add("cycle rejected as non-mergeable", r["mergeable"] is False and r["cycle_nodes"] == ["w1-1", "w2-1"])
    add("cycle has no canonical order", r["canonical_order"] == [] and r["status"] == "cycle_rejected")

    bad = []
    for name, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", name))
        if not ok:
            bad.append(name)
    print("MERGE_POSET SELFTEST %s %d/%d" % ("OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def _expect_error(fn, *args):
    try:
        fn(*args)
    except MergePosetError:
        return True
    return False


def run_poison():
    cases = []
    cases.append(("wrong schema rejected", _expect_error(evaluate, {"schema": "x", "events": []})))
    cases.append(("empty events rejected", _expect_error(evaluate, {"schema": INPUT_SCHEMA, "events": []})))
    cases.append(("duplicate event id rejected", _expect_error(evaluate, {
        "schema": INPUT_SCHEMA,
        "events": [
            {"id": "x", "writer": "w", "seq": 1, "key": "k"},
            {"id": "x", "writer": "w", "seq": 2, "key": "k2"},
        ],
    })))
    cases.append(("sequence gap rejected", _expect_error(evaluate, {
        "schema": INPUT_SCHEMA,
        "events": [
            {"id": "a", "writer": "w", "seq": 1, "key": "k"},
            {"id": "b", "writer": "w", "seq": 3, "key": "k2"},
        ],
    })))
    cases.append(("unknown dependency rejected", _expect_error(evaluate, {
        "schema": INPUT_SCHEMA,
        "events": [{"id": "a", "writer": "w", "seq": 1, "key": "k", "deps": ["missing"]}],
    })))
    cases.append(("self dependency rejected", _expect_error(evaluate, {
        "schema": INPUT_SCHEMA,
        "events": [{"id": "a", "writer": "w", "seq": 1, "key": "k", "deps": ["a"]}],
    })))
    cases.append(("cycle never silently becomes mergeable", (
        evaluate({
            "schema": INPUT_SCHEMA,
            "events": [
                {"id": "a", "writer": "w1", "seq": 1, "key": "k", "deps": ["b"]},
                {"id": "b", "writer": "w2", "seq": 1, "key": "k", "deps": ["a"]},
            ],
        })["mergeable"] is False)))
    cases.append(("incomparable same-key never declared conflict-free", (
        evaluate({
            "schema": INPUT_SCHEMA,
            "events": [
                {"id": "a", "writer": "w1", "seq": 1, "key": "k"},
                {"id": "b", "writer": "w2", "seq": 1, "key": "k"},
            ],
        })["conflict_free"] is False)))

    bad = []
    for name, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", name))
        if not ok:
            bad.append(name)
    print("MERGE_POSET POISON %s %d/%d" % ("OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", help="path to aml-merge-poset/v1 JSON")
    ap.add_argument("--json", action="store_true", help="print JSON report")
    ap.add_argument("--strict", action="store_true", help="exit 1 when not mergeable or not conflict-free")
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
            report = evaluate(doc)
        except (OSError, ValueError) as exc:
            print("MERGE_POSET ERROR: %s" % exc, file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
        else:
            print("MERGE_POSET status=%s acyclic=%s conflict_free=%s order=%d cuts=%s linearizations=%s" % (
                report["status"], report["acyclic"], report["conflict_free"],
                len(report["canonical_order"]), report["consistent_cut_count"],
                report["linearization_count"]))
        if args.strict and (not report["mergeable"] or not report["conflict_free"]):
            return 1
        return 0
    if not (args.selftest or args.poison):
        ap.error("provide --input, --selftest, or --poison")
    return rc


if __name__ == "__main__":
    sys.exit(main())
