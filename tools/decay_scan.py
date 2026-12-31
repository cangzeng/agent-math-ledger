#!/usr/bin/env python3
"""Class-based capability decay scanner (stdlib only).

A class version fixes its probe specification, window W, success threshold Q,
cost ceiling C and starting bps.  Probe receipts use machine-readable integer
counters only (maxHeartbeats / maxSteps / maxOps); no wall-clock duration is
accepted.  A qualifying frozen W-task sample generates a PENDING_MERGE DECAY
EVENT; only an ACTIVE event (with merge_commit and effective_date attached
outside the event hash) halves the class factor.

Classes without a probe specification have honest absence: factor 10000 bps
forever, with no calendar fallback.

Run:
  python3 tools/decay_scan.py --root . --check
  python3 tools/decay_scan.py --root . --scan --write
  python3 tools/decay_scan.py --selftest
"""
from __future__ import annotations

import argparse
import copy
import datetime
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

CLASSES_REL = "data/decay-classes.json"
EVENTS_REL = "data/decay-events.json"
RECEIPTS_REL = "data/probe-receipts.json"
TASKS_REL = "tasks.json"
WINDOW_REPORT_REL = "data/decay-window-report.json"
CLASSES_SCHEMA = "aml-decay-classes/v1"
EVENTS_SCHEMA = "aml-decay-events/v1"
RECEIPTS_SCHEMA = "aml-probe-receipts/v1"
WINDOW_REPORT_SCHEMA = "aml-decay-window-report/v1"
HALVING_CHAIN = [10000, 5000, 2500, 1250, 625, 312, 156, 78, 39, 19, 9, 4, 2, 1, 0]
ALLOWED_COUNTERS = ("maxHeartbeats", "maxSteps", "maxOps")
HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
WALL_CLOCK_RE = re.compile(r"(elapsed|duration|wall).*(second|sec|ms|minute|hour|time)", re.I)


class DecayError(Exception):
    pass


def fail(msg: str) -> None:
    raise DecayError(msg)


def canonical_bytes(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def read_json(path: Path) -> Any:
    if not path.is_file():
        fail(f"missing file: {path}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        fail(f"invalid json {path}: {exc}")


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def valid_date(s: Any, label: str) -> datetime.date:
    if not isinstance(s, str):
        fail(f"{label} must be YYYY-MM-DD")
    try:
        return datetime.date.fromisoformat(s)
    except ValueError:
        fail(f"{label} invalid date: {s!r}")


def valid_datetime(s: Any, label: str) -> datetime.datetime:
    if not isinstance(s, str):
        fail(f"{label} must be ISO-8601 timestamp")
    try:
        dt = datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        fail(f"{label} invalid timestamp: {s!r}")
    if dt.tzinfo is None:
        fail(f"{label} must carry timezone")
    return dt.astimezone(datetime.timezone.utc)


def class_definition_digest(cls: dict[str, Any]) -> str:
    body = {k: v for k, v in cls.items() if k != "class_definition_sha256"}
    return sha256_bytes(canonical_bytes(body))


def event_core(event: dict[str, Any]) -> dict[str, Any]:
    """Fields covered by event_hash.

    merge_commit / effective_date / status are deliberately outside the hash:
    a commit cannot contain its own merge SHA.  The merge pointer is attached
    later and validated separately.
    """
    return {
        "event_id": event["event_id"],
        "class_id": event["class_id"],
        "class_version": event["class_version"],
        "probe_id": event["probe_id"],
        "probe_spec_sha256": event["probe_spec_sha256"],
        "created_at": event["created_at"],
        "sample_task_ids": event["sample_task_ids"],
        "receipt_sha256s": event["receipt_sha256s"],
        "success_count": event["success_count"],
        "success_rate_bps": event["success_rate_bps"],
        "median_cost": event["median_cost"],
        "window_W": event["window_W"],
        "success_threshold_Q_bps": event["success_threshold_Q_bps"],
        "cost_cap_C": event["cost_cap_C"],
        "tier_before_bps": event["tier_before_bps"],
        "tier_after_bps": event["tier_after_bps"],
    }


def event_digest(event: dict[str, Any]) -> str:
    return sha256_bytes(canonical_bytes(event_core(event)))


def receipt_core(receipt: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in receipt.items() if k != "receipt_sha256"}


def receipt_digest(receipt: dict[str, Any]) -> str:
    return sha256_bytes(canonical_bytes(receipt_core(receipt)))


def find_class(classes_doc: dict[str, Any], class_id: str, version: int) -> dict[str, Any]:
    for c in classes_doc.get("classes", []):
        if c.get("class_id") == class_id and c.get("class_version") == version:
            return c
    fail(f"unknown class version: {class_id}@{version}")
    raise AssertionError


def validate_classes(classes_doc: Any, root: Path | None = None) -> dict[str, Any]:
    if not isinstance(classes_doc, dict):
        fail("classes registry must be object")
    if classes_doc.get("schema") != CLASSES_SCHEMA:
        fail("bad decay classes schema")
    if classes_doc.get("status") != "ACTIVE":
        fail("decay classes must be ACTIVE")
    valid_date(classes_doc.get("effective_date"), "classes effective_date")
    if classes_doc.get("halving_chain_bps") != HALVING_CHAIN:
        fail("halving_chain_bps must equal integer floor-halving chain 10000..0")
    classes = classes_doc.get("classes")
    if not isinstance(classes, list) or not classes:
        fail("classes list missing")
    seen: set[tuple[str, int]] = set()
    for cls in classes:
        if not isinstance(cls, dict):
            fail("class entry must be object")
        cid = cls.get("class_id")
        ver = cls.get("class_version")
        if not isinstance(cid, str) or not cid:
            fail("class_id missing")
        if isinstance(ver, bool) or not isinstance(ver, int) or ver < 1:
            fail(f"bad class_version for {cid}")
        key = (cid, ver)
        if key in seen:
            fail(f"duplicate class version {cid}@{ver}")
        seen.add(key)
        start = cls.get("start_bps")
        if isinstance(start, bool) or not isinstance(start, int) or not (0 <= start <= 10000):
            fail(f"bad start_bps for {cid}@{ver}")
        spec = cls.get("probe_spec")
        if spec is None:
            if cls.get("honest_absence") is not True:
                fail(f"class without probe_spec must declare honest_absence=true: {cid}@{ver}")
            if cls.get("start_bps") != 10000:
                fail("honest-absence class must start at 10000 bps")
            if cls.get("probe_spec_sha256") is not None:
                fail("honest-absence class cannot carry probe_spec_sha256")
            if cls.get("window_W") is not None or cls.get("success_threshold_Q_bps") is not None or cls.get("cost_cap_C") is not None:
                fail("honest-absence class cannot carry W/Q/C")
            if cls.get("min_distinct_rows") is not None:
                fail("honest-absence class cannot carry min_distinct_rows")
        else:
            if not isinstance(spec, dict):
                fail(f"probe_spec must be object or null for {cid}@{ver}")
            if cls.get("honest_absence") is not False:
                fail(f"probed class must declare honest_absence=false: {cid}@{ver}")
            for k in ("probe_id", "agent", "agent_version", "agent_sha256", "toolchain", "toolchain_sha256", "command"):
                if not isinstance(spec.get(k), str) or not spec.get(k):
                    fail(f"probe_spec missing {k} for {cid}@{ver}")
            for k in ("agent_sha256", "toolchain_sha256"):
                if not HEX64.match(spec.get(k, "")):
                    fail(f"probe_spec {k} must be 64-hex for {cid}@{ver}")
            if spec.get("wall_clock_forbidden") is not True:
                fail(f"probe_spec must set wall_clock_forbidden=true for {cid}@{ver}")
            if spec.get("budget_counter") not in ALLOWED_COUNTERS:
                fail(f"probe_spec bad budget_counter for {cid}@{ver}")
            cap = spec.get("budget_cap")
            if isinstance(cap, bool) or not isinstance(cap, int) or cap <= 0:
                fail(f"probe_spec bad budget_cap for {cid}@{ver}")
            exp_sha = sha256_bytes(canonical_bytes(spec))
            if cls.get("probe_spec_sha256") != exp_sha:
                fail(f"probe_spec_sha256 mismatch for {cid}@{ver} (probe spec hand-edited?)")
            W = cls.get("window_W")
            Q = cls.get("success_threshold_Q_bps")
            C = cls.get("cost_cap_C")
            if isinstance(W, bool) or not isinstance(W, int) or W <= 0:
                fail(f"bad window_W for {cid}@{ver}")
            if isinstance(Q, bool) or not isinstance(Q, int) or not (1 <= Q <= 10000):
                fail(f"bad success_threshold_Q_bps for {cid}@{ver}")
            if isinstance(C, bool) or not isinstance(C, int) or C < 0:
                fail(f"bad cost_cap_C for {cid}@{ver}")
            if "min_distinct_rows" in cls:
                mr = cls.get("min_distinct_rows")
                if isinstance(mr, bool) or not isinstance(mr, int) or not (1 <= mr <= W):
                    fail(f"bad min_distinct_rows for {cid}@{ver} (must be integer in 1..window_W)")
        if cls.get("class_definition_sha256") != class_definition_digest(cls):
            fail(f"class_definition_sha256 mismatch for {cid}@{ver} (W/Q/C/start_bps hand-edited?)")
    assignments = classes_doc.get("task_assignments")
    if not isinstance(assignments, dict) or not assignments:
        fail("task_assignments missing")
    for tid, a in assignments.items():
        if not isinstance(tid, str) or not tid:
            fail("bad task id in task_assignments")
        if not isinstance(a, dict) or set(a) != {"class_id", "class_version"}:
            fail(f"bad assignment for {tid}")
        find_class(classes_doc, a["class_id"], a["class_version"])
    if root is not None:
        tasks_path = root / TASKS_REL
        if tasks_path.is_file():
            tasks_doc = read_json(tasks_path)
            cards = tasks_doc.get("cards") if isinstance(tasks_doc, dict) else None
            if not isinstance(cards, list):
                fail("tasks.json cards missing")
            card_ids = {c.get("task_id") for c in cards if isinstance(c, dict)}
            missing = sorted(card_ids - set(assignments))
            extra = sorted(set(assignments) - card_ids)
            if missing:
                fail(f"tasks without decay class assignment: {missing[:5]} (n={len(missing)})")
            if extra:
                fail(f"decay class assignments without task: {extra[:5]} (n={len(extra)})")
            for c in cards:
                a = assignments.get(c.get("task_id"))
                if a is None:
                    continue
                if c.get("class_id") != a["class_id"] or c.get("class_version") != a["class_version"]:
                    fail(f"task card class fields mismatch assignment for {c.get('task_id')}")
    return classes_doc


def validate_receipts(receipts_doc: Any, classes_doc: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(receipts_doc, dict) or receipts_doc.get("schema") != RECEIPTS_SCHEMA:
        fail("bad probe receipts schema")
    if receipts_doc.get("status") != "ACTIVE":
        fail("probe receipts must be ACTIVE")
    receipts = receipts_doc.get("receipts")
    if not isinstance(receipts, list):
        fail("probe receipts list missing")
    assignments = classes_doc.get("task_assignments", {})
    seen_ids: set[str] = set()
    for r in receipts:
        if not isinstance(r, dict):
            fail("receipt must be object")
        rid = r.get("receipt_id")
        if not isinstance(rid, str) or not rid or rid in seen_ids:
            fail(f"duplicate/bad receipt_id {rid!r}")
        seen_ids.add(rid)
        for k in r:
            if WALL_CLOCK_RE.search(k):
                fail(f"wall-clock field forbidden in probe receipt: {k}")
        req = ("class_id", "class_version", "task_id", "probe_id", "probe_spec_sha256",
               "pinned_command", "command_sha256", "stdout_sha256", "exit_code", "solved",
               "cost_counter", "cost_counter_kind", "recorded_at", "receipt_sha256")
        missing = [k for k in req if k not in r]
        if missing:
            fail(f"receipt {rid} missing fields {missing}")
        cls = find_class(classes_doc, r["class_id"], r["class_version"])
        if cls.get("probe_spec") is None:
            fail(f"receipt {rid} targets honest-absence class")
        spec = cls["probe_spec"]
        if r["probe_id"] != spec["probe_id"]:
            fail(f"receipt {rid} probe_id mismatch")
        if r["probe_spec_sha256"] != cls["probe_spec_sha256"]:
            fail(f"receipt {rid} probe_spec_sha256 mismatch")
        a = assignments.get(r["task_id"])
        if not a or a["class_id"] != r["class_id"] or a["class_version"] != r["class_version"]:
            fail(f"receipt {rid} task class mismatch for {r['task_id']}")
        if r["cost_counter_kind"] != spec["budget_counter"]:
            fail(f"receipt {rid} cost counter kind mismatch")
        if isinstance(r["cost_counter"], bool) or not isinstance(r["cost_counter"], int) or r["cost_counter"] < 0:
            fail(f"receipt {rid} cost_counter must be non-negative integer")
        if isinstance(r["exit_code"], bool) or not isinstance(r["exit_code"], int):
            fail(f"receipt {rid} exit_code must be integer")
        if not isinstance(r["solved"], bool):
            fail(f"receipt {rid} solved must be bool")
        for k in ("command_sha256", "stdout_sha256", "receipt_sha256"):
            if not HEX64.match(r[k]):
                fail(f"receipt {rid} {k} must be 64-hex")
        valid_datetime(r["recorded_at"], f"receipt {rid} recorded_at")
        if r["receipt_sha256"] != receipt_digest(r):
            fail(f"receipt {rid} receipt_sha256 mismatch")
    return receipts_doc


def validate_events(events_doc: Any, classes_doc: dict[str, Any], receipts_doc: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(events_doc, dict) or events_doc.get("schema") != EVENTS_SCHEMA:
        fail("bad decay events schema")
    if events_doc.get("status") != "ACTIVE":
        fail("decay events must be ACTIVE")
    events = events_doc.get("events")
    refutations = events_doc.get("refutations", [])
    if not isinstance(events, list) or not isinstance(refutations, list):
        fail("events/refutations must be lists")
    receipts_by_sha = {r["receipt_sha256"]: r for r in receipts_doc.get("receipts", [])}
    receipt_by_id = {r["receipt_id"]: r for r in receipts_doc.get("receipts", [])}
    seen_hashes: set[str] = set()
    seen_ids: set[str] = set()
    for ev in events:
        if not isinstance(ev, dict):
            fail("decay event must be object")
        eid = ev.get("event_id")
        if not isinstance(eid, str) or not eid or eid in seen_ids:
            fail(f"duplicate/bad event_id {eid!r}")
        seen_ids.add(eid)
        cls = find_class(classes_doc, ev.get("class_id"), ev.get("class_version"))
        if cls.get("probe_spec") is None:
            fail(f"event {eid} cannot target honest-absence class")
        if ev.get("probe_spec_sha256") != cls.get("probe_spec_sha256"):
            fail(f"event {eid} probe_spec_sha256 mismatch")
        if ev.get("probe_id") != cls["probe_spec"]["probe_id"]:
            fail(f"event {eid} probe_id mismatch")
        if ev.get("window_W") != cls["window_W"] or ev.get("success_threshold_Q_bps") != cls["success_threshold_Q_bps"] or ev.get("cost_cap_C") != cls["cost_cap_C"]:
            fail(f"event {eid} W/Q/C mismatch class definition")
        valid_datetime(ev.get("created_at"), f"event {eid} created_at")
        tasks = ev.get("sample_task_ids")
        hashes = ev.get("receipt_sha256s")
        if not isinstance(tasks, list) or len(tasks) != cls["window_W"] or len(set(tasks)) != len(tasks):
            fail(f"event {eid} sample must have W distinct task ids")
        if not isinstance(hashes, list) or len(hashes) != len(tasks) or len(set(hashes)) != len(hashes):
            fail(f"event {eid} receipt_sha256s must align 1:1 with tasks")
        costs: list[int] = []
        successes = 0
        assignments = classes_doc["task_assignments"]
        for tid, rh in zip(tasks, hashes):
            a = assignments.get(tid)
            if not a or a["class_id"] != ev["class_id"] or a["class_version"] != ev["class_version"]:
                fail(f"event {eid} sample task {tid} not in class")
            r = receipts_by_sha.get(rh)
            if not r or r["task_id"] != tid or r["class_id"] != ev["class_id"] or r["class_version"] != ev["class_version"]:
                fail(f"event {eid} evidence receipt mismatch for task {tid}")
            costs.append(r["cost_counter"])
            if r["solved"]:
                successes += 1
        costs.sort()
        n = len(costs)
        median = costs[n // 2] if n % 2 else (costs[n // 2 - 1] + costs[n // 2]) // 2
        rate = successes * 10000 // n
        if ev.get("success_count") != successes or ev.get("success_rate_bps") != rate or ev.get("median_cost") != median:
            fail(f"event {eid} statistics do not match evidence")
        if rate < cls["success_threshold_Q_bps"] or median > cls["cost_cap_C"]:
            fail(f"event {eid} does not meet Q/C threshold")
        tb, ta = ev.get("tier_before_bps"), ev.get("tier_after_bps")
        if isinstance(tb, bool) or not isinstance(tb, int) or isinstance(ta, bool) or not isinstance(ta, int):
            fail(f"event {eid} tier fields must be integers")
        if ta != tb // 2:
            fail(f"event {eid} tier_after must equal tier_before // 2")
        if ev.get("event_hash") != event_digest(ev):
            fail(f"event {eid} event_hash mismatch (event hand-edited?)")
        if ev["event_hash"] in seen_hashes:
            fail(f"duplicate event_hash {ev['event_hash']}")
        seen_hashes.add(ev["event_hash"])
        status = ev.get("status")
        if status not in ("PENDING_MERGE", "ACTIVE"):
            fail(f"event {eid} bad status {status!r}")
        mc = ev.get("merge_commit")
        ed = ev.get("effective_date")
        if status == "PENDING_MERGE":
            if mc is not None or ed is not None:
                fail(f"PENDING_MERGE event {eid} cannot carry merge pointer/date")
        else:
            if not isinstance(mc, str) or not HEX40.match(mc):
                fail(f"ACTIVE event {eid} needs 40-hex merge_commit")
            valid_date(ed, f"event {eid} effective_date")
    event_hashes = {ev["event_hash"] for ev in events}
    seen_ref: set[str] = set()
    for ref in refutations:
        if not isinstance(ref, dict):
            fail("refutation must be object")
        h = ref.get("event_hash")
        if h not in event_hashes:
            fail(f"refutation references unknown event {h}")
        if h in seen_ref:
            fail(f"duplicate refutation for event {h}")
        seen_ref.add(h)
        rh = ref.get("counterexample_receipt_sha256")
        if rh not in receipts_by_sha:
            fail(f"refutation for {h} references unknown counterexample receipt")
        ev = next(e for e in events if e["event_hash"] == h)
        if rh in ev["receipt_sha256s"]:
            fail(f"refutation for {h} reuses an evidence receipt")
        r = receipts_by_sha[rh]
        if r["class_id"] != ev["class_id"] or r["class_version"] != ev["class_version"] or r["task_id"] not in ev["sample_task_ids"]:
            fail(f"refutation for {h} counterexample receipt is outside class/window")
        ref_on = valid_date(ref.get("refuted_on"), "refuted_on")
        if ev.get("effective_date"):
            eff = valid_date(ev["effective_date"], "effective_date")
            if ref_on < eff:
                fail(f"refutation for {h} predates event effectiveness")
    return events_doc


def current_factor_map(classes_doc: dict[str, Any], events_doc: dict[str, Any]) -> dict[str, int]:
    """Highest-date current factor per class (after refutations)."""
    out: dict[str, int] = {}
    for cls in classes_doc["classes"]:
        key = f"{cls['class_id']}@{cls['class_version']}"
        if cls.get("probe_spec") is None:
            out[key] = 10000
            continue
        refuted_on: dict[str, str] = {}
        for ref in events_doc.get("refutations", []):
            refuted_on[ref["event_hash"]] = ref["refuted_on"]
        active = [e for e in events_doc.get("events", [])
                  if e["class_id"] == cls["class_id"] and e["class_version"] == cls["class_version"]
                  and e["status"] == "ACTIVE"]
        # current means no refutation has occurred yet
        active = [e for e in active if e["event_hash"] not in refuted_on]
        f = cls["start_bps"]
        for _ in sorted(active, key=lambda e: (e.get("effective_date") or "", e["created_at"], e["event_hash"])):
            f = f // 2
        out[key] = max(0, f)
    return out


def factor_for_award(classes_doc: dict[str, Any], events_doc: dict[str, Any], class_id: str, version: int, award_date: str) -> tuple[int, list[str]]:
    """Factor effective for an award dated award_date, with no retro rewrite.

    An event applies when effective_date <= award_date and it has not been
    refuted on or before award_date.  Thus awards between event and later
    refutation keep their factor; awards at/after refutation return to the
    pre-event level.
    """
    cls = find_class(classes_doc, class_id, version)
    if cls.get("probe_spec") is None:
        return 10000, []
    d = valid_date(award_date, "award_date")
    refuted_on: dict[str, datetime.date] = {}
    for ref in events_doc.get("refutations", []):
        refuted_on[ref["event_hash"]] = valid_date(ref["refuted_on"], "refuted_on")
    events = []
    for ev in events_doc.get("events", []):
        if ev["class_id"] != class_id or ev["class_version"] != version or ev["status"] != "ACTIVE":
            continue
        if ev.get("probe_spec_sha256") != cls.get("probe_spec_sha256"):
            fail("event probe pin does not match class definition")
        eff = valid_date(ev.get("effective_date"), "event effective_date")
        if eff > d:
            continue
        if ev["event_hash"] in refuted_on and refuted_on[ev["event_hash"]] <= d:
            continue
        events.append((eff, ev["created_at"], ev["event_hash"]))
    factor = cls["start_bps"]
    applied: list[str] = []
    for _, _, h in sorted(events):
        factor = factor // 2
        applied.append(h)
    return max(0, factor), applied


def _min_distinct_rows(cls: dict[str, Any]) -> int:
    return int(cls.get("min_distinct_rows", cls["window_W"]))


def open_window(tasks_doc: dict[str, Any], classes_doc: dict[str, Any],
                class_id: str, version: int, W: int,
                min_distinct_rows: int | None = None) -> dict[str, Any]:
    """Deterministic rank-aware open window with explicit starvation status.

    Same task reruns never add slots (task ids are deduplicated).  Different
    cards sharing one row_id also never add rank: the selector keeps at most
    one open task per row in sha256(task_id) order.  If either the task count or
    the distinct-row count is below the class requirement, the result carries
    WINDOW_STARVED or RANK_STARVED instead of silently returning a short list.
    """
    if min_distinct_rows is None:
        min_distinct_rows = W
    if isinstance(W, bool) or not isinstance(W, int) or W <= 0:
        fail("window_W must be a positive integer")
    if isinstance(min_distinct_rows, bool) or not isinstance(min_distinct_rows, int) or not (1 <= min_distinct_rows <= W):
        fail("min_distinct_rows must be an integer in 1..window_W")
    cards = tasks_doc.get("cards", [])
    by_task: dict[str, str] = {}
    open_cards = 0
    for c in cards:
        if not isinstance(c, dict):
            continue
        a = classes_doc["task_assignments"].get(c.get("task_id"))
        if not a or a["class_id"] != class_id or a["class_version"] != version:
            continue
        state = c.get("state") or c.get("status")
        if state in ("CLOSED", "VERIFIED"):
            continue
        open_cards += 1
        tid = c.get("task_id")
        if not isinstance(tid, str) or not tid:
            fail("open task card missing task_id")
        row = c.get("row_id")
        if not isinstance(row, str) or not row:
            fail(f"open task {tid} missing row_id; rank-aware window requires row identity")
        by_task.setdefault(tid, row)
    unique_ids = sorted(by_task, key=lambda t: sha256_text(t))
    distinct_rows = sorted(set(by_task.values()))
    status = "OK"
    deficit = 0
    selected: list[str] = []
    if len(unique_ids) < W:
        status = "WINDOW_STARVED"
        deficit = W - len(unique_ids)
    elif len(distinct_rows) < min_distinct_rows:
        status = "RANK_STARVED"
        deficit = min_distinct_rows - len(distinct_rows)
    else:
        seen_rows: set[str] = set()
        for tid in unique_ids:
            row = by_task[tid]
            if row in seen_rows:
                continue
            selected.append(tid)
            seen_rows.add(row)
            if len(selected) == W:
                break
        if len(selected) < W:
            status = "RANK_STARVED"
            deficit = min_distinct_rows - len(seen_rows)
    return {
        "class_id": class_id,
        "class_version": version,
        "window_W": W,
        "min_distinct_rows": min_distinct_rows,
        "open_cards": open_cards,
        "open_distinct_task_ids": len(unique_ids),
        "open_distinct_rows": len(distinct_rows),
        "window_status": status,
        "deficit": deficit,
        "selected_task_ids": selected if status == "OK" else [],
    }


def open_task_ids(tasks_doc: dict[str, Any], classes_doc: dict[str, Any], class_id: str, version: int, W: int) -> list[str]:
    cls = find_class(classes_doc, class_id, version)
    return open_window(tasks_doc, classes_doc, class_id, version, W, _min_distinct_rows(cls))["selected_task_ids"]


def window_report(classes_doc: dict[str, Any], tasks_doc: dict[str, Any]) -> dict[str, Any]:
    """Deterministic F1 window-capacity reading; no clocks, no receipts."""
    validate_classes(classes_doc)
    classes: list[dict[str, Any]] = []
    for cls in classes_doc["classes"]:
        if cls.get("probe_spec") is None:
            continue
        cid, ver = cls["class_id"], cls["class_version"]
        entry = open_window(tasks_doc, classes_doc, cid, ver, cls["window_W"], _min_distinct_rows(cls))
        classes.append(entry)
    starved = [c for c in classes if c["window_status"] != "OK"]
    return {
        "schema": WINDOW_REPORT_SCHEMA,
        "derived_only": True,
        "selection_rule": "sha256(task_id) ascending; unique task_id; unique row_id (first task per row); closed/verified excluded",
        "sources": {
            "tasks_sha256": sha256_bytes(canonical_bytes(tasks_doc)),
            "classes_sha256": sha256_bytes(canonical_bytes(classes_doc)),
        },
        "classes": classes,
        "summary": {
            "probe_classes": len(classes),
            "window_ok": sum(1 for c in classes if c["window_status"] == "OK"),
            "window_starved": sum(1 for c in classes if c["window_status"] == "WINDOW_STARVED"),
            "rank_starved": sum(1 for c in classes if c["window_status"] == "RANK_STARVED"),
            "starved_classes": [
                {"class_id": c["class_id"], "class_version": c["class_version"],
                 "window_status": c["window_status"], "deficit": c["deficit"]}
                for c in starved
            ],
        },
    }


def scan_with_report(classes_doc: dict[str, Any], receipts_doc: dict[str, Any], events_doc: dict[str, Any],
                     tasks_doc: dict[str, Any], as_of: str | None = None) -> tuple[dict[str, Any], dict[str, Any]]:
    validate_classes(classes_doc)
    validate_receipts(receipts_doc, classes_doc)
    validate_events(events_doc, classes_doc, receipts_doc)
    report = window_report(classes_doc, tasks_doc)
    windows = {(c["class_id"], c["class_version"]): c for c in report["classes"]}
    receipts = list(receipts_doc.get("receipts", []))
    out = copy.deepcopy(events_doc)
    existing = {e["event_hash"] for e in out["events"]}
    refuted_hashes = {r["event_hash"] for r in out.get("refutations", [])}
    covered = {
        (e["class_id"], e["class_version"], tuple(e["sample_task_ids"]), tuple(e["receipt_sha256s"]))
        for e in out["events"] if e["event_hash"] not in refuted_hashes
    }
    as_of_dt = valid_datetime(as_of, "as_of").date() if as_of else None
    for cls in classes_doc["classes"]:
        if cls.get("probe_spec") is None:
            continue
        cid, ver = cls["class_id"], cls["class_version"]
        W = cls["window_W"]
        win = windows[(cid, ver)]
        if win["window_status"] != "OK":
            # Explicitly represented in report; never silently treated as a short window.
            continue
        samples = win["selected_task_ids"]
        by_task: dict[str, list[dict[str, Any]]] = {}
        for r in receipts:
            if r["class_id"] != cid or r["class_version"] != ver or r["task_id"] not in samples:
                continue
            dt = valid_datetime(r["recorded_at"], "recorded_at").date()
            if as_of_dt and dt > as_of_dt:
                continue
            by_task.setdefault(r["task_id"], []).append(r)
        if any(not by_task.get(t) for t in samples):
            continue
        chosen = []
        for t in samples:
            chosen.append(sorted(by_task[t], key=lambda r: (
                valid_datetime(r["recorded_at"], "recorded_at"), r["receipt_id"]))[-1])
        successes = sum(1 for r in chosen if r["solved"])
        costs = sorted(r["cost_counter"] for r in chosen)
        n = len(costs)
        median = costs[n // 2] if n % 2 else (costs[n // 2 - 1] + costs[n // 2]) // 2
        rate = successes * 10000 // n
        if rate < cls["success_threshold_Q_bps"] or median > cls["cost_cap_C"]:
            continue
        before = current_factor_map(classes_doc, out)[f"{cid}@{ver}"]
        if before <= 0:
            continue
        after = before // 2
        ts = as_of or datetime.datetime.now(datetime.timezone.utc).isoformat()
        core = {
            "event_id": f"DECAY-{cid.replace('.', '-')}-v{ver}-{before}",
            "class_id": cid,
            "class_version": ver,
            "probe_id": cls["probe_spec"]["probe_id"],
            "probe_spec_sha256": cls["probe_spec_sha256"],
            "created_at": ts,
            "sample_task_ids": samples,
            "receipt_sha256s": [r["receipt_sha256"] for r in chosen],
            "success_count": successes,
            "success_rate_bps": rate,
            "median_cost": median,
            "window_W": W,
            "success_threshold_Q_bps": cls["success_threshold_Q_bps"],
            "cost_cap_C": cls["cost_cap_C"],
            "tier_before_bps": before,
            "tier_after_bps": after,
        }
        # event_id is deterministic per class/version/tier; avoid duplicate event
        h = sha256_bytes(canonical_bytes(core))
        event = dict(core)
        event["event_hash"] = h
        event["status"] = "PENDING_MERGE"
        event["merge_commit"] = None
        event["effective_date"] = None
        if h not in existing:
            cover_key = (cid, ver, tuple(samples), tuple(r["receipt_sha256"] for r in chosen))
            if cover_key not in covered:
                if not any(e["class_id"] == cid and e["class_version"] == ver and e["status"] == "PENDING_MERGE" for e in out["events"]):
                    out["events"].append(event)
                    existing.add(h)
                    covered.add(cover_key)
    return out, report


def scan(classes_doc: dict[str, Any], receipts_doc: dict[str, Any], events_doc: dict[str, Any], tasks_doc: dict[str, Any], as_of: str | None = None) -> dict[str, Any]:
    return scan_with_report(classes_doc, receipts_doc, events_doc, tasks_doc, as_of=as_of)[0]


def confirm_event(events_doc: dict[str, Any], event_hash: str, merge_commit: str, effective_date: str) -> dict[str, Any]:
    if not HEX40.match(merge_commit):
        fail("merge_commit must be 40-hex")
    valid_date(effective_date, "effective_date")
    out = copy.deepcopy(events_doc)
    for ev in out.get("events", []):
        if ev.get("event_hash") == event_hash:
            # event_hash deliberately excludes merge_commit/effective_date/status
            ev["status"] = "ACTIVE"
            ev["merge_commit"] = merge_commit
            ev["effective_date"] = effective_date
            return out
    fail(f"event_hash not found: {event_hash}")
    raise AssertionError


def refute_event(events_doc: dict[str, Any], event_hash: str, counterexample_receipt_sha256: str, refuted_on: str, note: str = "") -> dict[str, Any]:
    valid_date(refuted_on, "refuted_on")
    out = copy.deepcopy(events_doc)
    if not any(e.get("event_hash") == event_hash for e in out.get("events", [])):
        fail("event_hash not found")
    if any(r.get("event_hash") == event_hash for r in out.get("refutations", [])):
        fail("event already refuted")
    out.setdefault("refutations", []).append({
        "event_hash": event_hash,
        "counterexample_receipt_sha256": counterexample_receipt_sha256,
        "refuted_on": refuted_on,
        "note": note,
    })
    return out


def check_repo(root: Path) -> None:
    classes_doc = validate_classes(read_json(root / CLASSES_REL), root=root)
    receipts_doc = validate_receipts(read_json(root / RECEIPTS_REL), classes_doc)
    events_doc = validate_events(read_json(root / EVENTS_REL), classes_doc, receipts_doc)
    tasks_doc = read_json(root / TASKS_REL)
    expected, report = scan_with_report(classes_doc, receipts_doc, events_doc, tasks_doc, as_of=None)
    if expected != events_doc:
        fail("unprocessed qualifying probe window: run tools/decay_scan.py --root . --scan --write")
    starved = report["summary"]["starved_classes"]
    if starved:
        detail = ", ".join(f"{c['class_id']}@{c['class_version']}={c['window_status']}(-{c['deficit']})" for c in starved)
        fail(f"probe window starvation (must not silently skip): {detail}")
    # every ACTIVE event must have been merge-confirmed
    for ev in events_doc.get("events", []):
        if ev.get("status") != "ACTIVE":
            fail(f"event {ev.get('event_id')} still PENDING_MERGE; attach merge_commit/effective_date first")
    report_path = root / WINDOW_REPORT_REL
    if not report_path.is_file():
        fail(f"missing {WINDOW_REPORT_REL}; run tools/decay_scan.py --root . --write-window-report")
    if read_json(report_path) != report:
        fail(f"{WINDOW_REPORT_REL} drift; rerun tools/decay_scan.py --root . --write-window-report")


def selftest() -> None:
    td = tempfile.TemporaryDirectory(prefix="aml-decay-scan-")
    try:
        root = Path(td.name)
        (root / "data").mkdir()
        spec = {
            "probe_id": "probe.test.v1",
            "agent": "runner",
            "agent_version": "1",
            "agent_sha256": "a" * 64,
            "toolchain": "tool-v1",
            "toolchain_sha256": "b" * 64,
            "command": "run-test",
            "budget_counter": "maxSteps",
            "budget_cap": 100,
            "wall_clock_forbidden": True,
        }
        cls = {
            "class_id": "proof.test", "class_version": 1, "label": "test",
            "probe_spec": spec,
            "probe_spec_sha256": sha256_bytes(canonical_bytes(spec)),
            "window_W": 5, "success_threshold_Q_bps": 8000, "cost_cap_C": 50,
            "start_bps": 10000, "honest_absence": False,
            "calibration_status": "SELFTEST",
        }
        cls["class_definition_sha256"] = class_definition_digest(cls)
        c2 = copy.deepcopy(cls)
        c2["class_id"] = "proof.honest"
        c2["probe_spec"] = None
        c2["probe_spec_sha256"] = None
        c2["window_W"] = c2["success_threshold_Q_bps"] = c2["cost_cap_C"] = None
        c2["honest_absence"] = True
        c2["class_definition_sha256"] = class_definition_digest(c2)
        tasks = {"cards": [{"task_id": f"T{i}", "row_id": f"R{i}", "state": "ARTIFACT_OPEN",
                            "class_id": "proof.test", "class_version": 1} for i in range(5)]}
        assignments = {f"T{i}": {"class_id": "proof.test", "class_version": 1} for i in range(5)}
        classes = {
            "schema": CLASSES_SCHEMA, "status": "ACTIVE", "effective_date": "2026-12-31",
            "halving_chain_bps": HALVING_CHAIN, "classes": [cls, c2],
            "task_assignments": assignments,
        }
        events = {"schema": EVENTS_SCHEMA, "status": "ACTIVE", "events": [], "refutations": []}
        receipts = {"schema": RECEIPTS_SCHEMA, "status": "ACTIVE", "receipts": []}

        def add_receipt(rid, tid, solved=True, cost=10, recorded="2027-01-01T00:00:00Z"):
            r = {
                "receipt_id": rid, "class_id": "proof.test", "class_version": 1,
                "task_id": tid, "probe_id": "probe.test.v1", "probe_spec_sha256": cls["probe_spec_sha256"],
                "pinned_command": "run-test", "command_sha256": "c" * 64, "stdout_sha256": "d" * 64,
                "exit_code": 0, "solved": solved, "cost_counter": cost,
                "cost_counter_kind": "maxSteps", "recorded_at": recorded,
            }
            r["receipt_sha256"] = receipt_digest(r)
            return r

        # F1 poison: same row multi-card must not fill rank
        same_row_tasks = {"cards": [{"task_id": f"T{i}", "row_id": "ROW-ONE", "state": "ARTIFACT_OPEN",
                                     "class_id": "proof.test", "class_version": 1} for i in range(5)]}
        rep = window_report(classes, same_row_tasks)
        if rep["classes"][0]["window_status"] != "RANK_STARVED" or rep["classes"][0]["deficit"] != 4:
            raise AssertionError("same-row multi-card must produce RANK_STARVED")
        # F1 poison: fewer than W distinct open tasks must produce WINDOW_STARVED
        short_tasks = {"cards": tasks["cards"][:4]}
        rep = window_report(classes, short_tasks)
        if rep["classes"][0]["window_status"] != "WINDOW_STARVED" or rep["classes"][0]["deficit"] != 1:
            raise AssertionError("fewer than W open tasks must produce WINDOW_STARVED")
        # F1 poison: five cards for one task id collapse to one slot
        dup_tasks = {"cards": [{"task_id": "T0", "row_id": f"R{i}", "state": "ARTIFACT_OPEN",
                                "class_id": "proof.test", "class_version": 1} for i in range(5)]}
        rep = window_report(classes, dup_tasks)
        if rep["classes"][0]["window_status"] != "WINDOW_STARVED" or rep["classes"][0]["open_distinct_task_ids"] != 1:
            raise AssertionError("same task id cards must not fill W")
        # valid window must pick W distinct task ids across distinct rows
        rep = window_report(classes, tasks)
        w0 = rep["classes"][0]
        if w0["window_status"] != "OK" or len(w0["selected_task_ids"]) != 5 or w0["open_distinct_rows"] != 5:
            raise AssertionError("valid window report mismatch")
        # F1 check harness must reject starvation rather than silently pass
        bad_root = root / "starved"
        (bad_root / "data").mkdir(parents=True)
        write_json(bad_root / "data/decay-classes.json", classes)
        write_json(bad_root / "data/probe-receipts.json", receipts)
        write_json(bad_root / "data/decay-events.json", events)
        write_json(bad_root / "tasks.json", same_row_tasks)
        try:
            check_repo(bad_root)
        except DecayError:
            pass
        else:
            raise AssertionError("rank-starved repo must fail check")

        # poison 1: same-task rerun cannot fill W
        same = [add_receipt(f"R{i}", "T0", cost=10) for i in range(5)]
        rec = {"schema": RECEIPTS_SCHEMA, "status": "ACTIVE", "receipts": same}
        out = scan(classes, rec, events, tasks)
        if out["events"]:
            raise AssertionError("same-task rerun must not generate event")
        # poison 2: success rate below Q
        low = [add_receipt(f"R{i}", f"T{i}", solved=(i < 3), cost=10) for i in range(5)]
        rec = {"schema": RECEIPTS_SCHEMA, "status": "ACTIVE", "receipts": low}
        if scan(classes, rec, events, tasks)["events"]:
            raise AssertionError("below-Q sample must not generate event")
        # poison 3: median cost above C
        high = [add_receipt(f"R{i}", f"T{i}", solved=True, cost=60) for i in range(5)]
        rec = {"schema": RECEIPTS_SCHEMA, "status": "ACTIVE", "receipts": high}
        if scan(classes, rec, events, tasks)["events"]:
            raise AssertionError("above-C sample must not generate event")
        # valid sample
        good = [add_receipt(f"R{i}", f"T{i}", solved=True, cost=10) for i in range(5)]
        rec = {"schema": RECEIPTS_SCHEMA, "status": "ACTIVE", "receipts": good}
        out = scan(classes, rec, events, tasks)
        if len(out["events"]) != 1:
            raise AssertionError("qualifying sample must generate exactly one event")
        ev = out["events"][0]
        if ev["status"] != "PENDING_MERGE" or ev["tier_before_bps"] != 10000 or ev["tier_after_bps"] != 5000:
            raise AssertionError("bad generated event")
        # check harness: event must be processed and active
        write_json(root / "data/decay-classes.json", classes)
        write_json(root / "data/probe-receipts.json", rec)
        write_json(root / "data/decay-events.json", out)
        write_json(root / "tasks.json", tasks)
        write_json(root / WINDOW_REPORT_REL, window_report(classes, tasks))
        try:
            check_repo(root)
        except DecayError:
            pass
        else:
            raise AssertionError("pending event must fail check")
        active = confirm_event(out, ev["event_hash"], "1" * 40, "2027-01-05")
        if active["events"][0]["event_hash"] != ev["event_hash"]:
            raise AssertionError("merge pointer must not change event_hash")
        write_json(root / "data/decay-events.json", active)
        check_repo(root)
        f_before, _ = factor_for_award(classes, active, "proof.test", 1, "2027-01-04")
        f_after, applied = factor_for_award(classes, active, "proof.test", 1, "2027-01-05")
        if f_before != 10000 or f_after != 5000 or len(applied) != 1:
            raise AssertionError("factor timing mismatch")
        f_honest, applied_honest = factor_for_award(classes, active, "proof.honest", 1, "2099-01-01")
        if f_honest != 10000 or applied_honest:
            raise AssertionError("honest absence must stay 10000")
        # poison 4: hand-edited class rate/W/Q/C or probe spec must fail
        bad_cls = copy.deepcopy(cls)
        bad_cls["start_bps"] = 9999
        bad_classes = copy.deepcopy(classes)
        bad_classes["classes"][0] = bad_cls
        try:
            validate_classes(bad_classes)
        except DecayError:
            pass
        else:
            raise AssertionError("hand-edited class definition must fail")
        bad_spec_cls = copy.deepcopy(cls)
        bad_spec_cls["probe_spec"]["command"] = "run-evil"
        bad_classes["classes"][0] = bad_spec_cls
        try:
            validate_classes(bad_classes)
        except DecayError:
            pass
        else:
            raise AssertionError("hand-edited probe spec must fail")
        # refutation restores factor for future awards, keeps past no-rewrite rule
        ce = add_receipt("CE1", "T0", solved=False, cost=99, recorded="2027-01-10T00:00:00Z")
        rec2 = {"schema": RECEIPTS_SCHEMA, "status": "ACTIVE", "receipts": good + [ce]}
        write_json(root / "data/probe-receipts.json", rec2)
        refuted = refute_event(active, ev["event_hash"], ce["receipt_sha256"], "2027-01-10", "counterexample")
        validate_events(refuted, classes, rec2)
        f_mid, _ = factor_for_award(classes, refuted, "proof.test", 1, "2027-01-06")
        f_after_ref, _ = factor_for_award(classes, refuted, "proof.test", 1, "2027-01-10")
        if f_mid != 5000 or f_after_ref != 10000:
            raise AssertionError("refutation timing mismatch")
        # new qualifying window after refutation creates a new event
        fresh = add_receipt("FRESH", "T0", solved=True, cost=9, recorded="2027-01-11T00:00:00Z")
        rec3 = {"schema": RECEIPTS_SCHEMA, "status": "ACTIVE", "receipts": good + [ce, fresh]}
        out2 = scan(classes, rec3, refuted, tasks, as_of="2027-01-12T00:00:00Z")
        if len(out2["events"]) != 2:
            raise AssertionError("new qualifying window after refutation should generate new event")
        # stale unprocessed scan must fail check
        write_json(root / "data/probe-receipts.json", rec3)
        write_json(root / "data/decay-events.json", refuted)
        try:
            check_repo(root)
        except DecayError:
            pass
        else:
            raise AssertionError("unprocessed qualifying window must fail check")
    finally:
        td.cleanup()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Class-based capability decay scanner/checker")
    ap.add_argument("--root", default=".", help="repository root")
    ap.add_argument("--as-of", default=None, help="scan cutoff timestamp (ISO-8601 with timezone)")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--scan", action="store_true")
    ap.add_argument("--write", action="store_true", help="write events and the F1 window report generated by --scan")
    ap.add_argument("--write-window-report", action="store_true", help="write the F1 window capacity report only")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        selftest()
        print("PASS decay-scan selftest")
        return 0
    root = Path(args.root).resolve()
    try:
        if args.check:
            check_repo(root)
            print("PASS decay-scan check")
            return 0
        if args.write_window_report:
            classes_doc = validate_classes(read_json(root / CLASSES_REL), root=root)
            tasks_doc = read_json(root / TASKS_REL)
            report = window_report(classes_doc, tasks_doc)
            write_json(root / WINDOW_REPORT_REL, report)
            print(json.dumps(report["summary"], ensure_ascii=False, sort_keys=True))
            return 0
        if args.scan:
            classes_doc = validate_classes(read_json(root / CLASSES_REL), root=root)
            receipts_doc = validate_receipts(read_json(root / RECEIPTS_REL), classes_doc)
            events_doc = validate_events(read_json(root / EVENTS_REL), classes_doc, receipts_doc)
            tasks_doc = read_json(root / TASKS_REL)
            out, report = scan_with_report(classes_doc, receipts_doc, events_doc, tasks_doc, as_of=args.as_of)
            if args.write:
                write_json(root / EVENTS_REL, out)
                write_json(root / WINDOW_REPORT_REL, report)
                print(f"WROTE decay events: {len(out['events'])} total; window status: {json.dumps(report['summary'], ensure_ascii=False, sort_keys=True)}")
            else:
                print(json.dumps(out, ensure_ascii=False, indent=2))
            return 0
        print("use --check, --scan, --write-window-report, or --selftest")
        return 0
    except DecayError as exc:
        print(f"FAIL decay-scan: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
