#!/usr/bin/env python3
"""Machine-check the curated halting-certificate register.

A registered unresolved target must be halted in one of two ways:

  type_I_height_bound   a deadline, step cap, or explicit trigger that forces the
                        item to move or be re-registered when reached;
  type_II_obstruction   a named obstruction object, owner, and unblock condition.

Truth ruptures are a separate classification: they must cite barrier evidence,
affect at least two components, and name a downgrade destination. A TODO cannot
borrow rupture language. Closed/resolved items are allowed only with closed_at.

The register is a curated debt list, not the work-order inventory. It is
read-only with respect to rows, credit, and the leaderboard.

Usage:
  python3 tools/halting_certificate_check.py --root . --check [--json]
  python3 tools/halting_certificate_check.py --root . --as-of 2026-12-28T12:00:00+08:00 --check
  python3 tools/halting_certificate_check.py --selftest
  python3 tools/halting_certificate_check.py --root . --poison
"""
import argparse
import copy
import datetime
import json
import os
import sys
from pathlib import Path

SCHEMA = "aml-halting-certificates/v1"
REGISTRY_REL = "data/halting-certificates.json"
TARGET_KINDS = {"pull_request", "issue", "local_queue"}
OPEN_STATES = {
    "open", "in_progress", "waiting_author", "waiting_window",
    "waiting_heartbeat", "draft",
}
CLOSED_STATES = {"closed", "resolved", "withdrawn"}
CHANNELS = {"type_I_height_bound", "type_II_obstruction"}
CLASSIFICATIONS = {"todo", "rupture"}
NEGATIVE_CLOSURE = {
    "none", "negative_theorem", "necessary_condition",
    "discriminative_blind_spot",
}


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _nonempty_str(value):
    return isinstance(value, str) and bool(value.strip())


def _parse_timestamp(value, label, errs):
    if not _nonempty_str(value):
        errs.append("%s must be a non-empty ISO timestamp" % label)
        return None
    try:
        dt = datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        errs.append("%s must be an ISO timestamp, got %r" % (label, value))
        return None
    if dt.tzinfo is None:
        errs.append("%s must include a timezone offset or Z" % label)
        return None
    return dt


def _validate_bound(item_id, bound, errs):
    if not isinstance(bound, dict):
        errs.append("%s: type_I_height_bound requires a bound object" % item_id)
        return None, None
    has_anchor = False
    deadline = None
    renew_by = None
    if bound.get("deadline") is not None:
        deadline = _parse_timestamp(bound["deadline"],
                                    "%s bound.deadline" % item_id, errs)
        has_anchor = has_anchor or deadline is not None
    if bound.get("renew_by") is not None:
        renew_by = _parse_timestamp(bound["renew_by"],
                                    "%s bound.renew_by" % item_id, errs)
        has_anchor = has_anchor or renew_by is not None
    if bound.get("max_steps") is not None:
        steps = bound["max_steps"]
        if isinstance(steps, bool) or not isinstance(steps, int) or steps <= 0:
            errs.append("%s: bound.max_steps must be a positive integer" % item_id)
        else:
            has_anchor = True
    if bound.get("trigger") is not None:
        if not _nonempty_str(bound["trigger"]):
            errs.append("%s: bound.trigger must be non-empty" % item_id)
        else:
            has_anchor = True
    if not has_anchor:
        errs.append("%s: type_I_height_bound needs deadline, renew_by, max_steps or trigger"
                    % item_id)
    if deadline is not None and renew_by is not None and renew_by > deadline:
        errs.append("%s: bound.renew_by must not be after bound.deadline" % item_id)
    return deadline, renew_by


def _validate_obstruction(item_id, obstruction, errs):
    if not isinstance(obstruction, dict):
        errs.append("%s: type_II_obstruction requires an obstruction object" % item_id)
        return
    for key in ("object", "owner", "unblock_condition"):
        if not _nonempty_str(obstruction.get(key)):
            errs.append("%s: obstruction.%s must be non-empty" % (item_id, key))


def _validate_rupture(item_id, rupture, errs):
    if not isinstance(rupture, dict):
        errs.append("%s: classification=rupture requires a rupture object" % item_id)
        return
    evidence = rupture.get("barrier_evidence")
    if (not isinstance(evidence, list) or not evidence
            or not all(_nonempty_str(x) for x in evidence)):
        errs.append("%s: rupture.barrier_evidence must be a non-empty list of strings"
                    % item_id)
    components = rupture.get("affects_components")
    if (not isinstance(components, list) or len(components) < 2
            or not all(_nonempty_str(x) for x in components)
            or len(set(components)) < 2):
        errs.append("%s: rupture.affects_components needs at least two distinct non-empty names"
                    % item_id)
    if not _nonempty_str(rupture.get("downgrade_destination")):
        errs.append("%s: rupture.downgrade_destination must be non-empty" % item_id)


def validate_registry(doc, root=".", as_of=None):
    """Validate a loaded register; return (errors, summary)."""
    errs = []
    summary = {
        "items": 0, "open": 0, "closed": 0,
        "type_I": 0, "type_II": 0, "ruptures": 0,
    }
    if not isinstance(doc, dict):
        return ["registry must be a JSON object"], summary
    if doc.get("schema") != SCHEMA:
        errs.append("schema must be %s" % SCHEMA)
    if not _nonempty_str(doc.get("scope_note")):
        errs.append("scope_note must be non-empty")
    items = doc.get("items")
    if not isinstance(items, list) or not items:
        return errs + ["items must be a non-empty list"], summary

    if as_of is None:
        as_of_dt = datetime.datetime.now(datetime.timezone.utc)
    elif isinstance(as_of, datetime.datetime):
        as_of_dt = as_of
    else:
        tmp = []
        as_of_dt = _parse_timestamp(as_of, "as_of", tmp)
        if tmp:
            return errs + tmp, summary

    root_path = Path(root)
    seen = set()
    for idx, item in enumerate(items):
        label = "items[%d]" % idx
        if not isinstance(item, dict):
            errs.append("%s must be an object" % label)
            continue
        target_id = item.get("target_id")
        if not _nonempty_str(target_id):
            errs.append("%s.target_id must be non-empty" % label)
            target_id = label
        elif target_id in seen:
            errs.append("%s: duplicate target_id %r" % (target_id, target_id))
        else:
            seen.add(target_id)
        summary["items"] += 1

        kind = item.get("target_kind")
        if kind not in TARGET_KINDS:
            errs.append("%s: target_kind must be one of %s" % (target_id, sorted(TARGET_KINDS)))
        if kind == "local_queue":
            ref = item.get("source_ref")
            if not _nonempty_str(ref):
                errs.append("%s: local_queue needs source_ref" % target_id)
            else:
                path_part = ref.split("#", 1)[0].strip()
                if not path_part:
                    errs.append("%s: source_ref has an empty path" % target_id)
                elif not path_part.startswith(("http://", "https://")):
                    if not (root_path / path_part).exists():
                        errs.append("%s: source_ref file missing: %s" % (target_id, path_part))
        else:
            url = item.get("url")
            if not (_nonempty_str(url) and url.startswith(("http://", "https://"))):
                errs.append("%s: %s requires an http(s) url" % (target_id, kind))

        state = item.get("observed_state")
        open_item = state in OPEN_STATES
        if state not in OPEN_STATES and state not in CLOSED_STATES:
            errs.append("%s: observed_state %r is not allowed" % (target_id, state))
        if open_item:
            summary["open"] += 1
        elif state in CLOSED_STATES:
            summary["closed"] += 1
            if item.get("closed_at") is None:
                errs.append("%s: closed/resolved/withdrawn requires closed_at" % target_id)
            else:
                _parse_timestamp(item["closed_at"], "%s.closed_at" % target_id, errs)

        channel = item.get("channel")
        if channel not in CHANNELS:
            errs.append("%s: channel must be one of %s" % (target_id, sorted(CHANNELS)))
        elif open_item:
            summary["type_I" if channel == "type_I_height_bound" else "type_II"] += 1

        for key in ("scope", "downgrade"):
            if not _nonempty_str(item.get(key)):
                errs.append("%s: %s must be non-empty" % (target_id, key))

        classification = item.get("classification")
        if classification not in CLASSIFICATIONS:
            errs.append("%s: classification must be one of %s"
                        % (target_id, sorted(CLASSIFICATIONS)))
        if item.get("negative_closure") not in NEGATIVE_CLOSURE:
            errs.append("%s: negative_closure must be one of %s"
                        % (target_id, sorted(NEGATIVE_CLOSURE)))

        rupture = item.get("rupture")
        if classification == "rupture":
            summary["ruptures"] += 1
            _validate_rupture(target_id, rupture, errs)
        elif rupture is not None:
            errs.append("%s: classification=todo must not carry rupture evidence" % target_id)

        if not open_item:
            continue
        if channel == "type_I_height_bound":
            deadline, renew_by = _validate_bound(target_id, item.get("bound"), errs)
            if deadline is not None and as_of_dt >= deadline:
                errs.append("%s: expired_unresolved: deadline %s reached while still %s"
                            % (target_id, deadline.isoformat(), state))
            if renew_by is not None and as_of_dt >= renew_by:
                errs.append("%s: expired_unresolved: renew_by %s reached while still %s"
                            % (target_id, renew_by.isoformat(), state))
        elif channel == "type_II_obstruction":
            _validate_obstruction(target_id, item.get("obstruction"), errs)

    return errs, summary


def check_repo(root, as_of=None, as_json=False):
    root_path = Path(root)
    registry_path = root_path / REGISTRY_REL
    if not registry_path.exists():
        errs = ["missing registry: %s" % REGISTRY_REL]
        summary = {}
    else:
        try:
            doc = load_json(registry_path)
        except Exception as ex:
            errs = ["registry parse error: %s" % ex]
            summary = {}
        else:
            errs, summary = validate_registry(doc, root=root_path, as_of=as_of)
    debt_baseline = root_path / "data" / "debt-knot-baseline.json"
    debt_summary = None
    if debt_baseline.exists():
        tools_dir = str(Path(__file__).resolve().parent)
        if tools_dir not in sys.path:
            sys.path.insert(0, tools_dir)
        import debt_knot_check
        dr = debt_knot_check.check(root_path, debt_baseline)
        debt_summary = dr
        if not dr["pass"]:
            errs = list(errs) + ["debt_knot: %s" % e for e in dr["errors"]]
    status = "PASS" if not errs else "FAIL"
    stamp = (as_of.isoformat() if isinstance(as_of, datetime.datetime)
             else (as_of or datetime.datetime.now(datetime.timezone.utc).isoformat()))
    if as_json:
        print(json.dumps({
            "checker": "halting_certificate_check",
            "status": status,
            "as_of": stamp,
            "summary": summary,
            "errors": errs,
        }, ensure_ascii=False, indent=2))
    elif errs:
        for err in errs:
            print("HALTING CERTIFICATES CHECK FAIL: %s" % err)
    else:
        print("HALTING CERTIFICATES CHECK PASS items=%d open=%d closed=%d "
              "type_I=%d type_II=%d ruptures=%d as_of=%s"
              % (summary["items"], summary["open"], summary["closed"],
                 summary["type_I"], summary["type_II"], summary["ruptures"], stamp))
        if debt_summary is not None:
            print("DEBT-KNOT PASS total=%d open=%d closed=%d closed_linked=%d legacy_unlinked=%d"
                  % (debt_summary["total_debt_items"], debt_summary["open"],
                     debt_summary["closed_total"], debt_summary["closed_with_link"],
                     len(debt_summary["legacy_unlinked_closed"])))
    return 0 if not errs else 1


def _base_doc():
    return {
        "schema": SCHEMA,
        "scope_note": "fixture register; not the work-order inventory",
        "items": [
            {
                "target_id": "T-I",
                "target_kind": "issue",
                "repo": "example/repo",
                "url": "https://example.org/issues/1",
                "observed_state": "waiting_window",
                "channel": "type_I_height_bound",
                "bound": {
                    "deadline": "2026-12-30T00:00:00+08:00",
                    "max_steps": None,
                    "renew_by": None,
                    "trigger": "fixture window",
                },
                "obstruction": None,
                "scope": "fixture scope",
                "downgrade": "close or re-register at deadline",
                "classification": "todo",
                "negative_closure": "none",
                "rupture": None,
            },
            {
                "target_id": "T-II",
                "target_kind": "pull_request",
                "repo": "example/repo",
                "url": "https://example.org/pull/2",
                "observed_state": "waiting_author",
                "channel": "type_II_obstruction",
                "bound": None,
                "obstruction": {
                    "object": "author supplies certificate",
                    "owner": "alice",
                    "unblock_condition": "author pushes certificate",
                },
                "scope": "fixture obstruction",
                "downgrade": "keep open until author responds",
                "classification": "todo",
                "negative_closure": "none",
                "rupture": None,
            },
            {
                "target_id": "T-LOCAL",
                "target_kind": "local_queue",
                "source_ref": "data/fixture-anchor.json#batch=x",
                "observed_state": "waiting_heartbeat",
                "channel": "type_I_height_bound",
                "bound": {
                    "deadline": "2026-12-31T00:00:00+08:00",
                    "max_steps": None,
                    "renew_by": "2026-12-30T00:00:00+08:00",
                    "trigger": "fixture heartbeat",
                },
                "obstruction": None,
                "scope": "fixture local queue",
                "downgrade": "renew heartbeat or drop queue",
                "classification": "todo",
                "negative_closure": "none",
                "rupture": None,
            },
            {
                "target_id": "T-RUPTURE",
                "target_kind": "issue",
                "repo": "example/repo",
                "url": "https://example.org/issues/3",
                "observed_state": "open",
                "channel": "type_II_obstruction",
                "bound": None,
                "obstruction": {
                    "object": "barrier fixture",
                    "owner": "registrar",
                    "unblock_condition": "none expected",
                },
                "scope": "fixture rupture",
                "downgrade": "move to claim ceiling",
                "classification": "rupture",
                "negative_closure": "negative_theorem",
                "rupture": {
                    "barrier_evidence": ["barrier certificate 1"],
                    "affects_components": ["alignment", "credit-display"],
                    "downgrade_destination": "docs/CLAIM-CEILING.md",
                },
            },
        ],
    }


def selftest():
    cases = []

    def add(name, ok):
        cases.append((name, bool(ok)))

    import tempfile
    with tempfile.TemporaryDirectory(prefix="halting-selftest-") as td:
        root = Path(td)
        (root / "data").mkdir()
        (root / "data" / "fixture-anchor.json").write_text("{}\n", encoding="utf-8")
        base = _base_doc()
        as_of = "2026-12-29T12:00:00+08:00"

        errs, summary = validate_registry(base, root, as_of)
        add("valid register passes", not errs)
        add("summary counts are right",
            summary == {"items": 4, "open": 4, "closed": 0, "type_I": 2,
                        "type_II": 2, "ruptures": 1})

        def rejected(label, fn, root_override=None):
            doc = copy.deepcopy(base)
            fn(doc)
            errs2, _ = validate_registry(doc, root_override or root, as_of)
            add(label, bool(errs2))

        def bad_schema(d): d["schema"] = "wrong"
        def no_scope_note(d): d["scope_note"] = ""
        def dup_id(d): d["items"][1]["target_id"] = d["items"][0]["target_id"]
        def bad_url(d): d["items"][0]["url"] = "ftp://example.org/x"
        def missing_bound(d):
            d["items"][0]["bound"] = None
        def empty_bound(d):
            d["items"][0]["bound"] = {"deadline": None, "max_steps": None,
                                      "renew_by": None, "trigger": None}
        def bad_steps(d): d["items"][0]["bound"]["max_steps"] = True
        def renew_after_deadline(d): d["items"][2]["bound"]["renew_by"] = "2027-01-01T00:00:00+08:00"
        def expired_deadline(d): d["items"][0]["bound"]["deadline"] = "2026-12-28T00:00:00+08:00"
        def expired_renew(d): d["items"][2]["bound"]["renew_by"] = "2026-12-28T00:00:00+08:00"
        def missing_owner(d): d["items"][1]["obstruction"]["owner"] = ""
        def missing_rupture(d): d["items"][3]["rupture"] = None
        def one_component(d): d["items"][3]["rupture"]["affects_components"] = ["only-one"]
        def no_barrier(d): d["items"][3]["rupture"]["barrier_evidence"] = []
        def no_destination(d):
            d["items"][3]["rupture"]["downgrade_destination"] = ""
        def bad_negative(d): d["items"][0]["negative_closure"] = "maybe"
        def todo_with_rupture(d):
            d["items"][0]["rupture"] = copy.deepcopy(d["items"][3]["rupture"])
        def local_missing(d): d["items"][2]["source_ref"] = "data/nope.json#x"
        def closed_without_time(d):
            d["items"][0]["observed_state"] = "closed"
        def closed_with_time(d):
            d["items"][0]["observed_state"] = "closed"
            d["items"][0]["closed_at"] = "2026-12-29T00:00:00+08:00"

        rejected("bad schema rejected", bad_schema)
        rejected("empty scope_note rejected", no_scope_note)
        rejected("duplicate target_id rejected", dup_id)
        rejected("non-http url rejected", bad_url)
        rejected("type I missing bound rejected", missing_bound)
        rejected("type I empty bound rejected", empty_bound)
        rejected("boolean max_steps rejected", bad_steps)
        rejected("renew_by after deadline rejected", renew_after_deadline)
        rejected("expired deadline rejected", expired_deadline)
        rejected("expired renew_by rejected", expired_renew)
        rejected("type II missing owner rejected", missing_owner)
        rejected("rupture missing object rejected", missing_rupture)
        rejected("rupture with one component rejected", one_component)
        rejected("rupture with empty barrier rejected", no_barrier)
        rejected("rupture without destination rejected", no_destination)
        rejected("unknown negative_closure rejected", bad_negative)
        rejected("todo carrying rupture rejected", todo_with_rupture)
        rejected("missing local source_ref file rejected", local_missing)
        rejected("closed item without closed_at rejected", closed_without_time)
        doc = copy.deepcopy(base)
        closed_with_time(doc)
        errs2, _ = validate_registry(doc, root, "2026-12-29T12:00:00+08:00")
        add("closed item with closed_at allowed", not errs2)

    bad = [name for name, ok in cases if not ok]
    for name, ok in cases:
        print("%s  %s" % ("PASS" if ok else "FAIL", name))
    print("SELFTEST %s %d/%d" % ("OK" if not bad else "FAIL",
                                  len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def poison(root):
    root_path = Path(root)
    path = root_path / REGISTRY_REL
    if not path.exists():
        print("POISON FAIL: missing %s" % REGISTRY_REL)
        return 1
    doc = load_json(path)
    as_of = "2026-12-28T12:00:00+08:00"
    type_i_idx = next(
        (i for i, it in enumerate(doc.get("items", []))
         if isinstance(it, dict) and it.get("channel") == "type_I_height_bound"
         and not it.get("closed_at")),
        0)
    type_ii_idx = next(
        (i for i, it in enumerate(doc.get("items", []))
         if isinstance(it, dict) and it.get("channel") == "type_II_obstruction"
         and not it.get("closed_at")),
        0)
    local_idx = next(
        (i for i, it in enumerate(doc.get("items", []))
         if isinstance(it, dict) and it.get("target_kind") == "local_queue"),
        0)
    mutations = [
        ("bad schema",
         lambda d: d.update(schema="wrong")),
        ("duplicate target",
         lambda d: d["items"].append(copy.deepcopy(d["items"][0]))),
        ("type I without bound",
         lambda d: d["items"][type_i_idx].update(bound=None)),
        ("type II without obstruction",
         lambda d: d["items"][type_ii_idx].update(obstruction=None)),
        ("expired deadline",
         lambda d: d["items"][type_i_idx].update(
             bound={"deadline": "2026-12-27T00:00:00+08:00", "max_steps": None,
                    "renew_by": None, "trigger": "poison"})),
        ("rupture without proof",
         lambda d: d["items"][0].update(classification="rupture")),
        ("unknown negative closure",
         lambda d: d["items"][0].update(negative_closure="poison")),
        ("missing local source",
         lambda d: d["items"][local_idx].update(source_ref="data/missing-poison.json#x")),
        ("missing scope",
         lambda d: d["items"][0].pop("scope", None)),
    ]
    ok = True
    for label, mutate in mutations:
        d = copy.deepcopy(doc)
        try:
            mutate(d)
        except Exception:
            print("POISON FAIL %s (mutation error)" % label)
            ok = False
            continue
        errs, _ = validate_registry(d, root_path, as_of)
        passed = bool(errs)
        ok = ok and passed
        print("%s  poison: %-28s %s"
              % ("PASS" if passed else "FAIL", label,
                 "" if passed else "was accepted"))
    print("POISON", "OK" if ok else "BROKEN")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description="validate halting certificates")
    ap.add_argument("--root", default=".")
    ap.add_argument("--check", action="store_true", help="validate the register (default)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--as-of", default="")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--poison", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    if args.poison:
        return poison(args.root)
    return check_repo(args.root, as_of=args.as_of or None, as_json=args.json)


if __name__ == "__main__":
    sys.exit(main())