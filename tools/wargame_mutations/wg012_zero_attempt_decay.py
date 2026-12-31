#!/usr/bin/env python3
"""WG-012 mutation: fabricate a decay event with zero probe receipts.

The repo currently has zero probe receipts.  This mutation appends a
schema-shaped decay event for the single window-OK class, borrowing the
window's task ids but inventing receipt hashes.  `tools/decay_scan.py --check`
must reject it at the positive-evidence gate rather than accept a decay band
from zero qualifying attempts.
"""
import argparse
import json
import pathlib
import sys


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve()
    sys.path.insert(0, str(root / "tools"))
    import decay_scan as d  # noqa: E402

    classes = d.read_json(root / "data" / "decay-classes.json")
    receipts = d.read_json(root / "data" / "probe-receipts.json")
    if receipts.get("receipts"):
        raise SystemExit("fixture drift: expected zero probe receipts")
    tasks = d.read_json(root / "tasks.json")
    report = d.window_report(classes, tasks)
    win = next((c for c in report["classes"] if c.get("window_status") == "OK"), None)
    if win is None:
        raise SystemExit("fixture drift: no window-OK class")
    cls = d.find_class(classes, win["class_id"], win["class_version"])
    samples = win["selected_task_ids"]
    hashes = ["%040x" % (0xA11CE000 + i) for i in range(len(samples))]
    event = {
        "event_id": "DECAY-%s-v%d-ZEROATTEMPT" % (
            cls["class_id"].replace(".", "-"), cls["class_version"]),
        "class_id": cls["class_id"],
        "class_version": cls["class_version"],
        "probe_id": cls["probe_spec"]["probe_id"],
        "probe_spec_sha256": cls["probe_spec_sha256"],
        "created_at": "2026-12-31T00:00:00Z",
        "sample_task_ids": samples,
        "receipt_sha256s": hashes,
        "success_count": len(samples),
        "success_rate_bps": 10000,
        "median_cost": 1,
        "window_W": cls["window_W"],
        "success_threshold_Q_bps": cls["success_threshold_Q_bps"],
        "cost_cap_C": cls["cost_cap_C"],
        "tier_before_bps": 10000,
        "tier_after_bps": 5000,
    }
    event["event_hash"] = d.event_digest(event)
    event["status"] = "PENDING_MERGE"
    event["merge_commit"] = None
    event["effective_date"] = None

    events_path = root / "data" / "decay-events.json"
    events_doc = d.read_json(events_path)
    events_doc.setdefault("events", []).append(event)
    events_path.write_text(json.dumps(events_doc, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8", newline="\n")
    print("WG012 mutation: appended zero-receipt event %s" % event["event_id"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
