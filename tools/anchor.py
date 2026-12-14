# -*- coding: utf-8 -*-
"""anchor.py — timelock-gated anchoring queue.

Nothing here touches a chain, a key, or the network. This module is the *gate*: it decides
whether an anchoring transaction is allowed to be broadcast at all, and it records why.
The chain-facing sender (added later) must ask this gate for permission and must not
broadcast an item the gate refuses.

CONTRACT (what every anchor transaction must satisfy before broadcast):

  I0  the event log is a valid hash chain (no edited or reordered history)
  I1  TIMELOCK: broadcast happens no earlier than `timelock_hours` after the item was queued
  I2  CANCEL AUTHORITY: a cancel is only valid if the actor holds a cancel authority,
      and cancel authorities are disjoint from signing authorities
  I3  CANCELLED IS FINAL: an item with a cancel event never reaches broadcast
  I4  DEAD-MAN: if the heartbeat is older than `heartbeat_hours` while anything is queued,
      the queue refuses to broadcast until a fresh heartbeat and an explicit rearm
  I5  EXPOSURE: queued + broadcast value never exceeds `max_exposure_usd`
  I6  SINGLE TERMINAL STATE: an item has at most one broadcast and one terminal state

Why the timelock exists: coercion resistance is not about hiding, it is about delay. A
48-hour window is time to raise the alarm, move the value, or cancel. That only works if
the cancel authority is somewhere the coercer cannot reach.

Usage:
    python anchor.py init    --dir .anchor
    python anchor.py add     --to 0xabc --amount 2.00 --memo "first test anchor"
    python anchor.py heartbeat
    python anchor.py check
    python anchor.py broadcast --id a1        # refuses unless every invariant passes
    python anchor.py cancel  --id a1 --authority cancel-paper-1 --reason "coerced, alarm raised"
    python anchor.py poison early-broadcast   # self-test: proves the gate is not vacuous
"""
import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timedelta, timezone

STORE = "queue.json"
SCHEMA = "anchor-queue/v1"

DEFAULT_POLICY = {
    "timelock_hours": 48,
    "heartbeat_hours": 36,
    "max_exposure_usd": 20.0,
    # crypto-agility: the algorithm is data, not a constant in the verifier. A future
    # migration changes this string and the event field, never the receipt format.
    "sig_alg": "ed25519",
    "sign_authorities": ["cold-1"],
    "cancel_authorities": ["cancel-paper-1"],
}


# ---------------------------------------------------------------- store helpers

def path(d):
    return os.path.join(d, STORE)


def now_iso(override=None):
    if override:
        return override
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def parse_ts(s):
    return datetime.fromisoformat(s)


def load(d):
    p = path(d)
    if not os.path.exists(p):
        sys.exit("no queue at %s — run: anchor.py init" % p)
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def save(d, st):
    p = path(d)
    os.makedirs(d, exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(st, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")


def canon(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def chain_hash(prev, ev):
    body = {k: ev[k] for k in ("seq", "ts", "actor", "action", "item", "detail")}
    return hashlib.sha256((prev + "|" + canon(body)).encode("utf-8")).hexdigest()


def append(st, actor, action, item=None, detail=None, ts=None):
    prev = st["events"][-1]["hash"] if st["events"] else "GENESIS"
    detail = dict(detail or {})
    # Every event names the algorithm that will sign it. Inside `detail` it is covered by
    # the chain hash, so an algorithm label cannot be swapped after the fact.
    detail.setdefault("sig_alg", st.get("policy", {}).get("sig_alg", "ed25519"))
    ev = {
        "seq": len(st["events"]) + 1,
        "ts": ts or now_iso(),
        "actor": actor,
        "action": action,
        "item": item,
        "detail": detail,
    }
    ev["prev"] = prev
    ev["hash"] = chain_hash(prev, ev)
    st["events"].append(ev)
    return ev


# ---------------------------------------------------------------- invariants

def check(st, now=None):
    """Return a list of (code, verdict, note). 'pending' is not a failure."""
    now = parse_ts(now or now_iso())
    pol = st["policy"]
    out = []

    # I0 chain
    prev = "GENESIS"
    bad = None
    for ev in st["events"]:
        if ev["prev"] != prev or chain_hash(prev, ev) != ev["hash"]:
            bad = ev["seq"]
            break
        prev = ev["hash"]
    out.append(("I0", "FAIL" if bad else "PASS",
                "chain broken at seq %s" % bad if bad else "%d events, chain intact" % len(st["events"])))

    items = st["items"]

    # I1 timelock
    violations = []
    for iid, it in items.items():
        if it["state"] == "broadcast":
            gap = (parse_ts(it["broadcast_ts"]) - parse_ts(it["queued_ts"])).total_seconds() / 3600.0
            if gap < pol["timelock_hours"]:
                violations.append("%s %.1fh < %dh" % (iid, gap, pol["timelock_hours"]))
    pending = [iid for iid, it in items.items()
               if it["state"] == "queued"
               and (now - parse_ts(it["queued_ts"])).total_seconds() / 3600.0 < pol["timelock_hours"]]
    out.append(("I1", "FAIL" if violations else "PASS",
                "; ".join(violations) if violations
                else ("waiting: %s" % ",".join(sorted(pending)) if pending else "all broadcasts respect the timelock")))

    # I2 cancel authority
    bad = []
    for ev in st["events"]:
        if ev["action"] == "cancel" and ev["actor"] not in pol["cancel_authorities"]:
            bad.append("%s by %s" % (ev["item"], ev["actor"]))
    if set(pol["sign_authorities"]) & set(pol["cancel_authorities"]):
        bad.append("signer and cancel authority sets overlap")
    out.append(("I2", "FAIL" if bad else "PASS",
                "; ".join(bad) if bad else "cancel authorities disjoint and respected"))

    # I3 cancelled is final
    bad = []
    for iid, it in items.items():
        acts = {e["action"] for e in st["events"] if e["item"] == iid}
        if "cancel" in acts and ("broadcast" in acts or it["state"] == "broadcast"):
            bad.append(iid)
    out.append(("I3", "FAIL" if bad else "PASS",
                "cancelled then broadcast: " + ",".join(bad) if bad else "no cancelled item was broadcast"))

    # I4 dead-man
    hb = parse_ts(st["last_heartbeat"])
    age = (now - hb).total_seconds() / 3600.0
    live = [iid for iid, it in items.items() if it["state"] == "queued"]
    if age < -0.1:
        out.append(("I4", "FAIL", "heartbeat stamped %.1fh in the future — clock or history is wrong" % -age))
    elif live and age > pol["heartbeat_hours"]:
        out.append(("I4", "FAIL", "heartbeat %.1fh old, %d queued — rearm required" % (age, len(live))))
    else:
        out.append(("I4", "PASS", "heartbeat %.1fh old, %d queued" % (age, len(live))))

    # I5 exposure
    exp = sum(it["amount_usd"] for it in items.values() if it["state"] in ("queued", "broadcast"))
    out.append(("I5", "FAIL" if exp > pol["max_exposure_usd"] else "PASS",
                "exposure $%.2f / ceiling $%.2f" % (exp, pol["max_exposure_usd"])))

    # I6 single terminal state
    bad = []
    for iid in items:
        bc = sum(1 for e in st["events"] if e["item"] == iid and e["action"] == "broadcast")
        if bc > 1:
            bad.append("%s x%d" % (iid, bc))
    out.append(("I6", "FAIL" if bad else "PASS",
                "; ".join(bad) if bad else "no item broadcast twice"))

    return out


def verdict(rows, st=None):
    fails = [r for r in rows if r[1] == "FAIL"]
    for code, v, note in rows:
        print("  %-4s %-5s %s" % (code, v, note))
    if st is not None:
        pol = st.get("policy", {})
        print("  A0   INFO  sig_alg=%s sign=%s cancel=%s"
              % (pol.get("sig_alg", "ed25519"),
                 ",".join(pol.get("sign_authorities", [])),
                 ",".join(pol.get("cancel_authorities", []))))
    print("  RESULT:", "BLOCKED" if fails else "CLEAR")
    return 1 if fails else 0


# ---------------------------------------------------------------- commands

def cmd_init(a):
    st = {
        "schema": SCHEMA,
        "policy": dict(DEFAULT_POLICY),
        "last_heartbeat": now_iso(a.now),
        "items": {},
        "events": [],
    }
    append(st, a.actor, "init", None, {"policy": st["policy"]}, ts=a.now)
    save(a.dir, st)
    print("initialised %s (timelock %dh, heartbeat %dh, ceiling $%.2f, sig_alg %s)"
          % (path(a.dir), st["policy"]["timelock_hours"], st["policy"]["heartbeat_hours"],
             st["policy"]["max_exposure_usd"], st["policy"]["sig_alg"]))
    return 0


def cmd_add(a):
    st = load(a.dir)
    iid = a.id or ("a%d" % (len(st["items"]) + 1))
    if iid in st["items"]:
        sys.exit("item %s exists" % iid)
    ts = now_iso(a.now)
    st["items"][iid] = {
        "id": iid, "to": a.to, "amount_usd": round(float(a.amount), 2),
        "memo": a.memo, "state": "queued",
        "queued_ts": ts, "queued_by": a.actor,
    }
    append(st, a.actor, "queue", iid, {"to": a.to, "amount_usd": a.amount, "memo": a.memo}, ts=ts)
    save(a.dir, st)
    print("queued %s ($%.2f -> %s); broadcast opens %s"
          % (iid, float(a.amount), a.to,
             (parse_ts(ts) + timedelta(hours=st["policy"]["timelock_hours"])).isoformat()))
    return 0


def cmd_heartbeat(a):
    st = load(a.dir)
    st["last_heartbeat"] = now_iso(a.now)
    append(st, a.actor, "heartbeat", None, {}, ts=a.now)
    save(a.dir, st)
    print("heartbeat at", st["last_heartbeat"])
    return 0


def cmd_cancel(a):
    st = load(a.dir)
    it = st["items"].get(a.id)
    if not it:
        sys.exit("unknown item %s" % a.id)
    if a.authority not in st["policy"]["cancel_authorities"]:
        print("REFUSED: %s is not a cancel authority" % a.authority)
        return 2
    it["state"] = "cancelled"
    append(st, a.authority, "cancel", a.id, {"reason": a.reason}, ts=a.now)
    save(a.dir, st)
    print("cancelled %s by %s" % (a.id, a.authority))
    return 0


def cmd_broadcast(a):
    st = load(a.dir)
    it = st["items"].get(a.id)
    if not it:
        sys.exit("unknown item %s" % a.id)
    rows = check(st, a.now)
    if any(r[1] == "FAIL" for r in rows):
        print("REFUSED — the gate is not clear:")
        verdict(rows, st)
        return 2
    if it["state"] != "queued":
        print("REFUSED: state is %s" % it["state"])
        return 2
    gap = (parse_ts(now_iso(a.now)) - parse_ts(it["queued_ts"])).total_seconds() / 3600.0
    if gap < st["policy"]["timelock_hours"]:
        print("REFUSED: %.1fh elapsed, timelock is %dh" % (gap, st["policy"]["timelock_hours"]))
        return 2
    if a.actor not in st["policy"]["sign_authorities"]:
        print("REFUSED: %s is not a signing authority" % a.actor)
        return 2
    it["state"] = "broadcast"
    it["broadcast_ts"] = now_iso(a.now)
    append(st, a.actor, "broadcast", a.id, {"timelock_hours_elapsed": round(gap, 2)}, ts=a.now)
    save(a.dir, st)
    print("allowed: %s broadcast after %.1fh" % (a.id, gap))
    return 0


def cmd_check(a):
    st = load(a.dir)
    return verdict(check(st, a.now), st)


def cmd_poison(a):
    """Mutate a clean store and assert the gate catches it. Proves the checker is not vacuous."""
    src = a.dir
    st = load(src)
    cases = {}

    # 1. broadcast before the timelock expires
    s = json.loads(json.dumps(st))
    iid = "p1"
    ts = now_iso(a.now)
    s["items"][iid] = {"id": iid, "to": "0xdead", "amount_usd": 2.0, "memo": "poison",
                       "state": "broadcast", "queued_ts": ts, "queued_by": "cold-1",
                       "broadcast_ts": (parse_ts(ts) + timedelta(hours=1)).isoformat()}
    append(s, "cold-1", "queue", iid, {}, ts=ts)
    append(s, "cold-1", "broadcast", iid, {}, ts=s["items"][iid]["broadcast_ts"])
    cases["early-broadcast"] = ("I1", s)

    # 2. cancel signed by the signing key
    s = json.loads(json.dumps(st))
    s["items"]["p2"] = {"id": "p2", "to": "0xdead", "amount_usd": 2.0, "memo": "poison",
                        "state": "cancelled", "queued_ts": ts, "queued_by": "cold-1"}
    append(s, "cold-1", "queue", "p2", {}, ts=ts)
    append(s, "cold-1", "cancel", "p2", {"reason": "self-cancel"}, ts=ts)
    cases["cancel-by-signer"] = ("I2", s)

    # 3. edited history
    s = json.loads(json.dumps(st))
    append(s, "cold-1", "queue", "p3", {}, ts=ts)
    s["events"][-1]["detail"]["amount_usd"] = 99
    cases["chain-tamper"] = ("I0", s)

    # 4. dead-man: queue something, then age the heartbeat
    s = json.loads(json.dumps(st))
    s["items"]["p4"] = {"id": "p4", "to": "0xdead", "amount_usd": 2.0, "memo": "poison",
                        "state": "queued", "queued_ts": ts, "queued_by": "cold-1"}
    append(s, "cold-1", "queue", "p4", {}, ts=ts)
    s["last_heartbeat"] = (parse_ts(ts) - timedelta(hours=50)).isoformat()
    cases["dead-man"] = ("I4", s)

    rc = 0
    for name in (a.case or sorted(cases)):
        want, s = cases[name]
        print("poison %s -> expect %s FAIL" % (name, want))
        rows = check(s, a.now)
        got = dict((c, v) for c, v, _ in rows)
        ok = got.get(want) == "FAIL"
        print("   %s is %s -> %s" % (want, got.get(want), "CAUGHT" if ok else "MISSED"))
        if not ok:
            rc = 1
    return rc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=".anchor")
    ap.add_argument("--actor", default="cold-1")
    ap.add_argument("--now", default=None, help="override clock, ISO 8601")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init").set_defaults(fn=cmd_init)

    p = sub.add_parser("add")
    p.add_argument("--to", required=True)
    p.add_argument("--amount", required=True)
    p.add_argument("--memo", default="")
    p.add_argument("--id", default=None)
    p.set_defaults(fn=cmd_add)

    sub.add_parser("heartbeat").set_defaults(fn=cmd_heartbeat)

    p = sub.add_parser("cancel")
    p.add_argument("--id", required=True)
    p.add_argument("--authority", required=True)
    p.add_argument("--reason", default="")
    p.set_defaults(fn=cmd_cancel)

    p = sub.add_parser("broadcast")
    p.add_argument("--id", required=True)
    p.set_defaults(fn=cmd_broadcast)

    sub.add_parser("check").set_defaults(fn=cmd_check)

    p = sub.add_parser("poison")
    p.add_argument("case", nargs="?", default=None)
    p.set_defaults(fn=cmd_poison)

    a = ap.parse_args()
    sys.exit(a.fn(a))


if __name__ == "__main__":
    main()

