#!/usr/bin/env python3
"""Shape-only lint and intake-lane router for verifier defect events (DEBT #2).

This tool never writes rows, tasks, feed, credit, weights, or leaderboards.
It validates the event_type discriminator plus six payload fields from
docs/SCHEMA-VERIFIER-DEFECT.md and routes a filing to one of two lanes:

  verifier_defect_standard
  verifier_defect_challenge_window

Inside a 24-hour challenge window, a repair must be a separate PR/commit
referenced by repair_ref; repair_in_same_pr=true is rejected.

Run:
  python tools/verifier_defect_check.py --check FILE
  python tools/verifier_defect_check.py --selftest
  python tools/verifier_defect_check.py --poison
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path

SCHEMA = "aml-verifier-defect/v1"
EVENT_TYPE = "verifier_defect"
DISCOVERED_VIA = ("internal_audit", "external_report")
LANE_STANDARD = "verifier_defect_standard"
LANE_CHALLENGE = "verifier_defect_challenge_window"
UNREPAIRED = "UNREPAIRED"
REQUIRED = (
    "event_type",
    "instrument",
    "instrument_version_pre",
    "instrument_version_post",
    "blast_radius",
    "repair_ref",
    "discovered_via",
)


def _nonempty_str(v):
    return isinstance(v, str) and bool(v.strip())


def validate_event(event):
    """Return a list of human-readable shape errors (empty == valid)."""
    errs = []
    if not isinstance(event, dict):
        return ["event must be a JSON object"]
    for key in REQUIRED:
        if key not in event:
            errs.append("missing required field: %s" % key)
    if "event_type" in event and event.get("event_type") != EVENT_TYPE:
        errs.append("event_type must be %s" % EVENT_TYPE)
    for key in ("instrument", "instrument_version_pre", "instrument_version_post"):
        if key in event and not _nonempty_str(event.get(key)):
            errs.append("%s must be a non-empty string" % key)

    post = event.get("instrument_version_post")
    repair = event.get("repair_ref")
    if "repair_ref" in event:
        if repair is None:
            if post != UNREPAIRED:
                errs.append("repair_ref may be null only when instrument_version_post is UNREPAIRED")
        elif not _nonempty_str(repair):
            errs.append("repair_ref must be null or a non-empty string")

    br = event.get("blast_radius")
    if "blast_radius" in event:
        if not isinstance(br, dict):
            errs.append("blast_radius must be an object")
        else:
            rows = br.get("rows")
            window = br.get("version_window")
            rows_ok = isinstance(rows, list) and len(rows) > 0 and all(_nonempty_str(r) for r in rows)
            if rows is not None and not (isinstance(rows, list) and all(_nonempty_str(r) for r in rows)):
                errs.append("blast_radius.rows must be a list of non-empty strings")
            window_ok = False
            if window is not None:
                if not isinstance(window, dict):
                    errs.append("blast_radius.version_window must be an object")
                else:
                    wf, wt = window.get("from"), window.get("to")
                    if not (_nonempty_str(wf) and _nonempty_str(wt)):
                        errs.append("blast_radius.version_window requires non-empty from and to")
                    else:
                        window_ok = True
            if not rows_ok and not window_ok:
                errs.append("blast_radius needs non-empty rows or complete version_window")

    if "discovered_via" in event and event.get("discovered_via") not in DISCOVERED_VIA:
        errs.append("discovered_via must be one of: %s" % ", ".join(DISCOVERED_VIA))
    if "intake_lane" in event and event.get("intake_lane") not in (LANE_STANDARD, LANE_CHALLENGE):
        errs.append("intake_lane has unknown value")
    return errs


def route_lane(challenge_window_open):
    if not isinstance(challenge_window_open, bool):
        raise ValueError("challenge_window_open must be boolean")
    return LANE_CHALLENGE if challenge_window_open else LANE_STANDARD


def check_filing(event, filing_context=None):
    """Validate shape and route a filing; returns (lane_or_None, errors)."""
    errors = validate_event(event)
    ctx = filing_context or {}
    if not isinstance(ctx, dict):
        return None, errors + ["filing_context must be an object"]
    cw = ctx.get("challenge_window_open", False)
    same_pr = ctx.get("repair_in_same_pr", False)
    if not isinstance(cw, bool):
        errors.append("challenge_window_open must be boolean")
        return None, errors
    if not isinstance(same_pr, bool):
        errors.append("repair_in_same_pr must be boolean")
        return None, errors
    lane = route_lane(cw)
    if cw and same_pr:
        errors.append("repair_in_same_pr forbidden inside a 24h challenge window")
    if isinstance(event, dict) and "intake_lane" in event:
        if event.get("intake_lane") != lane:
            errors.append("declared intake_lane does not match routed lane %s" % lane)
    return lane, errors


def _load_filing(path):
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(doc, dict) and "event" in doc and "filing_context" in doc:
        return doc.get("event"), doc.get("filing_context")
    return doc, {}


def _valid_event():
    return {
        "event_type": EVENT_TYPE,
        "instrument": "tools/threshold_recompute.py",
        "instrument_version_pre": "v2-exact",
        "instrument_version_post": "v2-exact.1",
        "blast_radius": {
            "rows": ["ROW-2026-0001"],
            "version_window": {"from": "2026-12-29", "to": "2026-12-30"},
        },
        "repair_ref": "PR-123",
        "discovered_via": "internal_audit",
    }


def _selftest():
    cases = []

    def add(name, ok):
        cases.append((name, bool(ok)))

    ev = _valid_event()
    add("valid event passes shape", validate_event(ev) == [])
    lane, errs = check_filing(ev, {"challenge_window_open": False, "repair_in_same_pr": False})
    add("outside window routes standard", lane == LANE_STANDARD and errs == [])
    lane, errs = check_filing(ev, {"challenge_window_open": True, "repair_in_same_pr": False})
    add("inside window routes challenge", lane == LANE_CHALLENGE and errs == [])
    lane, errs = check_filing(ev, {"challenge_window_open": True, "repair_in_same_pr": True})
    add("inside window rejects same-PR repair", lane == LANE_CHALLENGE and bool(errs))

    bad = copy.deepcopy(ev)
    bad.pop("instrument")
    add("missing field rejected", bool(validate_event(bad)))
    bad = copy.deepcopy(ev)
    bad["event_type"] = "other"
    add("wrong event_type rejected", bool(validate_event(bad)))
    bad = copy.deepcopy(ev)
    bad["blast_radius"] = {"rows": []}
    add("empty blast radius rejected", bool(validate_event(bad)))
    bad = copy.deepcopy(ev)
    bad["discovered_via"] = "rumor"
    add("bad discovered_via rejected", bool(validate_event(bad)))
    bad = copy.deepcopy(ev)
    bad["repair_ref"] = None
    add("null repair_ref with repaired version rejected", bool(validate_event(bad)))
    bad = copy.deepcopy(ev)
    bad["instrument_version_post"] = UNREPAIRED
    bad["repair_ref"] = None
    add("UNREPAIRED with null repair_ref accepted", validate_event(bad) == [])
    bad = copy.deepcopy(ev)
    bad["blast_radius"] = {"rows": [], "version_window": {"from": "2026-12-29"}}
    add("incomplete version window rejected", bool(validate_event(bad)))
    bad = copy.deepcopy(ev)
    bad["intake_lane"] = LANE_STANDARD
    lane, errs = check_filing(bad, {"challenge_window_open": True, "repair_in_same_pr": False})
    add("declared lane mismatch rejected", bool(errs))

    bad = []
    for name, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", name))
        if not ok:
            bad.append(name)
    print("VERIFIER DEFECT SELFTEST %s %d/%d" % (
        "OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def _poison(root):
    fixture_dir = Path(root) / "fixtures" / "verifier-defect"
    cases = []
    if fixture_dir.exists():
        for path in sorted(fixture_dir.glob("*.json")):
            if path.name.startswith("valid-"):
                ev, ctx = _load_filing(path)
                _, errs = check_filing(ev, ctx)
                cases.append(("valid fixture accepted: %s" % path.name, not errs))
            elif path.name.startswith("poison-"):
                ev, ctx = _load_filing(path)
                _, errs = check_filing(ev, ctx)
                cases.append(("poison fixture rejected: %s" % path.name, bool(errs)))
    # Explicit same-PR challenge-window guard even if fixture set is incomplete.
    ev = _valid_event()
    _, errs = check_filing(ev, {"challenge_window_open": True, "repair_in_same_pr": True})
    cases.append(("same-PR challenge-window repair rejected", bool(errs)))
    if not cases:
        cases.append(("poison fixture directory present", False))
    bad = []
    for name, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", name))
        if not ok:
            bad.append(name)
    print("VERIFIER DEFECT POISON %s %d/%d" % (
        "OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=".")
    ap.add_argument("--check", metavar="FILE")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--poison", action="store_true")
    args = ap.parse_args(argv)
    rc = 0
    if args.selftest:
        rc = max(rc, _selftest())
    if args.poison:
        rc = max(rc, _poison(args.root))
    if args.check:
        try:
            ev, ctx = _load_filing(args.check)
        except (OSError, ValueError) as exc:
            print("VERIFIER DEFECT CHECK ERROR: %s" % exc, file=sys.stderr)
            return 2
        lane, errs = check_filing(ev, ctx)
        if errs:
            for e in errs:
                print("VERIFIER DEFECT CHECK FAIL: %s" % e)
            return 1
        print("VERIFIER DEFECT CHECK OK lane=%s" % lane)
    if not (args.selftest or args.poison or args.check):
        ap.error("provide --check, --selftest, or --poison")
    return rc


if __name__ == "__main__":
    sys.exit(main())
