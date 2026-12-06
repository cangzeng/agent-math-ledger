#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GENERATIVITY-GATE checker — stdlib only, no content-ledger writes.

Checks queue/candidates.json and audit/samples.json against the minimal schema:
- unique object_id, enum fields;
- S/A admitted/routed/active require minimal_decidable_avatar and negative_result_entry;
- C must be quarantined_flag/candidate, domain_slot=none, never routed;
- B must not be admitted/routed/active;
- reproduction pass requires child_count>=3; migration pass requires base_count>=2;
- admitted + domain_slot != none requires primary_domain;
- rejected duplicate must carry a blocking item.
"""
import json
import os
import sys

TIERS = {"S", "A", "B", "C"}
STATUS = {"candidate", "screening", "quarantined_flag", "admitted", "domain_routed",
          "active", "closed", "rejected", "retired", "withdrawn"}
DOMAINS = {"math", "physics", "falsification", "none"}
ROUTED = {"admitted", "domain_routed", "active"}
REQ = ["object_id", "source_vein", "title", "domain_slot", "primary_domain",
       "minimal_decidable_avatar", "decidability_gate", "reproduction_gate",
       "migration_gate", "falsifiability_gate", "tier", "parent_family",
       "negative_result_entry", "status", "review", "history"]


def fail(msgs, m):
    msgs.append(m)


def check_one(c, msgs):
    oid = c.get("object_id", "?")
    for k in REQ:
        if k not in c:
            fail(msgs, f"{oid}: missing {k}")
    if c.get("tier") not in TIERS:
        fail(msgs, f"{oid}: bad tier")
    if c.get("status") not in STATUS:
        fail(msgs, f"{oid}: bad status")
    if c.get("domain_slot") not in DOMAINS:
        fail(msgs, f"{oid}: bad domain_slot")
    if c.get("primary_domain") not in (None, "math", "physics", "falsification"):
        fail(msgs, f"{oid}: bad primary_domain")
    tier, status = c.get("tier"), c.get("status")
    avatar = str(c.get("minimal_decidable_avatar") or "").strip()
    neg = c.get("negative_result_entry")
    if tier in ("S", "A") and status in ROUTED:
        if not avatar:
            fail(msgs, f"{oid}: {tier}/{status} without minimal_decidable_avatar")
        if not neg:
            fail(msgs, f"{oid}: {tier}/{status} without negative_result_entry")
    if tier == "C":
        if status in ROUTED:
            fail(msgs, f"{oid}: C cannot be {status}")
        if c.get("domain_slot") != "none":
            fail(msgs, f"{oid}: C must have domain_slot=none")
    if tier == "B" and status in ROUTED:
        fail(msgs, f"{oid}: B cannot be {status} (benchmark only)")
    if status in ROUTED and c.get("domain_slot") != "none" and not c.get("primary_domain"):
        fail(msgs, f"{oid}: routed row without primary_domain")
    rg = c.get("reproduction_gate", {})
    mg = c.get("migration_gate", {})
    if rg.get("pass") and int(rg.get("child_count", 0)) < 3:
        fail(msgs, f"{oid}: reproduction pass with child_count<3")
    if mg.get("pass") and int(mg.get("base_count", 0)) < 2:
        fail(msgs, f"{oid}: migration pass with base_count<2")
    if status == "rejected" and not c.get("review", {}).get("blocking_items"):
        fail(msgs, f"{oid}: rejected without blocking item")
    if c.get("source_vein") not in ("cangzeng", "lefttosolve", "manual"):
        fail(msgs, f"{oid}: bad source_vein")


def check_file(path, msgs):
    data = json.load(open(path, encoding="utf-8"))
    if not isinstance(data, list):
        fail(msgs, path + ": root not list")
        return
    ids = set()
    for c in data:
        oid = c.get("object_id")
        if oid in ids:
            fail(msgs, f"duplicate object_id {oid}")
        ids.add(oid)
        check_one(c, msgs)
    # status partition: candidates.json is the TOTAL POOL, not the unresolved pool.
    # Every record carries exactly one status; the sum must equal the pool size.
    counts = {s: sum(1 for c in data if c.get("status") == s) for s in STATUS}
    part = sum(counts.values())
    if part != len(data):
        fail(msgs, f"{os.path.basename(path)}: status partition {part} != pool {len(data)}")
    print(f"{os.path.basename(path)}: {len(data)} records, status={ {k:v for k,v in counts.items() if v} }, {len(msgs)} findings")


def main(base):
    msgs = []
    for p in ("queue/candidates.json", "audit/samples.json"):
        fp = os.path.join(base, p)
        if not os.path.exists(fp):
            fail(msgs, "missing " + p)
            continue
        check_file(fp, msgs)
    if msgs:
        print("XGATE REJECT")
        for m in msgs:
            print("  " + m)
        return 1
    print("XGATE PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))))
