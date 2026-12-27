#!/usr/bin/env python3
"""Derive the non-settling reopenability readings.

This is a read-only view of already-merged ledger sources:

  * rows/: closed rows, final states, and VERIFIED -> FALSIFIED reversals
  * data/external-receipts.json: reproduction receipts
  * data/external-rejections.json: gate rejections kept on record
  * data/claim-events.jsonl: append-only negative event stream
  * data/repair-log.json / data/withdrawals.json: defect/fix-shaped records

It owns no data and changes no row, closure, credit, tier, or receipt.  In
particular it does not enact closure expiry or any reopenability rule; that is
a separate normative question (P2B).  Missing paired timestamps are reported as
UNMEASURED, never rendered as zero latency.

Run:
  python tools/reopenability_readings.py . --write
  python tools/reopenability_readings.py . --check
  python tools/reopenability_readings.py --selftest
  python tools/reopenability_readings.py --poison
"""
import argparse
import datetime
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

SCHEMA = "aml-reopenability-readings/v1"
OUT_REL = "data/reopenability-readings.json"
RECEIPTS_REL = "data/external-receipts.json"
REJECTIONS_REL = "data/external-rejections.json"
CLAIM_EVENTS_REL = "data/claim-events.jsonl"
REPAIR_LOG_REL = "data/repair-log.json"
WITHDRAWALS_REL = "data/withdrawals.json"
TERMINAL_STATES = ("VERIFIED", "FALSIFIED")
REPRODUCTION_LEDGER = "agent-math-ledger"


class CheckError(Exception):
    pass


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def parse_ts(value):
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if len(text) == 10:
        try:
            return datetime.datetime.strptime(text, "%Y-%m-%d").replace(
                tzinfo=datetime.timezone.utc)
        except ValueError:
            return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc)
    return dt


def utc_iso(dt):
    return dt.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def canonical_bytes(obj):
    text = json.dumps(obj, ensure_ascii=False, indent=2) + "\n"
    return text.encode("utf-8")


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_rows(root):
    rows = []
    for path in sorted((Path(root) / "rows").glob("ROW-*.json")):
        doc = load_json(path)
        rows.append((path.name, doc))
    if not rows:
        raise CheckError("no rows/ROW-*.json files found")
    return rows


def row_closure_events(doc):
    """Return terminal state_transition events in history order."""
    return [ev for ev in doc.get("history", [])
            if isinstance(ev, dict)
            and ev.get("event") == "state_transition"
            and ev.get("to") in TERMINAL_STATES]


def row_reversal_events(doc):
    """Return VERIFIED -> FALSIFIED transitions in history order."""
    return [ev for ev in doc.get("history", [])
            if isinstance(ev, dict)
            and ev.get("event") == "state_transition"
            and ev.get("from") == "VERIFIED"
            and ev.get("to") == "FALSIFIED"]


def paired_latency_days(opened, closed):
    a = parse_ts(opened)
    b = parse_ts(closed)
    if a is None or b is None or b < a:
        return None
    return round((b - a).total_seconds() / 86400.0, 6)


def repair_pairs(root):
    """Return (latencies, total_entries, paired_entries) from repair-log."""
    doc = load_json(Path(root) / REPAIR_LOG_REL)
    entries = doc.get("entries", []) if isinstance(doc, dict) else []
    if not isinstance(entries, list):
        raise CheckError("repair-log entries must be a list")
    values = []
    paired = 0
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        opened = entry.get("opened_at") or entry.get("detected_at") or entry.get("found_at")
        closed = entry.get("repaired_at") or entry.get("closed_at") or entry.get("fixed_at")
        days = paired_latency_days(opened, closed)
        if days is not None:
            values.append(days)
            paired += 1
    return values, len(entries), paired


def withdrawal_pairs(root):
    """Return (latencies, total_entries, paired_entries) from withdrawals."""
    doc = load_json(Path(root) / WITHDRAWALS_REL)
    entries = doc.get("withdrawals", []) if isinstance(doc, dict) else []
    if not isinstance(entries, list):
        raise CheckError("withdrawals entries must be a list")
    values = []
    paired = 0
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        opened = entry.get("opened_at") or entry.get("detected_at") or entry.get("found_at")
        closed = entry.get("repaired_at") or entry.get("closed_at") or entry.get("resolved_at")
        days = paired_latency_days(opened, closed)
        if days is not None:
            values.append(days)
            paired += 1
    return values, len(entries), paired


def median(values):
    ordered = sorted(values)
    n = len(ordered)
    if n == 0:
        return None
    mid = n // 2
    if n % 2:
        return round(ordered[mid], 6)
    return round((ordered[mid - 1] + ordered[mid]) / 2.0, 6)


def compute_reading(root):
    root = Path(root)
    rows = load_rows(root)

    closed_rows = []
    state_counts = {"VERIFIED": 0, "FALSIFIED": 0}
    reopened_rows = []
    timestamps = []
    for name, doc in rows:
        state = doc.get("certificate_status", {}).get("state")
        if state in TERMINAL_STATES:
            closed_rows.append(doc.get("row_id") or name[:-5])
            state_counts[state] += 1
            if row_reversal_events(doc):
                reopened_rows.append(doc.get("row_id") or name[:-5])
        for ev in doc.get("history", []):
            if not isinstance(ev, dict):
                continue
            if ev.get("event") == "state_transition":
                ts = parse_ts(ev.get("timestamp"))
                if ts is not None:
                    timestamps.append(ts)

    receipts_doc = load_json(root / RECEIPTS_REL)
    receipts = receipts_doc.get("receipts", []) if isinstance(receipts_doc, dict) else []
    if not isinstance(receipts, list):
        raise CheckError("external-receipts receipts must be a list")
    reproduction_by_ledger = {}
    reproduction_actors = set()
    reproduction_total = 0
    for receipt in receipts:
        if not isinstance(receipt, dict) or receipt.get("kind") != "reproduction":
            continue
        reproduction_total += 1
        ledger = receipt.get("ledger") or "unknown"
        reproduction_by_ledger[ledger] = reproduction_by_ledger.get(ledger, 0) + 1
        actor = receipt.get("actor")
        if isinstance(actor, str) and actor.strip():
            reproduction_actors.add(actor.strip())
        ts = parse_ts(receipt.get("recorded_at"))
        if ts is not None:
            timestamps.append(ts)

    rejections_doc = load_json(root / REJECTIONS_REL)
    rejections = rejections_doc.get("rejections", []) if isinstance(rejections_doc, dict) else []
    if not isinstance(rejections, list):
        raise CheckError("external-rejections rejections must be a list")
    rejection_by_state = {}
    for entry in rejections:
        state = entry.get("state") if isinstance(entry, dict) else None
        key = state if isinstance(state, str) and state.strip() else "unknown"
        rejection_by_state[key] = rejection_by_state.get(key, 0) + 1
        if isinstance(entry, dict):
            ts = parse_ts(entry.get("closed_at")) or parse_ts(entry.get("recorded_at"))
            if ts is not None:
                timestamps.append(ts)

    claim_events = []
    claim_path = root / CLAIM_EVENTS_REL
    for line in claim_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            ev = json.loads(line)
        except ValueError as exc:
            raise CheckError("invalid claim-events JSONL: %s" % exc)
        if not isinstance(ev, dict):
            raise CheckError("claim-event line must be a JSON object")
        claim_events.append(ev)
        ts = parse_ts(ev.get("timestamp"))
        if ts is not None:
            timestamps.append(ts)
    claim_types = {}
    for ev in claim_events:
        key = ev.get("type") if isinstance(ev.get("type"), str) else "unknown"
        claim_types[key] = claim_types.get(key, 0) + 1

    repair_values, repair_total, repair_paired = repair_pairs(root)
    withdrawal_values, withdrawal_total, withdrawal_paired = withdrawal_pairs(root)
    latency_values = repair_values + withdrawal_values
    paired_total = repair_paired + withdrawal_paired
    if latency_values:
        latency_metric = {
            "status": "MEASURED",
            "value_days": median(latency_values),
            "unit": "days",
            "aggregate": "median",
            "n_paired": len(latency_values),
            "min_days": round(min(latency_values), 6),
            "max_days": round(max(latency_values), 6),
            "required_fields": ["defect_id", "defect_opened_at", "defect_repaired_at"],
            "source_counts": {
                "repair_log_entries": repair_total,
                "repair_log_with_paired_timestamps": repair_paired,
                "withdrawal_entries": withdrawal_total,
                "withdrawal_with_paired_timestamps": withdrawal_paired,
            },
            "reason": "Measured from paired opened_at/repaired_at fields in repair-log or withdrawals; no missing pair is zero-filled.",
        }
    else:
        latency_metric = {
            "status": "UNMEASURED",
            "value_days": None,
            "unit": "days",
            "aggregate": "median",
            "n_paired": 0,
            "required_fields": ["defect_id", "defect_opened_at", "defect_repaired_at"],
            "source_counts": {
                "repair_log_entries": repair_total,
                "repair_log_with_paired_timestamps": repair_paired,
                "withdrawal_entries": withdrawal_total,
                "withdrawal_with_paired_timestamps": withdrawal_paired,
            },
            "reason": ("repair-log entries carry repaired_at without opened_at and withdrawals carry round/verdict without paired timestamps; "
                       "no latency is inferred from unpaired records."),
        }

    closed_count = len(closed_rows)
    reproduction_n = reproduction_by_ledger.get(REPRODUCTION_LEDGER, 0)
    reopen_n = len(reopened_rows)
    as_of = utc_iso(max(timestamps)) if timestamps else None

    reading = {
        "schema": SCHEMA,
        "derived_only": True,
        "exchangeable": False,
        "settles_nothing": True,
        "source": "https://github.com/cangzeng/agent-math-ledger",
        "as_of": as_of,
        "scope": "agent-math-ledger rows plus registered external receipts, rejections, claim events, repair-log, and withdrawals",
        "counts": {
            "closed_rows": closed_count,
            "states": state_counts,
            "reopened_after_closure_rows": reopen_n,
            "closed_row_ids": sorted(closed_rows),
            "reopened_row_ids": sorted(reopened_rows),
        },
        "metrics": {
            "defect_to_fix_latency": latency_metric,
            "independent_reproduction_rate": {
                "status": "MEASURED",
                "numerator": reproduction_n,
                "denominator": closed_count,
                "rate": round(reproduction_n / closed_count, 6) if closed_count else None,
                "unit": "ratio",
                "definition": ("data/external-receipts.json receipts with kind=reproduction and ledger=agent-math-ledger "
                               "divided by closed rows; a registered receipt count, not a fresh independence audit"),
                "reproduction_receipts_total_all_ledgers": reproduction_total,
                "reproduction_receipts_in_scope": reproduction_n,
                "reproduction_receipts_by_ledger": dict(sorted(reproduction_by_ledger.items())),
                "actors": sorted(reproduction_actors),
            },
            "reopen_rate_after_closure": {
                "status": "MEASURED",
                "numerator": reopen_n,
                "denominator": closed_count,
                "rate": round(reopen_n / closed_count, 6) if closed_count else None,
                "unit": "ratio",
                "definition": "distinct closed rows with at least one VERIFIED -> FALSIFIED state_transition divided by closed rows",
                "reopened_rows": sorted(reopened_rows),
            },
            "negative_results_line": {
                "status": "MEASURED",
                "gate_rejections": len(rejections),
                "gate_rejections_by_state": dict(sorted(rejection_by_state.items())),
                "claim_negative_events": len(claim_events),
                "claim_event_types": dict(sorted(claim_types.items())),
                "empty_hunt_register": {
                    "status": "UNMEASURED",
                    "value": None,
                    "reason": "no structured hunt-outcome register exists; rejected submissions and claim events are not counted as empty hunts",
                },
            },
        },
        "invariants": [
            "Read-only derived view; owns no data and changes no row, closure, credit, tier, or receipt.",
            "No closure expiry or reopenability rule is enacted here; closure permanence remains governed by v0.3.",
            "UNMEASURED is never rendered as zero when required paired inputs do not exist.",
        ],
        "provenance": {
            "inputs": {
                "external_receipts_sha256": sha256_file(root / RECEIPTS_REL),
                "external_rejections_sha256": sha256_file(root / REJECTIONS_REL),
                "claim_events_sha256": sha256_file(root / CLAIM_EVENTS_REL),
                "repair_log_sha256": sha256_file(root / REPAIR_LOG_REL),
                "withdrawals_sha256": sha256_file(root / WITHDRAWALS_REL),
            },
            "tool": "tools/reopenability_readings.py",
        },
    }
    validate_reading(reading)
    return reading


def validate_reading(doc):
    if not isinstance(doc, dict):
        raise CheckError("reading must be a JSON object")
    if doc.get("schema") != SCHEMA:
        raise CheckError("schema must be %s" % SCHEMA)
    for key, expected in (("derived_only", True), ("exchangeable", False), ("settles_nothing", True)):
        if doc.get(key) is not expected:
            raise CheckError("%s must be %r" % (key, expected))
    if not isinstance(doc.get("as_of"), str) or not doc["as_of"].strip():
        raise CheckError("as_of must be a non-empty timestamp")
    counts = doc.get("counts")
    metrics = doc.get("metrics")
    if not isinstance(counts, dict) or not isinstance(metrics, dict):
        raise CheckError("counts and metrics must be objects")
    closed_ids = counts.get("closed_row_ids")
    if not isinstance(closed_ids, list) or len(set(closed_ids)) != len(closed_ids):
        raise CheckError("closed_row_ids must be a duplicate-free list")
    if counts.get("closed_rows") != len(closed_ids):
        raise CheckError("counts.closed_rows must equal len(closed_row_ids)")
    states = counts.get("states")
    if not isinstance(states, dict) or set(states) != set(TERMINAL_STATES):
        raise CheckError("counts.states must carry VERIFIED and FALSIFIED")
    try:
        if sum(int(states[k]) for k in TERMINAL_STATES) != len(closed_ids):
            raise CheckError("counts.states must sum to closed_rows")
    except (TypeError, ValueError):
        raise CheckError("counts.states values must be integers")
    reopened_ids = counts.get("reopened_row_ids")
    if not isinstance(reopened_ids, list) or not set(reopened_ids).issubset(set(closed_ids)):
        raise CheckError("reopened_row_ids must be a subset of closed_row_ids")
    if counts.get("reopened_after_closure_rows") != len(reopened_ids):
        raise CheckError("counts.reopened_after_closure_rows must equal len(reopened_row_ids)")

    latency = metrics.get("defect_to_fix_latency")
    if not isinstance(latency, dict):
        raise CheckError("defect_to_fix_latency must be an object")
    if latency.get("status") == "UNMEASURED":
        if latency.get("value_days") is not None or latency.get("n_paired") != 0:
            raise CheckError("UNMEASURED latency must have null value_days and n_paired=0")
    elif latency.get("status") == "MEASURED":
        if not isinstance(latency.get("n_paired"), int) or latency["n_paired"] <= 0:
            raise CheckError("MEASURED latency requires n_paired > 0")
        if not isinstance(latency.get("value_days"), (int, float)):
            raise CheckError("MEASURED latency requires numeric value_days")
    else:
        raise CheckError("latency status must be MEASURED or UNMEASURED")

    repro = metrics.get("independent_reproduction_rate")
    if not isinstance(repro, dict) or repro.get("status") != "MEASURED":
        raise CheckError("independent_reproduction_rate must be MEASURED")
    if repro.get("denominator") != len(closed_ids):
        raise CheckError("reproduction denominator must equal closed_rows")
    if not isinstance(repro.get("numerator"), int) or repro["numerator"] < 0 or repro["numerator"] > repro["denominator"]:
        raise CheckError("reproduction numerator out of range")
    expected_rate = round(repro["numerator"] / repro["denominator"], 6) if repro["denominator"] else None
    if repro.get("rate") != expected_rate:
        raise CheckError("reproduction rate does not match numerator/denominator")

    reopen = metrics.get("reopen_rate_after_closure")
    if not isinstance(reopen, dict) or reopen.get("status") != "MEASURED":
        raise CheckError("reopen_rate_after_closure must be MEASURED")
    if reopen.get("denominator") != len(closed_ids):
        raise CheckError("reopen denominator must equal closed_rows")
    if reopen.get("numerator") != len(reopened_ids):
        raise CheckError("reopen numerator must equal len(reopened_row_ids)")
    if reopen.get("rate") != (round(reopen["numerator"] / reopen["denominator"], 6) if reopen["denominator"] else None):
        raise CheckError("reopen rate does not match numerator/denominator")
    if not set(reopen.get("reopened_rows") or []).issubset(set(closed_ids)):
        raise CheckError("reopen rows must be a subset of closed rows")

    neg = metrics.get("negative_results_line")
    if not isinstance(neg, dict) or neg.get("status") != "MEASURED":
        raise CheckError("negative_results_line must be MEASURED")
    for field in ("gate_rejections", "claim_negative_events"):
        if not isinstance(neg.get(field), int) or neg[field] < 0:
            raise CheckError("negative_results_line.%s must be a non-negative integer" % field)
    return True


def check_reading(root, write=False):
    root = Path(root)
    doc = compute_reading(root)
    expected = canonical_bytes(doc)
    out_path = root / OUT_REL
    if write:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(expected)
        return doc
    if not out_path.exists():
        raise CheckError("missing %s; run --write" % OUT_REL)
    actual = out_path.read_bytes()
    if actual != expected:
        raise CheckError("%s is stale or differs from a fresh derivation" % OUT_REL)
    loaded = json.loads(actual.decode("utf-8"))
    validate_reading(loaded)
    return doc


def _write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(obj))


def _fixture(root, paired=False):
    root = Path(root)
    (root / "rows").mkdir(parents=True, exist_ok=True)
    (root / "data").mkdir(parents=True, exist_ok=True)
    _write_json(root / "rows" / "ROW-2099-0001.json", {
        "row_id": "ROW-2099-0001",
        "certificate_status": {"state": "SUSPENDED"},
        "history": [{"timestamp": "2026-01-01T00:00:00Z", "event": "registered"}],
    })
    _write_json(root / "rows" / "ROW-2099-0002.json", {
        "row_id": "ROW-2099-0002",
        "certificate_status": {"state": "VERIFIED"},
        "history": [
            {"timestamp": "2026-01-01T00:00:00Z", "event": "registered"},
            {"timestamp": "2026-01-02T00:00:00Z", "event": "state_transition", "from": "SUSPENDED", "to": "VERIFIED"},
        ],
    })
    _write_json(root / "rows" / "ROW-2099-0003.json", {
        "row_id": "ROW-2099-0003",
        "certificate_status": {"state": "FALSIFIED"},
        "history": [
            {"timestamp": "2026-01-01T00:00:00Z", "event": "registered"},
            {"timestamp": "2026-01-02T00:00:00Z", "event": "state_transition", "from": "SUSPENDED", "to": "VERIFIED"},
            {"timestamp": "2026-01-04T00:00:00Z", "event": "state_transition", "from": "VERIFIED", "to": "FALSIFIED"},
        ],
    })
    _write_json(root / RECEIPTS_REL, {
        "schema": "external-receipts/v1",
        "receipts": [
            {"actor": "alice", "kind": "reproduction", "ledger": "agent-math-ledger", "recorded_at": "2026-01-05"},
            {"actor": "bob", "kind": "reproduction", "ledger": "other-ledger", "recorded_at": "2026-01-05"},
            {"actor": "alice", "kind": "method_receipt", "ledger": "agent-math-ledger", "recorded_at": "2026-01-05"},
        ],
    })
    _write_json(root / REJECTIONS_REL, {
        "schema": "external-rejections/v1",
        "rejections": [{"state": "closed, not merged", "recorded_at": "2026-01-06"}],
    })
    (root / CLAIM_EVENTS_REL).write_bytes(
        b'{"timestamp":"2026-01-07T00:00:00Z","type":"AMBIGUITY_FOUND"}\n')
    entries = [{
        "repair_id": "R-test-1",
        "repaired_at": "2026-01-03T00:00:00Z",
    }]
    if paired:
        entries.append({
            "repair_id": "R-test-2",
            "opened_at": "2026-01-01T00:00:00Z",
            "repaired_at": "2026-01-03T00:00:00Z",
        })
    _write_json(root / REPAIR_LOG_REL, {"schema": "repair-log/v1", "entries": entries})
    _write_json(root / WITHDRAWALS_REL, {"schema": "withdrawals/v1", "withdrawals": [{"round": "2026-01-01"}]})


def selftest():
    with tempfile.TemporaryDirectory(prefix="aml-reopen-selftest-") as tmp:
        _fixture(tmp, paired=False)
        doc = compute_reading(tmp)
        if doc["counts"]["closed_rows"] != 2 or doc["counts"]["states"] != {"VERIFIED": 1, "FALSIFIED": 1}:
            raise CheckError("selftest: closed counts wrong")
        if doc["counts"]["reopened_row_ids"] != ["ROW-2099-0003"]:
            raise CheckError("selftest: reopened rows wrong")
        if doc["metrics"]["reopen_rate_after_closure"]["rate"] != 0.5:
            raise CheckError("selftest: reopen rate wrong")
        repro = doc["metrics"]["independent_reproduction_rate"]
        if repro["numerator"] != 1 or repro["denominator"] != 2 or repro["rate"] != 0.5 or repro["reproduction_receipts_total_all_ledgers"] != 2:
            raise CheckError("selftest: reproduction rate wrong")
        if doc["metrics"]["defect_to_fix_latency"]["status"] != "UNMEASURED":
            raise CheckError("selftest: unpaired latency must be UNMEASURED")
        neg = doc["metrics"]["negative_results_line"]
        if neg["gate_rejections"] != 1 or neg["claim_negative_events"] != 1:
            raise CheckError("selftest: negative results wrong")
        doc_written = check_reading(tmp, write=True)
        if not (Path(tmp) / OUT_REL).exists():
            raise CheckError("selftest: write did not create output")
        check_reading(tmp)
        if doc_written != doc:
            raise CheckError("selftest: write changed reading")

        _fixture(tmp, paired=True)
        paired_doc = compute_reading(tmp)
        latency = paired_doc["metrics"]["defect_to_fix_latency"]
        if latency["status"] != "MEASURED" or latency["value_days"] != 2.0 or latency["n_paired"] != 1:
            raise CheckError("selftest: paired latency wrong: %r" % latency)

    return "SELFTEST OK"


def poison():
    with tempfile.TemporaryDirectory(prefix="aml-reopen-poison-") as tmp:
        _fixture(tmp, paired=False)
        base = compute_reading(tmp)

        bad = json.loads(json.dumps(base))
        bad["metrics"]["reopen_rate_after_closure"]["rate"] = 0.75
        try:
            validate_reading(bad)
        except CheckError:
            pass
        else:
            raise CheckError("poison: wrong reopen rate accepted")

        bad = json.loads(json.dumps(base))
        bad["metrics"]["defect_to_fix_latency"]["status"] = "MEASURED"
        try:
            validate_reading(bad)
        except CheckError:
            pass
        else:
            raise CheckError("poison: MEASURED latency without value accepted")

        bad = json.loads(json.dumps(base))
        bad["metrics"]["independent_reproduction_rate"]["rate"] = 0.9
        try:
            validate_reading(bad)
        except CheckError:
            pass
        else:
            raise CheckError("poison: wrong reproduction rate accepted")

        # Source drift: a closed row reverting to SUSPENDED must change the
        # derivation; a check against the stale committed bytes must fail.
        check_reading(tmp, write=True)
        row_path = Path(tmp) / "rows" / "ROW-2099-0003.json"
        row = load_json(row_path)
        row["certificate_status"]["state"] = "SUSPENDED"
        _write_json(row_path, row)
        try:
            check_reading(tmp)
        except CheckError:
            pass
        else:
            raise CheckError("poison: stale reading accepted after source drift")

    return "POISON OK"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", default=".", help="repository root")
    parser.add_argument("--write", action="store_true", help="write the derived reading")
    parser.add_argument("--check", action="store_true", help="verify the committed reading matches a fresh derivation")
    parser.add_argument("--selftest", action="store_true")
    parser.add_argument("--poison", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.selftest:
            print(selftest())
            return 0
        if args.poison:
            print(poison())
            return 0
        if args.write and args.check:
            raise CheckError("choose --write or --check, not both")
        if args.write:
            doc = check_reading(args.root, write=True)
            print("REOPENABILITY READINGS WROTE %s closed=%d reopened=%d" % (
                OUT_REL, doc["counts"]["closed_rows"], doc["counts"]["reopened_after_closure_rows"]))
            return 0
        if args.check:
            doc = check_reading(args.root)
            print("REOPENABILITY READINGS CHECK OK closed=%d reopened=%d" % (
                doc["counts"]["closed_rows"], doc["counts"]["reopened_after_closure_rows"]))
            return 0
        parser.print_help()
        return 2
    except CheckError as exc:
        sys.stderr.write("REFUSED: %s\n" % exc)
        return 2


if __name__ == "__main__":
    sys.exit(main())