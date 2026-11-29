#!/usr/bin/env python3
# check_register_v03.py — MERGED verification entry, authored against the ACTUAL on-chain
# v0.2 source (2026-11-28). Contains: every on-chain v0.2 gate (F1/F2/F3/F5, history,
# beacon, Art.4, dual-lane scoreboard) + v0.3 Art.12-14 gates + three real fixes.
# FIXLOG: (a) RULEBOOK GATE is now a REAL gate (missing/DRAFT/garbage tag -> exit 1;
#         on-chain v0.2 printed BLOCK but exited 0 — pre-existing fake gate, now closed);
#     (b) duel lifecycle gains SPENT/VOID (D-3 flip is TRANSACTIONAL: the closing PR must
#         carry the partner row's duel-elimination entry, else reject);
#     (c) rows are indexed by row_id FIELD; filename != row_id -> reject.
# Exit 0 accept / exit 1 reject. Stdlib only.
import json, sys, os, glob, hashlib, re
from collections import Counter

WEIGHTS = {"Pi": 10, "U": 8, "Sigma": 4, "L1": 2, "L2": 3, "L3": 0.5, "L0": 0}
STATES = {"VERIFIED", "FALSIFIED", "SUSPENDED"}
SIX = ["object_registration", "proposition_registration", "certificate_status",
       "protocol_slots", "budget", "history"]
TOPLEVEL_EXTRA = {"replaces", "planted_defect"}   # v0.3 whitelisted top-level fields
REGISTRAR = "registrar"
BEACON_ID = "ROW-2026-0006"
REG_EVENTS = ("registered", "beacon_registered", "registrar_own_claim_demoted")

def fail(msg):
    print(f"CHECK REJECT: {msg}"); sys.exit(1)

def legal_transition(prev, nxt, marks):
    if prev is None:
        return nxt in STATES, "initial state must be legal"
    if prev == "SUSPENDED":
        return True, "SUSPENDED may go anywhere"
    if prev in ("VERIFIED", "FALSIFIED"):
        if nxt == prev: return True, "absorbing"
        if nxt == "SUSPENDED":
            has_dual = any("previously passed" in str(m) and "later undecidable" in str(m) for m in marks)
            return has_dual, "-> SUSPENDED requires dual marks"
        return False, "no direct VERIFIED<->FALSIFIED"
    return False, "unknown previous state"

def load(rows_dir):
    rows = {}
    for p in sorted(glob.glob(os.path.join(rows_dir, "*.json"))):
        r = json.load(open(p, encoding="utf-8"))
        rid = r.get("row_id")
        if not rid: fail(f"{p}: row_id missing")
        if rid != os.path.basename(p)[:-5]:
            fail(f"{rid}: filename != row_id (index by row_id field; see FIXLOG c)")
        if rid in rows: fail(f"{rid}: duplicate row_id")
        rows[rid] = r
    return rows

def base_check(rid, r):
    allowed = set(SIX + ["row_id"]) | TOPLEVEL_EXTRA
    if not set(r.keys()) <= allowed: fail(f"{rid}: illegal top-level fields")
    if any(k not in r for k in SIX + ["row_id"]): fail(f"{rid}: missing six-field component")
    cs = r["certificate_status"]
    if cs.get("state") not in STATES: fail(f"{rid}: illegal state {cs.get('state')!r}")
    if cs.get("marker_scope") != "certificate-only": fail(f"{rid}: Art.3 marker_scope")
    for L in ("L0", "L1", "L2", "L3"):
        if L not in cs.get("alignment", {}): fail(f"{rid}: alignment layer {L} missing")
    if cs["state"] == "VERIFIED" and not cs.get("certificates"):
        fail(f"{rid}: VERIFIED without certificate")
    hist = r["history"]
    if not hist: fail(f"{rid}: history empty")
    if not str(hist[0].get("event", "")).startswith(REG_EVENTS):
        fail(f"{rid}: first history event must be a registration event")
    prev, marks = "SUSPENDED", []
    for h in hist:
        if "timestamp" not in h or "event" not in h: fail(f"{rid}: history entry lacks ts/event")
        ev = str(h.get("event", ""))
        if "reverif" in ev.lower() or "re-verif" in ev.lower():
            marks += [h.get("note", ""), h.get("source", "")]
        if ev == "state_transition":
            ok, why = legal_transition(prev, h.get("to"), marks)
            if not ok: fail(f"{rid}: illegal transition {prev}->{h.get('to')}: {why}")
            prev = h.get("to")
    if prev != cs["state"]:
        fail(f"{rid}: history ends at {prev}, certificate_status says {cs['state']}")
    for k in ("t", "L", "k", "E"):
        if k not in r["budget"]: fail(f"{rid}: budget component {k} missing")
    for c in cs.get("certificates", []):
        if c.get("class") == "I-" and c.get("type") in WEIGHTS:
            fail(f"{rid}: Art.4: I- certificate class empty by definition")

# ---------- v0.3 gates ----------
def gate_conjecture(rows):
    for rid, r in rows.items():
        if r["object_registration"].get("lane") == "conjecture":
            pr = r["proposition_registration"]
            if pr.get("settlement_certificate_class") not in ("Pi", "U", "Sigma"):
                fail(f"{rid}: C-1 settlement_certificate_class missing/illegal")
            if not pr.get("refutation_shape"): fail(f"{rid}: C-2 refutation_shape missing (essay-gate)")
    cnt = Counter()
    for rid, r in rows.items():
        if r["object_registration"].get("lane") == "conjecture" and r["certificate_status"]["state"] == "SUSPENDED":
            claimant = next((str(h.get("actor", "?")) for h in r["history"]
                             if str(h.get("event", "")).startswith("registered")), "?")
            cnt[claimant] += 1
    for c, n in cnt.items():
        if n > 3: fail(f"C-4: claimant {c} holds {n} SUSPENDED conjectures (cap 3)")

def duel_refuted_normally(r):
    return any("refutation" in str(h.get("event", "")).lower() and
               "duel" not in str(h.get("event", "")).lower() for h in r["history"])

def gate_duel(rows):
    links = {rid: r for rid, r in rows.items()
             if r["object_registration"].get("link_type") == "duel"}
    seen = set()
    for rid, r in links.items():
        a = r["object_registration"].get("duel_a"); b = r["object_registration"].get("duel_b")
        if not a or not b or a == b or a == rid or b == rid: fail(f"{rid}: D-1 reflexive/malformed link")
        if a not in rows or b not in rows: fail(f"{rid}: D-1 endpoint {a if a not in rows else b} missing")
        pair = tuple(sorted([a, b]))
        if pair in seen: fail(f"{rid}: D-1 duplicate link {pair}")
        seen.add(pair)
        phase = r["object_registration"].get("link_phase", "ACTIVE" if r["certificate_status"]["state"] == "VERIFIED" else "PENDING")
        sa = rows[a]["certificate_status"]["state"]; sb = rows[b]["certificate_status"]["state"]
        if r["certificate_status"]["state"] == "VERIFIED" and phase == "ACTIVE":
            if sa != "SUSPENDED" or sb != "SUSPENDED":
                # D-3 transactional flip: exactly one endpoint closed -> partner must carry elimination entry
                closed, other = (a, b) if sa == "VERIFIED" else (b, a) if sb == "VERIFIED" else (None, None)
                if closed:
                    if rows[other]["certificate_status"]["state"] != "FALSIFIED":
                        fail(f"{rid}: duel elimination pending: {other} must be FALSIFIED in this PR (D-3 transactional)")
                    if not any("duel elimination" in str(h.get("event", "")) and closed in str(h.get("evidence", ""))
                               for h in rows[other]["history"]):
                        fail(f"{rid}: D-3: {other} lacks duel-elimination entry citing {closed}")
                else:
                    fail(f"{rid}: D-2: ACTIVE verified link requires both endpoints SUSPENDED")
        if r["certificate_status"]["state"] in ("VERIFIED", "SUSPENDED"):
            for e in (a, b):  # D-5 void rule
                if rows[e]["certificate_status"]["state"] == "FALSIFIED" and duel_refuted_normally(rows[e]):
                    if r["object_registration"].get("link_phase") != "VOID":
                        fail(f"{rid}: D-5: endpoint {e} refuted independently; link must be VOID")

def gate_repair(rows):
    for rid, r in rows.items():
        cid = r.get("replaces")
        if not cid: continue
        if cid not in rows: fail(f"{rid}: R-1 corpse {cid} not found")
        corpse = rows[cid]
        if corpse["certificate_status"]["state"] != "FALSIFIED":
            fail(f"{rid}: R-1 corpse {cid} is not FALSIFIED")
        a1 = next((str(h.get("actor", "")) for h in r["history"] if str(h.get("event", "")).startswith("registered")), "")
        a2 = next((str(h.get("actor", "")) for h in corpse["history"] if str(h.get("event", "")).startswith("registered")), "")
        if a1 != a2: fail(f"{rid}: R-5: only the claimant may repair (trailer mismatch)")
        n_ref = len([h for h in corpse["history"] if "refutation" in str(h.get("event", "")).lower()])
        n_resp = len([h for h in r["history"] if str(h.get("event", "")).startswith("repair-response")])
        if n_resp != n_ref: fail(f"{rid}: R-2 responses {n_resp} != corpse refutations {n_ref}")
        if r["proposition_registration"].get("refutation_shape") == corpse["proposition_registration"].get("refutation_shape"):
            fail(f"{rid}: R-3 refutation_shape unchanged")

def rulebook_gate(tag_spec):
    """REAL gate (FIX a): no tag / DRAFT / malformed -> exit 1."""
    if not tag_spec: fail("RULEBOOK GATE: no --rulebook-tag; DRAFT cannot pass (real gate)")
    m = re.fullmatch(r"([^@]+)@([0-9a-f]{40})", tag_spec)
    if not m: fail("RULEBOOK GATE: tag must be TAG@40-hex-sha")
    rb = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "RULEBOOK-v0.3.md")
    if not os.path.exists(rb): fail("RULEBOOK GATE: v0.3 rulebook file missing")
    first = open(rb, encoding="utf-8").readline()
    if "DRAFT" in first.upper(): fail("RULEBOOK GATE: rulebook still DRAFT")
    if "FROZEN" not in first.upper(): fail("RULEBOOK GATE: no FROZEN marker")
    d = hashlib.sha256(open(rb, "rb").read()).hexdigest()
    print(f"RULEBOOK GATE: PASS frozen_at={m.group(1)}@{m.group(2)[:8]} local_sha256={d[:12]}")

def registration_actor(r):
    """The actor whose registration event opened the row (first REG_EVENTS entry)."""
    return next((str(h.get("actor", "")) for h in r["history"]
                 if str(h.get("event", "")).startswith(REG_EVENTS)), None)


def scoreboard(rows):
    if not rows: fail("rows/ is empty: an empty register cannot produce a valid scoreboard")
    if BEACON_ID not in rows: fail(f"beacon row {BEACON_ID} missing")
    demand = calibration = registrar = self_dealt = 0.0
    for rid, r in rows.items():
        cs = r["certificate_status"]; w = 0.0
        for c in cs.get("certificates", []): w = max(w, WEIGHTS.get(c.get("type", ""), 0))
        ack = 0.0
        for h in r["history"]:
            if h.get("event") in ("alignment_closure", "repair-response") and h.get("accepted", True) is not False:
                w2 = WEIGHTS.get(h.get("layer", "L2"), 0)
                if h.get("event") == "repair-response":
                    ack = min(6.0, ack + w2)
                else:
                    w = max(w, w2)
        w += ack
        gen, rr = 0, r
        while rr.get("replaces") and rr["replaces"] in rows:
            gen += 1; rr = rows[rr["replaces"]]
        if gen: w *= 0.5 ** gen
        closure_actor = next((h.get("actor") for h in reversed(r["history"])
                              if h.get("event") in ("state_transition", "Sigma trace closure",
                                                    "certificate_closure", "alignment_closure")), None)
        claimant = registration_actor(r)
        same_actor = bool(claimant and closure_actor and claimant == closure_actor
                          and closure_actor != REGISTRAR)
        if closure_actor == REGISTRAR:
            lane = "registrar"
        elif same_actor:
            # Self-dealt closure: same actor string opened and closed the row. This is the
            # machine-checkable half of the self-dealing floor. Same-trailer sockpuppetry
            # still needs a claimant_key field and is NOT claimed here.
            lane = "self"
            self_dealt += w
        elif w == 0:
            lane = "calibration"
        else:
            lane = "demand"
        if lane == "registrar": registrar += w
        elif lane == "calibration": calibration += w
        elif lane == "demand": demand += w
        print(f"  {rid:32s} {lane:11s} {w:5.1f}")
    print(f"  EXTERNAL DEMAND TOTAL : {demand:5.1f}  (threshold >=4 at day 90)")
    print(f"  CALIBRATION (L0+0)    : {calibration:5.1f}  (NOT demand evidence)")
    print(f"  REGISTRAR-AUTHORED    : {registrar:5.1f}  (excluded)")
    print(f"  SELF-DEALTING         : {self_dealt:5.1f}  (same-actor closure; excluded)")
    return demand

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    rows_dir = args[0] if args else "rows"
    tag_spec = None
    if "--rulebook-tag" in sys.argv:
        i = sys.argv.index("--rulebook-tag")
        if i + 1 < len(sys.argv): tag_spec = sys.argv[i + 1]
    rulebook_gate(tag_spec)
    rows = load(rows_dir)
    for rid, r in rows.items(): base_check(rid, r)
    gate_conjecture(rows); gate_duel(rows); gate_repair(rows)
    scoreboard(rows)
    print("CHECKER v0.3-MERGED DONE.")

if __name__ == "__main__":
    main()
