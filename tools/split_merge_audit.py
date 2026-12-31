#!/usr/bin/env python3
"""F3 four-vertex split/merge losslessness audit (stdlib only).

Enumerates all 38 connected simple graphs on four labelled vertices and all
13 nontrivial partitions (2 or 3 blocks) per graph.  For each graph-partition
pair it computes the two-channel leakage from Ladder-U:

  lambda2 = second-smallest Laplacian eigenvalue (restricted to 1^perp),
  mu      = min eigenvalue of the compression on cluster-constant vectors,
  b       = min eigenvalue of the compression on within-cluster zero-sum vectors,
  leakage = min(mu, b) - lambda2.

It then checks refinement and coarsening edges, including the two minimal
four-vertex witnesses (P4 refinement and triangle-tail coarsening), and exposes
a declaration validator for governance diffs.  The tool never edits rows or
scores; it is a reproducible fixture for read-only falsification.

Run:
  python3 tools/split_merge_audit.py --selftest
  python3 tools/split_merge_audit.py --root . --write
  python3 tools/split_merge_audit.py --root . --check
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import sys
from pathlib import Path
from typing import Any

BASELINE_REL = "data/split-merge-audit.json"
SCHEMA = "aml-split-merge-audit/v1"
N = 4
TOL = 1e-9
WITNESS_IDS = ("P4_refinement", "triangle_tail_coarsening")


class AuditError(Exception):
    pass


def fail(msg: str) -> None:
    raise AuditError(msg)


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def set_partitions(n: int) -> list[tuple[tuple[int, ...], ...]]:
    out: set[tuple[tuple[int, ...], ...]] = set()

    def rec(i: int, blocks: list[list[int]]) -> None:
        if i == n:
            out.add(tuple(sorted(tuple(sorted(b)) for b in blocks)))
            return
        for j in range(len(blocks)):
            blocks[j].append(i)
            rec(i + 1, blocks)
            blocks[j].pop()
        blocks.append([i])
        rec(i + 1, blocks)
        blocks.pop()

    rec(0, [])
    return sorted(out)


def connected(n: int, edges: tuple[tuple[int, int], ...]) -> bool:
    adj: list[list[int]] = [[] for _ in range(n)]
    for a, b in edges:
        adj[a].append(b)
        adj[b].append(a)
    seen = {0}
    stack = [0]
    while stack:
        u = stack.pop()
        for v in adj[u]:
            if v not in seen:
                seen.add(v)
                stack.append(v)
    return len(seen) == n


def connected_graphs() -> list[tuple[tuple[int, int], ...]]:
    all_edges = list(itertools.combinations(range(N), 2))
    out: list[tuple[tuple[int, int], ...]] = []
    for mask in range(1 << len(all_edges)):
        edges = tuple(all_edges[i] for i in range(len(all_edges)) if (mask >> i) & 1)
        if connected(N, edges):
            out.append(edges)
    return out


def laplacian(edges: tuple[tuple[int, int], ...]) -> list[list[float]]:
    L = [[0.0] * N for _ in range(N)]
    for a, b in edges:
        L[a][a] += 1.0
        L[b][b] += 1.0
        L[a][b] -= 1.0
        L[b][a] -= 1.0
    return L


def jacobi_eigs(matrix: list[list[float]], tol: float = 1e-12, max_iter: int = 200) -> list[float]:
    n = len(matrix)
    a = [row[:] for row in matrix]
    if n == 0:
        return []
    if n == 1:
        return [a[0][0]]
    for _ in range(max_iter):
        p, q, best = 0, 1, 0.0
        for i in range(n):
            for j in range(i + 1, n):
                if abs(a[i][j]) > best:
                    p, q, best = i, j, abs(a[i][j])
        if best < tol:
            break
        app, aqq, apq = a[p][p], a[q][q], a[p][q]
        theta = math.pi / 4 if abs(app - aqq) < tol else 0.5 * math.atan2(2 * apq, aqq - app)
        c, s = math.cos(theta), math.sin(theta)
        for k in range(n):
            akp, akq = a[k][p], a[k][q]
            a[k][p] = c * akp - s * akq
            a[k][q] = s * akp + c * akq
        for k in range(n):
            apk, aqk = a[p][k], a[q][k]
            a[p][k] = c * apk - s * aqk
            a[q][k] = s * apk + c * aqk
    return sorted(a[i][i] for i in range(n))


def gram_schmidt(vectors: list[list[float]]) -> list[list[float]]:
    basis: list[list[float]] = []
    for vec in vectors:
        w = vec[:]
        for b in basis:
            dot = sum(x * y for x, y in zip(w, b))
            w = [x - dot * y for x, y in zip(w, b)]
        norm = math.sqrt(sum(x * x for x in w))
        if norm > 1e-10:
            basis.append([x / norm for x in w])
    return basis


def channel_bases(clusters: tuple[tuple[int, ...], ...]) -> tuple[list[list[float]], list[list[float]]]:
    c_vecs: list[list[float]] = []
    for cl in clusters:
        v = [0.0] * N
        for i in cl:
            v[i] = 1.0
        mean = sum(v) / N
        c_vecs.append([x - mean for x in v])
    z_vecs: list[list[float]] = []
    for cl in clusters:
        if len(cl) > 1:
            ref = cl[0]
            for i in cl[1:]:
                v = [0.0] * N
                v[i] = 1.0
                v[ref] = -1.0
                z_vecs.append(v)
    return gram_schmidt(c_vecs), gram_schmidt(z_vecs)


def compressed(L: list[list[float]], basis: list[list[float]]) -> list[list[float]]:
    k = len(basis)
    if k == 0:
        return []
    return [
        [sum(basis[r][i] * L[i][j] * basis[c][j] for i in range(N) for j in range(N))
         for c in range(k)]
        for r in range(k)
    ]


def partition_refines(fine: tuple[tuple[int, ...], ...], coarse: tuple[tuple[int, ...], ...]) -> bool:
    if fine == coarse:
        return False
    for fb in fine:
        if not any(set(fb) <= set(cb) for cb in coarse):
            return False
    return True


def readings(edges: tuple[tuple[int, int], ...], part: tuple[tuple[int, ...], ...]) -> dict[str, Any]:
    L = laplacian(edges)
    eigs = jacobi_eigs(L)
    lam2 = eigs[1]
    C, Z = channel_bases(part)
    mu = min(jacobi_eigs(compressed(L, C))) if C else float("inf")
    b = min(jacobi_eigs(compressed(L, Z))) if Z else float("inf")
    leak = min(mu, b) - lam2
    if abs(leak) < TOL:
        leak = 0.0
    return {"lambda2": lam2, "mu": mu, "b": b, "leakage": leak, "lossless": leak <= TOL}


def _part_label(part: tuple[tuple[int, ...], ...]) -> list[list[int]]:
    return [list(b) for b in part]


def find_partition(parts: list[tuple[tuple[int, ...], ...]], blocks: list[list[int]]) -> tuple[tuple[int, ...], ...]:
    target = tuple(sorted(tuple(sorted(b)) for b in blocks))
    for p in parts:
        if p == target:
            return p
    fail(f"partition not found: {blocks}")
    raise AssertionError


def audit() -> dict[str, Any]:
    graphs = connected_graphs()
    parts = [p for p in set_partitions(N) if 2 <= len(p) <= 3]
    cache: dict[tuple[int, tuple[tuple[int, ...], ...]], dict[str, Any]] = {}
    for gi, edges in enumerate(graphs):
        for p in parts:
            cache[(gi, p)] = readings(edges, p)
    lossless_pairs = sum(1 for v in cache.values() if v["lossless"])
    ref_edges = ref_fail = coar_edges = coar_fail = 0
    ref_witnesses: set[tuple[int, tuple[tuple[int, ...], ...]]] = set()
    coar_witnesses: set[tuple[int, tuple[tuple[int, ...], ...]]] = set()
    for gi in range(len(graphs)):
        for coarse in parts:
            if len(coarse) != 2 or not cache[(gi, coarse)]["lossless"]:
                continue
            for fine in parts:
                if len(fine) != 3 or not partition_refines(fine, coarse):
                    continue
                ref_edges += 1
                if not cache[(gi, fine)]["lossless"]:
                    ref_fail += 1
                    ref_witnesses.add((gi, fine))
        for fine in parts:
            if len(fine) != 3 or not cache[(gi, fine)]["lossless"]:
                continue
            for coarse in parts:
                if len(coarse) != 2 or not partition_refines(fine, coarse):
                    continue
                coar_edges += 1
                if not cache[(gi, coarse)]["lossless"]:
                    coar_fail += 1
                    coar_witnesses.add((gi, coarse))

    p4 = tuple(sorted(((0, 1), (1, 2), (2, 3))))
    p4_gi = graphs.index(p4)
    p4_coarse = find_partition(parts, [[0, 3], [1, 2]])
    p4_fine = find_partition(parts, [[0], [1, 2], [3]])
    tt = tuple(sorted(((0, 1), (0, 2), (0, 3), (1, 2))))
    tt_gi = graphs.index(tt)
    tt_coarse_part = find_partition(parts, [[0], [1, 2], [3]])
    tt_fine_part = find_partition(parts, [[0, 1, 2], [3]])

    def witness(wid: str, gi: int, p_before: tuple[tuple[int, ...], ...],
                p_after: tuple[tuple[int, ...], ...], direction: str) -> dict[str, Any]:
        rb = cache[(gi, p_before)]
        ra = cache[(gi, p_after)]
        return {
            "id": wid,
            "direction": direction,
            "graph_edges": [list(e) for e in graphs[gi]],
            "partition_before": _part_label(p_before),
            "partition_after": _part_label(p_after),
            "lossless_before": rb["lossless"],
            "lossless_after": ra["lossless"],
            "leakage_before": round(rb["leakage"], 12),
            "leakage_after": round(ra["leakage"], 12),
        }

    witness_objs = [
        witness("P4_refinement", p4_gi, p4_coarse, p4_fine, "refinement"),
        witness("triangle_tail_coarsening", tt_gi, tt_coarse_part, tt_fine_part, "coarsening"),
    ]
    return {
        "schema": SCHEMA,
        "derived_only": True,
        "vertices": N,
        "connected_simple_graphs": len(graphs),
        "nontrivial_partitions_per_graph": len(parts),
        "graph_partition_pairs": len(cache),
        "lossless_pairs": lossless_pairs,
        "refinement_edges": ref_edges,
        "refinement_failures": ref_fail,
        "refinement_failure_witnesses": len(ref_witnesses),
        "coarsening_edges": coar_edges,
        "coarsening_failures": coar_fail,
        "coarsening_failure_witnesses": len(coar_witnesses),
        "minimal_witnesses": witness_objs,
        "loss_tolerance": TOL,
        "note": "lossless = leakage <= tolerance; positive leakage means a split/merge lost the zero-leakage property. The two minimal four-vertex witnesses are retained as poison references.",
    }


def validate_lossless_declaration(decl: Any) -> None:
    """Shape + poison validation for a governance receipt declaration.

    For a real SPLIT/MERGE/PERMISSION_BOUNDARY change, either claim lossless
    (and justify it) or disclose a leakage coefficient and applicability.
    A known lossy fixture witness cannot be declared lossless.
    """
    if not isinstance(decl, dict):
        fail("split_merge_declaration must be a JSON object")
    kind = decl.get("kind")
    if kind not in ("NO_SPLIT_OR_MERGE", "SPLIT", "MERGE", "PERMISSION_BOUNDARY"):
        fail("split_merge_declaration.kind must be NO_SPLIT_OR_MERGE/SPLIT/MERGE/PERMISSION_BOUNDARY")
    just = decl.get("justification")
    if not isinstance(just, str) or not just.strip():
        fail("split_merge_declaration.justification must be a non-empty string")
    if kind == "NO_SPLIT_OR_MERGE":
        return
    lossless = decl.get("lossless")
    if not isinstance(lossless, bool):
        fail("split_merge_declaration.lossless must be bool for SPLIT/MERGE/PERMISSION_BOUNDARY")
    if lossless:
        ref = decl.get("fixture_ref")
        if ref in WITNESS_IDS:
            fail(f"lossy fixture witness {ref} cannot be declared lossless")
        return
    leak = decl.get("leakage_coefficient")
    if isinstance(leak, bool) or not isinstance(leak, (int, float, str)) or (isinstance(leak, str) and not leak.strip()):
        fail("lossy split_merge_declaration needs leakage_coefficient")
    app = decl.get("applicability")
    if not isinstance(app, str) or not app.strip():
        fail("lossy split_merge_declaration needs applicability")


def selftest() -> None:
    result = audit()
    if result["connected_simple_graphs"] != 38 or result["graph_partition_pairs"] != 494:
        raise AssertionError("four-vertex enumeration size mismatch")
    if result["lossless_pairs"] != 170:
        raise AssertionError("lossless pair count mismatch")
    if (result["refinement_edges"], result["refinement_failures"],
            result["coarsening_edges"], result["coarsening_failures"]) != (252, 72, 216, 36):
        raise AssertionError("refinement/coarsening edge counts mismatch")
    by_id = {w["id"]: w for w in result["minimal_witnesses"]}
    p4 = by_id["P4_refinement"]
    if not p4["lossless_before"] or p4["lossless_after"]:
        raise AssertionError("P4 refinement must be lossless -> lossy")
    if abs(p4["leakage_after"] - (math.sqrt(2) - 1.0)) > 1e-6:
        raise AssertionError("P4 leakage should be sqrt(2)-1")
    tt = by_id["triangle_tail_coarsening"]
    if not tt["lossless_before"] or tt["lossless_after"]:
        raise AssertionError("triangle-tail coarsening must be lossless -> lossy")
    if abs(tt["leakage_after"] - (1.0 / 3.0)) > 1e-6:
        raise AssertionError("triangle-tail leakage should be 1/3")
    # poison: a known lossy split/merge declared lossless must fail
    for ref in WITNESS_IDS:
        try:
            validate_lossless_declaration({
                "kind": "SPLIT", "lossless": True, "justification": "claimed",
                "fixture_ref": ref,
            })
        except AuditError:
            pass
        else:
            raise AssertionError(f"lossy witness {ref} declared lossless must fail")
    validate_lossless_declaration({"kind": "NO_SPLIT_OR_MERGE", "justification": "shape only"})
    validate_lossless_declaration({
        "kind": "SPLIT", "lossless": False, "justification": "known leak",
        "leakage_coefficient": "sqrt(2)-1", "applicability": "P4 witness only",
    })
    # poison: lossy claim without coefficient/applicability must fail
    for bad in (
        {"kind": "SPLIT", "lossless": False, "justification": "x"},
        {"kind": "SPLIT", "lossless": "yes", "justification": "x"},
        {"kind": "SPLIT", "justification": "x"},
    ):
        try:
            validate_lossless_declaration(bad)
        except AuditError:
            pass
        else:
            raise AssertionError("malformed split_merge_declaration must fail")


def check_repo(root: Path) -> None:
    result = audit()
    p = root / BASELINE_REL
    if not p.is_file():
        fail(f"missing {BASELINE_REL}; run tools/split_merge_audit.py --root . --write")
    try:
        old = json.loads(p.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        fail(f"bad {BASELINE_REL}: {exc}")
    if old != result:
        fail(f"{BASELINE_REL} drift; run tools/split_merge_audit.py --root . --write")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="F3 four-vertex split/merge losslessness audit")
    ap.add_argument("--root", default=".")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    try:
        if args.selftest:
            selftest()
            print("PASS split-merge audit selftest")
            return 0
        result = audit()
        root = Path(args.root).resolve()
        if args.write:
            out = root / BASELINE_REL
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(canonical_json(result), encoding="utf-8", newline="\n")
            print(json.dumps({"graph_partition_pairs": result["graph_partition_pairs"],
                              "lossless_pairs": result["lossless_pairs"],
                              "refinement_failures": result["refinement_failures"],
                              "coarsening_failures": result["coarsening_failures"]}, sort_keys=True))
            return 0
        if args.check:
            check_repo(root)
            print("PASS split-merge audit check")
            return 0
        print(canonical_json(result), end="")
        return 0
    except AuditError as exc:
        print(f"FAIL split-merge audit: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
