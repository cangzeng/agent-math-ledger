#!/usr/bin/env python3
"""cross_ledger_obstruction.py -- read-only composition audit across ledger views.

The ledger has several locally checked layers: tasks.json, the three feed
files and their index, data/work-orders.json, data/work-order-starters.json,
data/t2-actions.json, and the five-board source manifest.  Each layer can pass
its own checks while the composed maps disagree.  This tool makes those
composition gaps visible without failing on facts that are merely different
views (for example, the math feed and tasks.json use different card universes).

Concrete invariant violations (dangling references, duplicate ids, index/detail
mismatch, stale source hashes) are emitted under "obstructions".  Non-fatal
cross-layer set differences are emitted under "joint_gaps" with their counts
and representative ids, in the spirit of a second-order d2 obstruction report.

No file is modified; credit is never touched.

Usage:
  python tools/cross_ledger_obstruction.py --root . --write
  python tools/cross_ledger_obstruction.py --root . --check
  python tools/cross_ledger_obstruction.py --selftest
"""
import argparse
import hashlib
import json
import os
import sys
import tempfile
from collections import Counter


REPORT_REL = "data/cross-ledger-obstruction.json"
SCHEMA = "aml-cross-ledger-obstruction/v1"
REGISTERS = ("math", "physics", "falsification")
SIBLING_PREFIXES = ("PHY-", "FAL-")


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def sha256_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def duplicates_of(values):
    c = Counter(values)
    return sorted(k for k, n in c.items() if n > 1)


def build_report(root):
    def p(rel):
        return os.path.join(root, rel)

    tasks_doc = load_json(p("tasks.json"))
    tasks = tasks_doc.get("cards", [])
    task_ids = [c.get("task_id") for c in tasks]
    task_id_set = set(task_ids)
    task_by_id = {c.get("task_id"): c for c in tasks}

    index = load_json(p("feed/index.json"))
    feeds = {}
    for reg in REGISTERS:
        feeds[reg] = load_json(p("feed/%s.json" % reg))

    wo_doc = load_json(p("data/work-orders.json"))
    orders = wo_doc.get("orders", [])
    order_by_id = {o.get("id"): o for o in orders}

    st_doc = load_json(p("data/work-order-starters.json"))
    starters = st_doc.get("entries", [])

    t2_doc = load_json(p("data/t2-actions.json"))
    t2_actions = {}
    for a in list(t2_doc.get("actions", [])) + list(t2_doc.get("supplementary_actions", [])):
        t2_actions[a.get("action_id")] = a

    five = load_json(p("data/five-board-recognition.json"))
    five_sources = five.get("sources", {}) if isinstance(five.get("sources"), dict) else {}

    obstructions = []

    def add(code, detail):
        obstructions.append({"code": code, "detail": detail})

    # Duplicate identifiers in each layer.
    dup_checks = {
        "tasks.task_id": duplicates_of(task_ids),
        "work_orders.id": duplicates_of([o.get("id") for o in orders]),
        "starters.id": duplicates_of([s.get("id") for s in starters]),
        "t2_actions.action_id": duplicates_of([
            a.get("action_id") for a in
            list(t2_doc.get("actions", [])) + list(t2_doc.get("supplementary_actions", []))
        ]),
    }
    for reg in REGISTERS:
        dup_checks["feed.%s.card_id" % reg] = duplicates_of(
            [c.get("card_id") for c in feeds[reg].get("cards", [])]
        )
    for layer, dups in dup_checks.items():
        if dups:
            add("DUPLICATE_ID", {"layer": layer, "ids": dups[:20], "count": len(dups)})

    # 1. feed index vs feed detail, all three registers.
    feed_index_checks = []
    for reg in REGISTERS:
        cards = feeds[reg].get("cards", [])
        actual_states = Counter(str(c.get("state")) for c in cards)
        declared = index.get("registers", {}).get(reg, {})
        declared_states = {k: int(v) for k, v in declared.get("states", {}).items()}
        actual = {k: int(v) for k, v in actual_states.items()}
        expected_with_zero = {k: actual.get(k, 0) for k in declared_states}
        ok_count = declared.get("cards") == len(cards)
        ok_states = declared_states == expected_with_zero
        feed_index_checks.append({
            "register": reg,
            "declared_cards": declared.get("cards"),
            "actual_cards": len(cards),
            "counts_match": ok_count,
            "states_match": ok_states,
        })
        if not ok_count:
            add("FEED_INDEX_COUNT_MISMATCH", {
                "register": reg, "declared": declared.get("cards"), "actual": len(cards)})
        if not ok_states:
            add("FEED_INDEX_STATE_MISMATCH", {
                "register": reg, "declared": declared_states, "actual": actual})
    total_declared = sum(int(index.get("registers", {}).get(r, {}).get("cards", 0)) for r in REGISTERS)
    if index.get("total_cards") != total_declared:
        add("FEED_INDEX_TOTAL_MISMATCH", {
            "declared_total": index.get("total_cards"), "sum_registers": total_declared})

    # 2. Starter -> work-order / T2 action references.
    starter_ref_errors = []
    for s in starters:
        sid = s.get("id")
        src = s.get("source")
        if src == "work_order":
            wo = order_by_id.get(sid)
            if wo is None:
                starter_ref_errors.append({"starter_id": sid, "reason": "work_order_missing"})
                continue
            for field in ("task_id", "row_id", "slot_id"):
                if s.get(field) != wo.get(field):
                    starter_ref_errors.append({
                        "starter_id": sid, "reason": field + "_mismatch",
                        "starter": s.get(field), "work_order": wo.get(field)})
            if s.get("group") != wo.get("kind"):
                starter_ref_errors.append({
                    "starter_id": sid, "reason": "group_mismatch",
                    "starter": s.get("group"), "work_order": wo.get("kind")})
        elif src in ("t2_action", "t2_supplementary"):
            act = t2_actions.get(sid)
            if act is None:
                starter_ref_errors.append({"starter_id": sid, "reason": "t2_action_missing"})
            elif s.get("task_id") != act.get("card_id"):
                starter_ref_errors.append({
                    "starter_id": sid, "reason": "t2_task_id_mismatch",
                    "starter": s.get("task_id"), "action": act.get("card_id")})
        else:
            starter_ref_errors.append({"starter_id": sid, "reason": "unknown_source", "source": src})
    if starter_ref_errors:
        add("STARTER_REFERENCE_MISMATCH", {
            "count": len(starter_ref_errors), "sample": starter_ref_errors[:20]})

    # 3. Work order -> task / sibling register classification.
    dangling_wo = []
    sibling_wo = []
    queue_placeholder_wo = []
    math_wo = []
    for o in orders:
        tid = o.get("task_id")
        oid = o.get("id")
        if not tid:
            queue_placeholder_wo.append(oid)
        elif tid in task_id_set:
            math_wo.append(o)
        elif any(str(tid).startswith(pref) for pref in SIBLING_PREFIXES):
            sibling_wo.append({"order_id": oid, "task_id": tid})
        else:
            dangling_wo.append({"order_id": oid, "task_id": tid})
    if dangling_wo:
        add("DANGLING_WORK_ORDER_TASK", {"count": len(dangling_wo), "sample": dangling_wo[:20]})

    # Work orders without a starter: only null-task placeholder/queue orders are expected.
    starter_wo_ids = {s.get("id") for s in starters if s.get("source") == "work_order"}
    wo_without_starter = []
    for o in orders:
        if o.get("id") not in starter_wo_ids:
            wo_without_starter.append({
                "order_id": o.get("id"), "task_id": o.get("task_id"), "kind": o.get("kind")})
            if o.get("task_id"):
                add("WORK_ORDER_MISSING_STARTER", {
                    "order_id": o.get("id"), "task_id": o.get("task_id")})

    # 4. Five-board source hashes.
    source_hashes = []
    for rel, info in sorted(five_sources.items()):
        path = p(rel)
        expected = info.get("sha256") if isinstance(info, dict) else None
        if not os.path.exists(path):
            add("FIVE_BOARD_SOURCE_MISSING", {"path": rel})
            source_hashes.append({"path": rel, "exists": False, "match": False})
            continue
        actual = sha256_file(path)
        match = actual == expected
        source_hashes.append({
            "path": rel, "exists": True, "match": match,
            "expected_sha256": expected, "actual_sha256": actual})
        if not match:
            add("FIVE_BOARD_SOURCE_HASH_MISMATCH", {
                "path": rel, "expected": expected, "actual": actual})

    # Non-fatal composition gaps (d2-shaped: layers pass locally but differ).
    feed_math_ids = {c.get("card_id") for c in feeds["math"].get("cards", [])}
    tasks_not_feed = sorted(task_id_set - feed_math_ids)
    feed_not_tasks = sorted(feed_math_ids - task_id_set)
    tasks_not_feed_by_state = Counter(
        str(task_by_id[tid].get("state") or task_by_id[tid].get("status")) for tid in tasks_not_feed)
    feed_math_by_id = {c.get("card_id"): c for c in feeds["math"].get("cards", [])}
    feed_not_tasks_by_state = Counter(
        str(feed_math_by_id[tid].get("state")) for tid in feed_not_tasks)

    math_wo_ids = {o.get("task_id") for o in math_wo}
    math_tasks_without_wo = sorted(task_id_set - math_wo_ids)
    math_tasks_without_wo_by_state = Counter(
        str(task_by_id[tid].get("state") or task_by_id[tid].get("status"))
        for tid in math_tasks_without_wo)

    starter_task_ids = {s.get("task_id") for s in starters if s.get("task_id")}
    starter_task_ids_not_in_tasks = sorted(starter_task_ids - task_id_set)

    joint_gaps = [
        {
            "id": "tasks_vs_math_feed_card_ids",
            "kind": "projection_non_identity",
            "note": "feed and tasks are independently derived; counts are reported, not treated as a gate failure",
            "tasks_total": len(task_id_set),
            "feed_math_total": len(feed_math_ids),
            "intersection": len(task_id_set & feed_math_ids),
            "tasks_not_in_feed_count": len(tasks_not_feed),
            "tasks_not_in_feed_by_state": dict(sorted(tasks_not_feed_by_state.items())),
            "tasks_not_in_feed_sample": tasks_not_feed[:10],
            "feed_not_in_tasks_count": len(feed_not_tasks),
            "feed_not_in_tasks_by_state": dict(sorted(feed_not_tasks_by_state.items())),
            "feed_not_in_tasks_sample": feed_not_tasks[:10],
        },
        {
            "id": "tasks_vs_work_orders",
            "kind": "projection_non_identity",
            "note": "work orders include sibling-register and placeholder orders; only dangling refs are obstructions",
            "math_tasks_total": len(task_id_set),
            "work_orders_total": len(orders),
            "math_task_orders": len(math_wo),
            "sibling_register_orders": len(sibling_wo),
            "null_task_orders": len(queue_placeholder_wo),
            "math_tasks_without_work_order_count": len(math_tasks_without_wo),
            "math_tasks_without_work_order_by_state": dict(sorted(math_tasks_without_wo_by_state.items())),
            "math_tasks_without_work_order_sample": math_tasks_without_wo[:10],
            "sibling_register_sample": sibling_wo[:10],
            "null_task_order_ids": queue_placeholder_wo,
        },
        {
            "id": "starter_to_task_join",
            "kind": "projection_non_identity",
            "note": "starter task ids absent from tasks.json would be a join gap; references are checked separately",
            "starter_task_ids": len(starter_task_ids),
            "starter_task_ids_not_in_tasks": len(starter_task_ids_not_in_tasks),
            "sample": starter_task_ids_not_in_tasks[:10],
        },
    ]

    report = {
        "schema": SCHEMA,
        "derived_only": True,
        "sources": {
            "tasks.json": sha256_file(p("tasks.json")),
            "feed/index.json": sha256_file(p("feed/index.json")),
            "feed/math.json": sha256_file(p("feed/math.json")),
            "feed/physics.json": sha256_file(p("feed/physics.json")),
            "feed/falsification.json": sha256_file(p("feed/falsification.json")),
            "data/work-orders.json": sha256_file(p("data/work-orders.json")),
            "data/work-order-starters.json": sha256_file(p("data/work-order-starters.json")),
            "data/t2-actions.json": sha256_file(p("data/t2-actions.json")),
            "data/five-board-recognition.json": sha256_file(p("data/five-board-recognition.json")),
        },
        "definition": {
            "obstructions": "concrete invariant violations (duplicate id, dangling ref, index/detail mismatch, stale hash)",
            "joint_gaps": "non-fatal set differences between independently derived layers; d2-shaped visibility, not a verdict",
            "mutates_credit": False,
        },
        "summary": {
            "obstructions": len(obstructions),
            "invariant_checks": 8,
            "duplicate_layers_checked": len(dup_checks),
            "feed_index_registers_checked": len(feed_index_checks),
            "starter_ref_errors": len(starter_ref_errors),
            "dangling_work_order_refs": len(dangling_wo),
            "five_board_sources_checked": len(source_hashes),
            "five_board_hash_mismatches": sum(1 for s in source_hashes if not s["match"]),
            "math_tasks": len(task_id_set),
            "math_feed_cards": len(feed_math_ids),
            "work_orders": len(orders),
            "starters": len(starters),
        },
        "feed_index_checks": feed_index_checks,
        "five_board_sources": source_hashes,
        "work_orders_without_starter": wo_without_starter,
        "starter_reference_errors": starter_ref_errors[:50],
        "joint_gaps": joint_gaps,
        "obstructions": obstructions,
    }
    return report


def canonical_bytes(report):
    return (json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _write(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def _make_fixture(td, poison=False):
    os.makedirs(os.path.join(td, "data"))
    os.makedirs(os.path.join(td, "feed"))
    tasks = {"cards": [
        {"task_id": "R1/A", "row_id": "R1", "state": "ADMISSIBLE"},
        {"task_id": "R2/B", "row_id": "R2", "state": "MATERIAL_DEBT"},
    ]}
    _write(os.path.join(td, "tasks.json"), tasks)
    feed_by_reg = {
        "math": {"cards": [{"card_id": "R1/A", "state": "ADMISSIBLE"}]},
        "physics": {"cards": []},
        "falsification": {"cards": []},
    }
    counts = {r: {"cards": len(feed_by_reg[r]["cards"]),
                  "states": dict(Counter(c["state"] for c in feed_by_reg[r]["cards"]))}
              for r in REGISTERS}
    if poison:
        counts["math"]["cards"] = 99
    _write(os.path.join(td, "feed", "index.json"), {
        "registers": counts, "total_cards": 1})
    for reg, doc in feed_by_reg.items():
        _write(os.path.join(td, "feed", reg + ".json"), doc)
    orders = {"orders": [
        {"id": "WO-1", "task_id": "R1/A", "row_id": "R1", "slot_id": "A", "kind": "A-artifact"},
        {"id": "WO-2", "task_id": None, "row_id": None, "slot_id": None, "kind": "C-ratify-queue"},
    ]}
    _write(os.path.join(td, "data", "work-orders.json"), orders)
    starters = {"entries": [
        {"id": "WO-1", "source": "work_order", "group": "A-artifact",
         "task_id": "R1/A", "row_id": "R1", "slot_id": "A"},
    ]}
    if poison:
        starters["entries"].append({
            "id": "WO-404", "source": "work_order", "group": "A-artifact",
            "task_id": "R1/A", "row_id": "R1", "slot_id": "A"})
    _write(os.path.join(td, "data", "work-order-starters.json"), starters)
    _write(os.path.join(td, "data", "t2-actions.json"), {"actions": [], "supplementary_actions": []})
    src_path = os.path.join(td, "data", "dummy.json")
    _write(src_path, {"x": 1})
    h = hashlib.sha256(open(src_path, "rb").read()).hexdigest()
    if poison:
        h = "0" * 64
    _write(os.path.join(td, "data", "five-board-recognition.json"), {
        "sources": {"data/dummy.json": {"sha256": h}}})


def run_selftest():
    with tempfile.TemporaryDirectory() as td:
        _make_fixture(td, poison=False)
        rep = build_report(td)
        assert rep["summary"]["obstructions"] == 0, rep["obstructions"]
        assert rep["summary"]["math_tasks"] == 2
        assert len(rep["joint_gaps"]) == 3
        assert canonical_bytes(rep) == canonical_bytes(build_report(td))
    with tempfile.TemporaryDirectory() as td:
        _make_fixture(td, poison=True)
        rep = build_report(td)
        codes = {o["code"] for o in rep["obstructions"]}
        assert "FEED_INDEX_COUNT_MISMATCH" in codes, codes
        assert "STARTER_REFERENCE_MISMATCH" in codes, codes
        assert "FIVE_BOARD_SOURCE_HASH_MISMATCH" in codes, codes
        assert len(rep["obstructions"]) >= 3, rep["obstructions"]
    print("CROSS_LEDGER_SELFTEST PASS")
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
        print("CROSS_LEDGER WROTE %s obstructions=%d gaps=%d" % (
            REPORT_REL, rep["summary"]["obstructions"], len(rep["joint_gaps"])))
        return 0
    if args.check:
        if not os.path.exists(target):
            print("CROSS_LEDGER FAIL missing %s" % REPORT_REL, file=sys.stderr)
            return 1
        if open(target, "rb").read() != out:
            print("CROSS_LEDGER FAIL committed report differs; run --write", file=sys.stderr)
            return 1
        print("CROSS_LEDGER PASS obstructions=%d gaps=%d" % (
            rep["summary"]["obstructions"], len(rep["joint_gaps"])))
        return 0
    sys.stdout.write(out.decode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
