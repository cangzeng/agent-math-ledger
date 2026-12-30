#!/usr/bin/env python3
"""Advisory batch merge-order checker (PR-B).

This tool is deliberately advisory: it has no CI step and exits non-zero only
for invalid input or failed self-tests.  It does not touch GitHub, branches,
rows, tasks, feed, credit, or the leaderboard.

Input JSON (`aml-batch-merge-queue/v1`):

  {
    "schema": "aml-batch-merge-queue/v1",
    "candidates": [
      {
        "id": "pr-101",
        "mergeable": true,
        "depends_on": ["pr-100"],
        "blocked_by": [],
        "touches": ["docs/a.md"]
      }
    ]
  }

`depends_on` names candidates that must merge first.  A dependency on a
candidate outside the batch is reported as missing (blocked), not guessed.
`blocked_by` entries are external blockers; the candidate is deferred.
`mergeable: false` defers the candidate.  Dependency cycles are deadlocks.
`touches` is descriptive only; the tool does not pretend to simulate git.

Output JSON (`aml-batch-merge-report/v1`) includes the fields required by the
2026-12-31 plan: deadlock_subset, safe_order, batch_gain, candidate_count,
batch_gain_ge_candidate_count, exact_vs_coverage_delta, step_results,
recommendation.  `coverage_count` is the number of candidates marked
mergeable; `exact_vs_coverage_delta = len(safe_order) - coverage_count`.

Run:
  python tools/batch_merge_order_check.py --input queue.json [--json]
  python tools/batch_merge_order_check.py --selftest
  python tools/batch_merge_order_check.py --poison
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

INPUT_SCHEMA = "aml-batch-merge-queue/v1"
REPORT_SCHEMA = "aml-batch-merge-report/v1"


class QueueError(ValueError):
    """Malformed batch queue input (fail closed)."""


def _as_bool(value, where):
    if not isinstance(value, bool):
        raise QueueError("%s must be a boolean" % where)
    return value


def validate_queue(doc):
    """Validate and normalize a queue document. Raises QueueError on bad shape."""
    if not isinstance(doc, dict):
        raise QueueError("queue document must be an object")
    if doc.get("schema") != INPUT_SCHEMA:
        raise QueueError("schema must be %s" % INPUT_SCHEMA)
    raw = doc.get("candidates")
    if not isinstance(raw, list):
        raise QueueError("candidates must be a list")
    seen = set()
    out = []
    for i, item in enumerate(raw):
        where = "candidates[%d]" % i
        if not isinstance(item, dict):
            raise QueueError("%s must be an object" % where)
        cid = item.get("id")
        if not isinstance(cid, str) or not cid.strip():
            raise QueueError("%s.id must be a non-empty string" % where)
        cid = cid.strip()
        if cid in seen:
            raise QueueError("duplicate candidate id: %s" % cid)
        seen.add(cid)
        mergeable = item.get("mergeable", True)
        _as_bool(mergeable, where + ".mergeable")
        deps = item.get("depends_on", [])
        blockers = item.get("blocked_by", [])
        touches = item.get("touches", [])
        if not isinstance(deps, list) or not all(isinstance(d, str) and d.strip() for d in deps):
            raise QueueError("%s.depends_on must be a list of non-empty strings" % where)
        if not isinstance(blockers, list) or not all(isinstance(b, str) and b.strip() for b in blockers):
            raise QueueError("%s.blocked_by must be a list of non-empty strings" % where)
        if not isinstance(touches, list) or not all(isinstance(t, str) and t.strip() for t in touches):
            raise QueueError("%s.touches must be a list of non-empty strings" % where)
        out.append({
            "id": cid,
            "mergeable": mergeable,
            "depends_on": sorted(set(d.strip() for d in deps)),
            "blocked_by": sorted(set(b.strip() for b in blockers)),
            "touches": sorted(set(t.strip() for t in touches)),
        })
    return out


def _cyclic_nodes(nodes, edges):
    """Return sorted ids for nodes that belong to a directed cycle (Tarjan)."""
    index = {}
    low = {}
    stack = []
    on_stack = set()
    counter = [0]
    result = set()

    def strongconnect(v):
        index[v] = low[v] = counter[0]
        counter[0] += 1
        stack.append(v)
        on_stack.add(v)
        for w in sorted(edges.get(v, ())):
            if w not in nodes:
                continue
            if w not in index:
                strongconnect(w)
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
            if len(comp) > 1 or (len(comp) == 1 and v in edges.get(v, ())):
                result.update(comp)

    for v in sorted(nodes):
        if v not in index:
            strongconnect(v)
    return sorted(result)


def evaluate(doc):
    """Evaluate a batch queue document and return a plain report dict."""
    candidates = validate_queue(doc)
    by_id = {c["id"]: c for c in candidates}
    all_ids = set(by_id)

    # Edges are dependency -> dependent, restricted to candidates in the batch.
    dependents = {cid: set() for cid in by_id}
    missing = {}
    for c in candidates:
        cid = c["id"]
        for dep in c["depends_on"]:
            if dep in by_id:
                dependents[dep].add(cid)
            else:
                missing.setdefault(cid, []).append(dep)

    cyclic = _cyclic_nodes(all_ids, {cid: set(by_id[cid]["depends_on"]) & all_ids
                                     for cid in all_ids})

    # A candidate is immediately blocked if dirty, externally blocked, missing a
    # dependency, or in a cycle.
    step_results = []
    blocked = {}
    for c in candidates:
        cid = c["id"]
        reasons = []
        action = "pending"
        if not c["mergeable"]:
            reasons.append("not mergeable")
        if c["blocked_by"]:
            reasons.append("external blocker: %s" % ",".join(c["blocked_by"]))
        if missing.get(cid):
            reasons.append("missing dependency: %s" % ",".join(sorted(missing[cid])))
        if cid in cyclic:
            reasons.append("dependency deadlock")
        if reasons:
            blocked[cid] = reasons
            if cid in cyclic:
                action = "hold_deadlock"
            elif not c["mergeable"] or c["blocked_by"]:
                action = "defer_blocked"
            else:
                action = "defer_dependency"
            step_results.append({
                "id": cid,
                "action": action,
                "mergeable": c["mergeable"],
                "depends_on": c["depends_on"],
                "blocked_by": c["blocked_by"],
                "reason": "; ".join(reasons),
            })

    # Propagate blocked dependencies until fixed point: a candidate whose
    # prerequisite cannot merge cannot merge either.
    changed = True
    while changed:
        changed = False
        for c in candidates:
            cid = c["id"]
            if cid in blocked:
                continue
            bad_deps = [d for d in c["depends_on"] if d not in by_id or d in blocked]
            if bad_deps:
                blocked[cid] = ["dependency not mergeable: %s" % ",".join(sorted(bad_deps))]
                step_results.append({
                    "id": cid,
                    "action": "defer_dependency",
                    "mergeable": c["mergeable"],
                    "depends_on": c["depends_on"],
                    "blocked_by": c["blocked_by"],
                    "reason": "; ".join(blocked[cid]),
                })
                changed = True

    # Kahn topological order over remaining (not directly or transitively blocked) candidates.
    remaining = {cid for cid in by_id if cid not in blocked}
    indegree = {}
    for cid in remaining:
        indegree[cid] = len(set(by_id[cid]["depends_on"]) & remaining)
    ready = sorted(cid for cid in remaining if indegree[cid] == 0)
    safe_order = []
    while ready:
        cid = ready.pop(0)
        safe_order.append(cid)
        step_results.append({
            "id": cid,
            "action": "merge",
            "mergeable": by_id[cid]["mergeable"],
            "depends_on": by_id[cid]["depends_on"],
            "blocked_by": by_id[cid]["blocked_by"],
            "reason": "dependencies satisfied",
        })
        for nxt in sorted(dependents[cid]):
            if nxt not in remaining:
                continue
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                ready.append(nxt)
        ready.sort()

    # Anything left in `remaining` not emitted (should be empty after direct
    # cycle blocking, but keep fail-closed if a dependency became blocked).
    for cid in sorted(remaining - set(safe_order)):
        blocked[cid] = ["dependency is not mergeable"]
        step_results.append({
            "id": cid,
            "action": "defer_dependency",
            "mergeable": by_id[cid]["mergeable"],
            "depends_on": by_id[cid]["depends_on"],
            "blocked_by": by_id[cid]["blocked_by"],
            "reason": "dependency is not mergeable",
        })

    # Preserve input order in step_results, one row per candidate.
    order_index = {c["id"]: i for i, c in enumerate(candidates)}
    step_results.sort(key=lambda s: order_index[s["id"]])

    candidate_count = len(candidates)
    batch_gain = len(safe_order)
    coverage_count = sum(1 for c in candidates if c["mergeable"])
    deadlock_subset = cyclic

    if candidate_count == 0:
        recommendation = "no_candidates"
    elif deadlock_subset:
        recommendation = "hold_deadlock"
    elif batch_gain == candidate_count:
        recommendation = "merge_in_safe_order"
    else:
        recommendation = "defer_blocked"

    return {
        "schema": REPORT_SCHEMA,
        "advisory": True,
        "candidate_count": candidate_count,
        "safe_order": safe_order,
        "deadlock_subset": deadlock_subset,
        "batch_gain": batch_gain,
        "batch_gain_ge_candidate_count": batch_gain >= candidate_count,
        "coverage_count": coverage_count,
        "exact_vs_coverage_delta": batch_gain - coverage_count,
        "step_results": step_results,
        "recommendation": recommendation,
        "notes": [
            "Advisory only; no branch, risk score, credit, or leaderboard is changed.",
            "touches is descriptive and is not a git conflict simulation.",
            "A dependency outside the batch is reported missing, never assumed.",
        ],
    }


def _selftest():
    cases = []

    def add(name, ok):
        cases.append((name, bool(ok)))

    # 1. linear safe order
    q = {"schema": INPUT_SCHEMA, "candidates": [
        {"id": "C", "depends_on": ["B"]},
        {"id": "A"},
        {"id": "B", "depends_on": ["A"]},
    ]}
    r = evaluate(q)
    add("linear chain safe order A,B,C", r["safe_order"] == ["A", "B", "C"])
    add("linear chain batch_gain == 3", r["batch_gain"] == 3 and r["batch_gain_ge_candidate_count"])
    add("linear chain recommendation", r["recommendation"] == "merge_in_safe_order")

    # 2. two-node deadlock, one independent safe candidate
    q = {"schema": INPUT_SCHEMA, "candidates": [
        {"id": "A", "depends_on": ["B"]},
        {"id": "B", "depends_on": ["A"]},
        {"id": "C"},
    ]}
    r = evaluate(q)
    add("cycle detected as deadlock_subset A,B", r["deadlock_subset"] == ["A", "B"])
    add("independent C remains safe", r["safe_order"] == ["C"])
    add("deadlock recommendation hold_deadlock", r["recommendation"] == "hold_deadlock")
    add("deadlock lowers batch_gain below candidates", r["batch_gain"] < r["candidate_count"])

    # 3. self-cycle is deadlock
    q = {"schema": INPUT_SCHEMA, "candidates": [{"id": "A", "depends_on": ["A"]}]}
    r = evaluate(q)
    add("self dependency deadlock", r["deadlock_subset"] == ["A"] and not r["safe_order"])

    # 4. missing dependency and dirty PR are deferred, dependents follow
    q = {"schema": INPUT_SCHEMA, "candidates": [
        {"id": "A", "depends_on": ["EXTERNAL"]},
        {"id": "B", "depends_on": ["A"]},
        {"id": "C", "mergeable": False},
        {"id": "D"},
    ]}
    r = evaluate(q)
    acts = {s["id"]: s["action"] for s in r["step_results"]}
    add("missing dependency deferred", acts["A"] == "defer_dependency")
    add("dependent of deferred deferred", acts["B"] == "defer_dependency")
    add("unmergeable deferred", acts["C"] == "defer_blocked")
    add("safe D still merges", r["safe_order"] == ["D"])
    add("delta compares exact vs mergeable coverage", r["coverage_count"] == 3 and r["exact_vs_coverage_delta"] == -2)

    # 5. deterministic tie-breaking / external blocker
    q = {"schema": INPUT_SCHEMA, "candidates": [
        {"id": "b"}, {"id": "a"}, {"id": "z", "blocked_by": ["maintenance"]},
    ]}
    r = evaluate(q)
    add("tie-break sorted", r["safe_order"] == ["a", "b"])
    add("external blocker deferred", any(s["id"] == "z" and s["action"] == "defer_blocked" for s in r["step_results"]))

    bad = []
    for name, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", name))
        if not ok:
            bad.append(name)
    print("BATCH MERGE ORDER SELFTEST %s %d/%d" % ("OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def _expect_error(fn, *args):
    try:
        fn(*args)
    except QueueError:
        return True
    return False


def _poison():
    cases = []
    cases.append(("duplicate candidate id rejected", _expect_error(
        evaluate, {"schema": INPUT_SCHEMA, "candidates": [{"id": "x"}, {"id": "x"}]})))
    cases.append(("bad schema rejected", _expect_error(
        evaluate, {"schema": "nope", "candidates": []})))
    cases.append(("unmergeable candidate never silently merges", (
        evaluate({"schema": INPUT_SCHEMA, "candidates": [{"id": "x", "mergeable": False}]})["safe_order"] == [])))
    cases.append(("unknown dependency never silently merges", (
        evaluate({"schema": INPUT_SCHEMA, "candidates": [{"id": "x", "depends_on": ["missing"]}]})["safe_order"] == [])))
    cases.append(("non-boolean mergeable rejected", _expect_error(
        evaluate, {"schema": INPUT_SCHEMA, "candidates": [{"id": "x", "mergeable": "yes"}]})))

    bad = []
    for name, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", name))
        if not ok:
            bad.append(name)
    print("BATCH MERGE ORDER POISON %s %d/%d" % ("OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", help="path to aml-batch-merge-queue/v1 JSON")
    ap.add_argument("--json", action="store_true", help="print JSON report")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--poison", action="store_true")
    args = ap.parse_args(argv)
    rc = 0
    if args.selftest:
        rc = max(rc, _selftest())
    if args.poison:
        rc = max(rc, _poison())
    if args.input:
        try:
            doc = json.loads(Path(args.input).read_text(encoding="utf-8"))
            report = evaluate(doc)
        except (OSError, ValueError) as exc:
            print("BATCH MERGE ORDER ERROR: %s" % exc, file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            print("BATCH MERGE ORDER ADVISORY candidates=%d safe=%d deadlock=%s recommendation=%s" % (
                report["candidate_count"], report["batch_gain"],
                ",".join(report["deadlock_subset"]) or "none",
                report["recommendation"]))
        return 0
    if not (args.selftest or args.poison):
        ap.error("provide --input, --selftest, or --poison")
    return rc


if __name__ == "__main__":
    sys.exit(main())
