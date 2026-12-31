#!/usr/bin/env python3
"""evidence_rank_report.py -- read-only evidence-rank and probe-window diagnostic.

The report is derived from tasks.json and data/decay-classes.json.  It never
edits either input, never changes credit, and never emits a decay event.

Two ideas are kept separate but reported together:

1. Evidence fiber rank.  Task cards belonging to one row share a fiber.  For a
   class, distinct_rows is the rank of the row-incidence map and
   cards - distinct_rows is the kernel dimension (duplicate slots on the same
   row).  A large card count does not by itself mean a large independent sample.
2. Probe window capacity.  For a class carrying a probe specification, the
   deterministic window in tools/decay_scan.py needs W distinct open task ids.
   This report computes how many distinct open task ids are actually available
   and whether the declared window can be filled without falling back to
   repetitions.  It does not run probes or scan receipts.

Usage:
  python tools/evidence_rank_report.py --root . --write
  python tools/evidence_rank_report.py --root . --check
  python tools/evidence_rank_report.py --selftest
"""
import argparse
import hashlib
import json
import os
import sys
import tempfile
from collections import Counter, defaultdict


REPORT_REL = "data/evidence-rank-report.json"
SCHEMA = "aml-evidence-rank/v1"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def open_task_ids_for_probe(cards, assignments, class_id, version):
    """Mirror tools/decay_scan.py's deterministic open-task selection."""
    ids = []
    for card in cards:
        task_id = card.get("task_id")
        a = assignments.get(task_id)
        if not isinstance(a, dict):
            continue
        if a.get("class_id") != class_id:
            continue
        if int(a.get("class_version", -1)) != int(version):
            continue
        state = str(card.get("state") or card.get("status") or "")
        if state in ("CLOSED", "VERIFIED"):
            continue
        ids.append(task_id)
    ids = sorted(set(ids), key=sha256_text)
    return ids


def build_report(root):
    tasks_path = os.path.join(root, "tasks.json")
    classes_path = os.path.join(root, "data", "decay-classes.json")
    tasks_doc = load_json(tasks_path)
    classes_doc = load_json(classes_path)
    cards = tasks_doc.get("cards", [])
    assignments = classes_doc.get("task_assignments", {})
    if isinstance(assignments, list):
        assignments = {a.get("task_id"): a for a in assignments if isinstance(a, dict)}

    classes = classes_doc.get("classes", {})
    class_specs = {}
    if isinstance(classes, list):
        for c in classes:
            if isinstance(c, dict):
                class_specs[(c.get("class_id"), int(c.get("class_version", 1))) ] = c
    else:
        for cid, c in classes.items():
            if isinstance(c, dict):
                vers = c.get("versions")
                if isinstance(vers, dict):
                    for v, cv in vers.items():
                        if isinstance(cv, dict):
                            class_specs[(cid, int(v))] = cv
                else:
                    class_specs[(cid, int(c.get("class_version", 1)))] = c

    cards_by_class = defaultdict(list)
    assignment_mismatch = []
    for card in cards:
        tid = card.get("task_id")
        a = assignments.get(tid)
        cid = a.get("class_id") if isinstance(a, dict) else None
        ver = a.get("class_version") if isinstance(a, dict) else None
        if cid is None:
            assignment_mismatch.append({"task_id": tid, "reason": "missing_assignment"})
            continue
        declared = card.get("class_id")
        declared_v = card.get("class_version")
        if declared is not None and declared != cid:
            assignment_mismatch.append({"task_id": tid, "reason": "class_id_mismatch"})
        if declared_v is not None and int(declared_v) != int(ver):
            assignment_mismatch.append({"task_id": tid, "reason": "class_version_mismatch"})
        cards_by_class[(cid, int(ver))].append(card)

    rows = []
    total_kernel = 0
    total_distinct_rows = 0
    probe_starved = 0
    for cid, ver in sorted(cards_by_class.keys()):
        class_cards = cards_by_class[(cid, ver)]
        spec = class_specs.get((cid, ver))
        probe = spec.get("probe_spec") if isinstance(spec, dict) else None
        states = Counter(str(c.get("state") or c.get("status") or "UNKNOWN") for c in class_cards)
        row_counts = Counter(c.get("row_id") for c in class_cards)
        distinct_tasks = len({c.get("task_id") for c in class_cards})
        distinct_rows = len(row_counts)
        kernel = len(class_cards) - distinct_rows
        total_kernel += kernel
        total_distinct_rows += distinct_rows
        entry = {
            "class_id": cid,
            "class_version": ver,
            "cards": len(class_cards),
            "distinct_tasks": distinct_tasks,
            "distinct_rows": distinct_rows,
            "fiber_kernel_dim": kernel,
            "row_multiplicity_gt1": [
                {"row_id": rid, "cards": n}
                for rid, n in sorted(row_counts.items()) if n > 1
            ],
            "states": dict(sorted(states.items())),
            "probe_enabled": probe is not None,
        }
        if isinstance(probe, dict):
            w = int(
                (spec.get("window_W") if isinstance(spec, dict) else None)
                or probe.get("window_W")
                or probe.get("W")
                or 0
            )
            open_ids = open_task_ids_for_probe(class_cards, assignments, cid, ver)
            selected = open_ids[:w] if w > 0 else []
            capacity_ok = len(selected) >= w
            if not capacity_ok:
                probe_starved += 1
            entry["probe_window"] = {
                "required_W": w,
                "open_distinct_task_ids": len(open_ids),
                "selected_count": len(selected),
                "capacity_ok": capacity_ok,
                "capacity_deficit": max(0, w - len(selected)),
                "selected_task_ids": selected,
                "selection_rule": "sha256(task_id) ascending; unique task ids; closed/verified excluded",
            }
        rows.append(entry)

    report = {
        "schema": SCHEMA,
        "derived_only": True,
        "sources": {
            "tasks.json": sha256_file(tasks_path),
            "data/decay-classes.json": sha256_file(classes_path),
        },
        "definition": {
            "fiber_kernel_dim": "cards - distinct row_id within a class; duplicate slots on one row",
            "distinct_rows": "row-incidence rank proxy, not a semantic independence proof",
            "probe_window_capacity": "distinct open task ids available under the deterministic sha256(task_id) order",
            "mutates_credit": False,
        },
        "classes": rows,
        "summary": {
            "class_versions": len(rows),
            "cards": len(cards),
            "distinct_rows_sum": total_distinct_rows,
            "fiber_kernel_dim_total": total_kernel,
            "probe_classes": sum(1 for r in rows if r["probe_enabled"]),
            "probe_starved": probe_starved,
            "assignment_mismatches": len(assignment_mismatch),
        },
        "assignment_mismatches": assignment_mismatch,
    }
    return report


def canonical_bytes(report):
    return (json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def run_selftest():
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "data"))
        cards = []
        # class a: 4 cards on 2 rows -> kernel 2, one open task id repeated
        for i, (rid, tid, state) in enumerate([
            ("R1", "T1", "ARTIFACT_OPEN"),
            ("R1", "T1", "ARTIFACT_OPEN"),
            ("R2", "T2", "ARTIFACT_OPEN"),
            ("R2", "T3", "CLOSED"),
        ]):
            cards.append({"task_id": tid + "/" + str(i), "row_id": rid, "state": state})
        classes = {
            "schema": "aml-decay-classes/v1",
            "classes": {
                "alpha": {"probe_spec": None},
                "beta": {"probe_spec": {"window_W": 5}},
            },
            "task_assignments": {},
        }
        for i, c in enumerate(cards):
            classes["task_assignments"][c["task_id"]] = {"class_id": "alpha", "class_version": 1}
        # beta: 2 distinct open task ids, needs 5 -> starved
        for i, (rid, state) in enumerate([("R8", "ARTIFACT_OPEN"), ("R9", "CLOSED"), ("R8", "ARTIFACT_OPEN")]):
            tid = "B%d" % i
            cards.append({"task_id": tid, "row_id": rid, "state": state})
            classes["task_assignments"][tid] = {"class_id": "beta", "class_version": 1}
        with open(os.path.join(td, "tasks.json"), "w", encoding="utf-8") as f:
            json.dump({"cards": cards}, f)
        with open(os.path.join(td, "data", "decay-classes.json"), "w", encoding="utf-8") as f:
            json.dump(classes, f)
        rep = build_report(td)
        by = {r["class_id"]: r for r in rep["classes"]}
        assert by["alpha"]["fiber_kernel_dim"] == 2, by["alpha"]
        assert by["alpha"]["distinct_rows"] == 2
        assert by["alpha"]["states"].get("CLOSED") == 1
        assert by["beta"]["probe_window"]["capacity_ok"] is False
        assert by["beta"]["probe_window"]["capacity_deficit"] == 3
        assert rep["summary"]["probe_starved"] == 1
        # Determinism of serialization.
        assert canonical_bytes(rep) == canonical_bytes(build_report(td))
    print("EVIDENCE_RANK_SELFTEST PASS")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        return run_selftest()
    rep = build_report(args.root)
    out = canonical_bytes(rep)
    target = os.path.join(args.root, REPORT_REL)
    if args.write:
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "wb") as f:
            f.write(out)
        print("EVIDENCE_RANK WROTE %s classes=%d cards=%d kernel=%d probe_starved=%d" % (
            REPORT_REL, rep["summary"]["class_versions"], rep["summary"]["cards"],
            rep["summary"]["fiber_kernel_dim_total"], rep["summary"]["probe_starved"]))
        return 0
    if args.check:
        if not os.path.exists(target):
            print("EVIDENCE_RANK FAIL missing %s" % REPORT_REL, file=sys.stderr)
            return 1
        if open(target, "rb").read() != out:
            print("EVIDENCE_RANK FAIL committed report differs; run --write", file=sys.stderr)
            return 1
        print("EVIDENCE_RANK PASS classes=%d cards=%d kernel=%d probe_starved=%d" % (
            rep["summary"]["class_versions"], rep["summary"]["cards"],
            rep["summary"]["fiber_kernel_dim_total"], rep["summary"]["probe_starved"]))
        return 0
    sys.stdout.write(out.decode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
