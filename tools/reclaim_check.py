#!/usr/bin/env python3
"""reclaim_check.py — 48h reservation reclaim and 7-day released-shard fallback check.

This is the minimal cron check for ROW-2026-0304 reservations.  It does not post
to GitHub Discussions and does not mutate policy: it reads

  * data/shard-cap-policy.json  (official shards, holders, released shards,
    successors, effective_at, reclaim_hours, released_shard_fallback_days)
  * data/shard-reservations.json (registrar-maintained mirror of Discussion #40
    comments: shard, identity, reserved_at, optional cancelled_at and
    last_checkpoint_at)
  * submissions/ROW-2026-0304/method-*/METHOD.md (optional fallback evidence of
    a merged checkpoint receipt for the same identity+shard)

and reports:
  * DUE_RECLAIM for an active reservation older than reclaim_hours with no
    checkpoint receipt for that identity+shard;
  * DUE_FALLBACK for a released shard older than released_shard_fallback_days
    with no successor in the policy and no active reservation;
  * PENDING rows with their due timestamps.

The public `reclaim <shard-id>` comment remains a human action.  Run with
`--fail-on-due` in cron to turn a due row into a red job rather than a silent
green log.

Usage:
  python3 tools/reclaim_check.py . --now 2026-12-26T00:00:00Z
  python3 tools/reclaim_check.py . --fail-on-due
  python3 tools/reclaim_check.py --selftest
"""
import argparse
import copy
import datetime
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shard_cap_check  # noqa: E402

RES_SCHEMA = "aml-shard-reservations/v1"
ROW_ID = "ROW-2026-0304"


class ReclaimError(Exception):
    pass


def parse_iso(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ReclaimError("%s must be an ISO-8601 string" % field)
    try:
        return datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ReclaimError("%s is not ISO-8601: %r" % (field, value))


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)


def iso_z(dt):
    return dt.astimezone(datetime.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def load_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except OSError as exc:
        raise ReclaimError("cannot read %s: %s" % (path, exc))
    except ValueError as exc:
        raise ReclaimError("invalid JSON in %s: %s" % (path, exc))


def validate_policy(doc, root):
    if not isinstance(doc, dict):
        raise ReclaimError("shard-cap-policy must be an object")
    if doc.get("schema") != "aml-shard-cap/v1":
        raise ReclaimError("shard-cap-policy schema must be aml-shard-cap/v1")
    if doc.get("row_id") != ROW_ID:
        raise ReclaimError("shard-cap-policy row_id must be %s" % ROW_ID)
    official = doc.get("official_shards")
    if not isinstance(official, list) or not all(isinstance(s, str) for s in official):
        raise ReclaimError("official_shards must be a list")
    tr = doc.get("transition")
    if not isinstance(tr, dict):
        raise ReclaimError("transition must be an object")
    if not isinstance(tr.get("reclaim_hours"), int) or isinstance(tr.get("reclaim_hours"), bool):
        raise ReclaimError("transition.reclaim_hours must be an integer")
    if not isinstance(tr.get("released_shard_fallback_days"), int) or isinstance(
            tr.get("released_shard_fallback_days"), bool):
        raise ReclaimError("transition.released_shard_fallback_days must be an integer")
    effective = parse_iso(doc.get("effective_at"), "effective_at")
    if doc.get("decision_doc") and not os.path.isfile(
            os.path.join(root, str(doc["decision_doc"]).replace("\\", "/"))):
        raise ReclaimError("decision_doc missing: %s" % doc.get("decision_doc"))
    return official, tr, effective


def validate_reservations(doc, official):
    if not isinstance(doc, dict):
        raise ReclaimError("shard-reservations must be an object")
    if doc.get("schema") != RES_SCHEMA:
        raise ReclaimError("shard-reservations schema must be %s" % RES_SCHEMA)
    if doc.get("row_id") != ROW_ID:
        raise ReclaimError("shard-reservations row_id must be %s" % ROW_ID)
    rows = doc.get("reservations")
    if not isinstance(rows, list):
        raise ReclaimError("reservations must be a list")
    seen = set()
    out = []
    for i, r in enumerate(rows):
        if not isinstance(r, dict):
            raise ReclaimError("reservation[%d] must be an object" % i)
        shard = r.get("shard")
        ident = r.get("identity")
        if shard not in official:
            raise ReclaimError("reservation[%d] unknown shard %r" % (i, shard))
        if not isinstance(ident, str) or not ident.strip():
            raise ReclaimError("reservation[%d] identity required" % i)
        reserved = parse_iso(r.get("reserved_at"), "reservation[%d].reserved_at" % i)
        if r.get("cancelled_at") is not None:
            parse_iso(r.get("cancelled_at"), "reservation[%d].cancelled_at" % i)
        if r.get("last_checkpoint_at") is not None:
            parse_iso(r.get("last_checkpoint_at"),
                      "reservation[%d].last_checkpoint_at" % i)
        key = (shard, ident, r.get("reserved_at"))
        if key in seen:
            raise ReclaimError("duplicate reservation %s %s %s" % key)
        seen.add(key)
        item = dict(r)
        item["_reserved"] = reserved
        out.append(item)
    return out


def scan_checkpoint_pairs(root):
    """Return set of (identity, shard) with a merged checkpoint receipt."""
    try:
        observed = shard_cap_check.scan_receipts(root)
    except Exception as exc:
        raise ReclaimError("cannot scan submissions: %s" % exc)
    return set(observed.keys())


def evaluate(root, now=None):
    root = os.path.abspath(root)
    policy = load_json(os.path.join(root, "data", "shard-cap-policy.json"))
    official, tr, effective = validate_policy(policy, root)
    reservations = validate_reservations(
        load_json(os.path.join(root, "data", "shard-reservations.json")), official)
    now_dt = parse_iso(now, "--now") if now else utc_now()
    reclaim_delta = datetime.timedelta(hours=tr["reclaim_hours"])
    fallback_delta = datetime.timedelta(days=tr["released_shard_fallback_days"])
    receipt_pairs = scan_checkpoint_pairs(root)

    successors = policy.get("successors")
    if not isinstance(successors, list):
        raise ReclaimError("policy.successors must be a list")
    successor_shards = set()
    for e in successors:
        if isinstance(e, dict) and isinstance(e.get("shard"), str):
            successor_shards.add(e["shard"])

    active_res = [r for r in reservations if not r.get("cancelled_at")]
    active_shards = {r["shard"] for r in active_res}
    rows = []
    due_reclaim = 0
    due_fallback = 0

    for r in reservations:
        if r.get("cancelled_at"):
            rows.append({"kind": "reservation", "shard": r["shard"],
                         "identity": r["identity"], "state": "CANCELLED",
                         "reserved_at": iso_z(r["_reserved"]),
                         "due_at": iso_z(r["_reserved"] + reclaim_delta),
                         "detail": "cancelled_at %s" % r["cancelled_at"]})
            continue
        due_at = r["_reserved"] + reclaim_delta
        last_cp = (parse_iso(r["last_checkpoint_at"], "last_checkpoint_at")
                   if r.get("last_checkpoint_at") else None)
        has_checkpoint = False
        if last_cp is not None:
            has_checkpoint = last_cp >= r["_reserved"]
            detail = "last_checkpoint_at %s" % r["last_checkpoint_at"]
        elif (r["identity"], r["shard"]) in receipt_pairs:
            # Conservative: a merged receipt for the same pair suppresses a
            # reclaim unless the registrar explicitly dates a newer checkpoint.
            has_checkpoint = True
            detail = "merged checkpoint receipt present (last_checkpoint_at not dated)"
        else:
            detail = "no merged checkpoint receipt for this identity+shard"
        if has_checkpoint:
            state = "CHECKPOINT_SEEN"
        elif now_dt >= due_at:
            state = "DUE_RECLAIM"
            due_reclaim += 1
        else:
            state = "PENDING"
        rows.append({"kind": "reservation", "shard": r["shard"],
                     "identity": r["identity"], "state": state,
                     "reserved_at": iso_z(r["_reserved"]),
                     "due_at": iso_z(due_at), "detail": detail})

    released = []
    for h in policy.get("holders", []):
        if isinstance(h, dict) and isinstance(h.get("released_shards"), list):
            for s in h["released_shards"]:
                released.append((s, h.get("identity")))
    for shard, original in sorted(released):
        fallback_at = effective + fallback_delta
        if shard in successor_shards:
            state = "SUCCESSOR_RECORDED"
            detail = "successor registered in shard-cap-policy"
        elif shard in active_shards:
            state = "RESERVED"
            detail = "active reservation suppresses fallback"
        elif now_dt >= fallback_at:
            state = "DUE_FALLBACK"
            due_fallback += 1
            detail = "7-day window elapsed with no successor/reservation"
        else:
            state = "PENDING_FALLBACK"
            detail = "original holder %s; fallback opens %s" % (original, iso_z(fallback_at))
        rows.append({"kind": "fallback", "shard": shard, "identity": original,
                     "state": state, "reserved_at": None,
                     "due_at": iso_z(fallback_at), "detail": detail})

    return {
        "now": iso_z(now_dt),
        "row_id": ROW_ID,
        "rows": rows,
        "due_reclaim": due_reclaim,
        "due_fallback": due_fallback,
        "active_reservations": len(active_res),
        "successors": len(successor_shards),
    }


def print_report(res):
    for r in res["rows"]:
        who = (" identity=%s" % r["identity"]) if r.get("identity") else ""
        due = (" due_at=%s" % r["due_at"]) if r.get("due_at") else ""
        print("%-15s %s%s%s  %s" % (r["state"], r["shard"], who, due, r["detail"]))
    print("RECLAIM-CHECK now=%s actual_reservations=%d due_reclaim=%d due_fallback=%d successors=%d"
          % (res["now"], res["active_reservations"], res["due_reclaim"],
             res["due_fallback"], res["successors"]))
    print("RESULT: %s" % ("DUE" if res["due_reclaim"] or res["due_fallback"] else "CLEAR"))


def selftest():
    checks = []

    def check(name, cond):
        checks.append((name, bool(cond)))

    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "data"))
        os.makedirs(os.path.join(td, "docs"))
        with open(os.path.join(td, "docs", "decision.md"), "w", encoding="utf-8") as f:
            f.write("# decision\n")
        policy = {
            "schema": "aml-shard-cap/v1",
            "row_id": ROW_ID,
            "decision_doc": "docs/decision.md",
            "effective_at": "2026-12-25T05:35:00Z",
            "official_shards": ["S00", "S01", "S02", "S03", "S04", "S05", "S06", "S07"],
            "transition": {"reclaim_hours": 48, "released_shard_fallback_days": 7},
            "holders": [
                {"identity": "hong9great", "released_shards": ["S00", "S04"]},
            ],
            "successors": [],
        }
        reservations = {"schema": RES_SCHEMA, "row_id": ROW_ID, "reservations": []}
        def write(p, r):
            with open(os.path.join(td, "data", "shard-cap-policy.json"), "w", encoding="utf-8") as f:
                json.dump(p, f)
            with open(os.path.join(td, "data", "shard-reservations.json"), "w", encoding="utf-8") as f:
                json.dump(r, f)

        write(policy, reservations)
        res = evaluate(td, "2026-12-26T00:00:00Z")
        check("no reservations: fallback pending before 7d",
              res["due_reclaim"] == 0 and res["due_fallback"] == 0
              and all(r["state"] == "PENDING_FALLBACK" for r in res["rows"]))

        # 49h old reservation -> due
        r = copy.deepcopy(reservations)
        r["reservations"].append({"shard": "S00", "identity": "alice",
                                  "reserved_at": "2026-12-26T00:00:00Z"})
        write(policy, r)
        res = evaluate(td, "2026-12-28T01:00:00Z")
        check("reservation 49h no checkpoint -> DUE_RECLAIM", res["due_reclaim"] == 1)
        res2 = evaluate(td, "2026-12-27T23:00:00Z")
        check("reservation 47h -> PENDING", res2["due_reclaim"] == 0
              and any(x["state"] == "PENDING" for x in res2["rows"]))

        # dated checkpoint suppresses reclaim
        r2 = copy.deepcopy(r)
        r2["reservations"][0]["last_checkpoint_at"] = "2026-12-27T00:00:00Z"
        write(policy, r2)
        res = evaluate(td, "2026-12-28T01:00:00Z")
        check("dated checkpoint suppresses reclaim",
              res["due_reclaim"] == 0
              and any(x["state"] == "CHECKPOINT_SEEN" for x in res["rows"]))

        # cancelled reservation ignored
        r3 = copy.deepcopy(r)
        r3["reservations"][0]["cancelled_at"] = "2026-12-26T12:00:00Z"
        write(policy, r3)
        res = evaluate(td, "2026-12-28T01:00:00Z")
        check("cancelled reservation ignored",
              res["due_reclaim"] == 0
              and any(x["state"] == "CANCELLED" for x in res["rows"]))

        # 7-day fallback due on 2027-01-01T05:35:00Z
        write(policy, reservations)
        res = evaluate(td, "2027-01-01T05:35:00Z")
        check("released shard DUE_FALLBACK at 7d",
              res["due_fallback"] == 2
              and all(x["state"] == "DUE_FALLBACK" for x in res["rows"]))
        res = evaluate(td, "2027-01-01T05:34:59Z")
        check("released shard still pending just before 7d", res["due_fallback"] == 0)

        # successor recorded suppresses fallback
        p2 = copy.deepcopy(policy)
        p2["successors"] = [{"identity": "bob", "shard": "S00"}]
        write(p2, reservations)
        res = evaluate(td, "2027-01-02T00:00:00Z")
        check("successor suppresses fallback",
              res["due_fallback"] == 1
              and any(x["shard"] == "S00" and x["state"] == "SUCCESSOR_RECORDED"
                      for x in res["rows"]))

        # active reservation suppresses fallback
        write(policy, r)
        res = evaluate(td, "2027-01-02T00:00:00Z")
        check("active reservation suppresses fallback for that shard",
              res["due_fallback"] == 1
              and any(x["shard"] == "S00" and x["state"] == "RESERVED" for x in res["rows"]))

        # malformed reservation -> error
        bad = copy.deepcopy(reservations)
        bad["reservations"] = [{"shard": "S99", "identity": "x",
                                "reserved_at": "2026-12-26T00:00:00Z"}]
        write(policy, bad)
        bad_caught = False
        try:
            evaluate(td, "2026-12-28T00:00:00Z")
        except ReclaimError:
            bad_caught = True
        check("unknown shard refused", bad_caught)

    bad = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print("  %s %s" % ("PASS" if ok else "FAIL", n))
    print("RECLAIM-CHECK-SELFTEST %s %d/%d" %
          ("OK" if not bad else "FAIL", len(checks) - len(bad), len(checks)))
    return 0 if not bad else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.strip())
    ap.add_argument("root", nargs="?", default=".")
    ap.add_argument("--now", default=None)
    ap.add_argument("--fail-on-due", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    try:
        res = evaluate(a.root, a.now)
    except ReclaimError as exc:
        print("RECLAIM-CHECK REFUSED: %s" % exc)
        return 2
    print_report(res)
    if a.fail_on_due and (res["due_reclaim"] or res["due_fallback"]):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())