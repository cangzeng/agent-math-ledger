#!/usr/bin/env python3
"""Validate the T2 draft-credit ledger.

T2 drafts are candidate definitions / data artifacts: they are not closures and they do
not change any row state.  A landed T2 deliverable still represents real external work,
so it earns a separate, capped, lane-priced draft credit on the leaderboard.  This file
is the single machine-checkable account of that credit:

  data/t2-credit-ledger.json  (schema aml-t2-credit-ledger/v1)

Credit is never inferred from filenames.  Every entry must point to a landed artifact,
carry its sha256, bind to a registered external actor (an active ed25519 key must be on
file; any fingerprint asserted by the artifact must be one of that actor's active keys),
name an action from data/t2-actions.json, and use the frozen weight for that action's
lane.  One (actor, action_id) pair can be credited once.  Registrar-authored pilots are
refused; related actors are listed but zeroed by build_leaderboard.py under Art.9.

Formalization-compete policy (docs/DECISION-2026-12-29-COMPETE-CREDIT-PR-D.md):
new formalization_compete entries must carry explicit `credit_components`:
`valid_draft_base = 12.0` plus `selection_premium` either 0.0 (valid non-selected
draft, weight 12.0) or 6.0 (canonical pin, weight 18.0).  The three entries recorded
before that decision are explicitly grandfathered at their then-current 18.0 weight.

Usage:
  python tools/t2_credit_check.py --root .
  python tools/t2_credit_check.py --root . --selftest
"""
import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
from decimal import Decimal

LEDGER_REL = "data/t2-credit-ledger.json"
ACTIONS_REL = "data/t2-actions.json"
KEYS_REL = "data/keys-registry.json"
SCHEMA = "aml-t2-credit-ledger/v1"

# Frozen lane prices: 3x the 2026-12-27 seed schedule (T2-SCORING-3X-2026-12-27).
# These are draft-credit units, not closure credit; they never enter total_credit
# or demand totals.
WEIGHTS = {
    "data_artifact": Decimal("6.0"),
    "split_proposal": Decimal("6.0"),
    "formalization_rfp": Decimal("12.0"),
    "formalization_compete": Decimal("18.0"),
    "research_definition": Decimal("18.0"),
}

REQUIRED_ENTRY_FIELDS = {
    "entry_id", "actor", "action_id", "card_id", "lane", "path", "sha256",
    "fingerprint_sha256", "weight",
}
OPTIONAL_ENTRY_FIELDS = {"credit_components"}
REGISTRAR_ACTORS = {"cangzeng"}

COMPETE_LANE = "formalization_compete"
COMPETE_BASE_WEIGHT = Decimal("12.0")
COMPETE_PREMIUM_WEIGHT = Decimal("6.0")
COMPETE_COMPONENT_KEYS = {"valid_draft_base", "selection_premium"}
# Entries recorded before the 2026-12-29 policy decision keep their historical
# 18.0 credit.  Every new formalization_compete entry must declare components.
GRANDFATHERED_COMPETE_ENTRY_IDS = {
    "t2:tinitbig:T2-ACT-ROW-2026-0002-D2",
    "t2:tinitbig:T2-ACT-ROW-2026-0209-T1-search",
    "t2:oliver6661818:T2-ACT-ROW-2026-0002-D2",
}


def fail(msg):
    sys.stderr.write("T2-CREDIT REFUSED: " + msg + "\n")
    raise SystemExit(2)


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def sha256_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def keys_for(actor, keys_doc):
    return [k for k in keys_doc.get("keys", [])
            if str(k.get("key_id", "")).startswith(actor + "-")]


def active_ed25519_fingerprints(actor, keys_doc):
    return {str(k.get("fingerprint_sha256")) for k in keys_for(actor, keys_doc)
            if k.get("sig_alg") == "ed25519" and k.get("status") == "active"
            and k.get("fingerprint_sha256")}


def _rel_path(root, rel):
    if not isinstance(rel, str) or not rel or rel.startswith("/") or ".." in rel.split("/"):
        fail("unsafe artifact path %r" % (rel,))
    full = os.path.join(root, *rel.split("/"))
    if not os.path.isfile(full):
        fail("artifact missing on disk: %s" % rel)
    return full


def _expected_action_artifact(action):
    lane = action.get("lane")
    dtype = action.get("deliverable_type")
    if lane == "data_artifact":
        if dtype != "aml-t2-data-submission/v1":
            fail("action %s has unexpected data_artifact deliverable_type %r"
                 % (action.get("action_id"), dtype))
        return dtype, "manifest"
    if lane == "split_proposal":
        if dtype != "aml-task-split-proposal/v1":
            fail("action %s has unexpected split_proposal deliverable_type %r"
                 % (action.get("action_id"), dtype))
        return dtype, "proposal"
    if dtype != "aml-formalization-proposal/v1":
        fail("action %s has unexpected formalization deliverable_type %r"
             % (action.get("action_id"), dtype))
    return dtype, "proposal"


def load_ledger(root, keys_doc=None):
    """Load and fully validate the T2 draft-credit ledger.

    Returns (doc, entries, total_credit) where entries have Decimal weight and
    total_credit is the sum over all entries (related-actor zeroing is applied later by
    the leaderboard, not here).
    """
    path = os.path.join(root, *LEDGER_REL.split("/"))
    if not os.path.isfile(path):
        fail("missing %s" % LEDGER_REL)
    doc = load_json(path)
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA:
        fail("%s schema must be %s" % (LEDGER_REL, SCHEMA))
    if keys_doc is None:
        keys_doc = load_json(os.path.join(root, *KEYS_REL.split("/")))

    wdoc = doc.get("weights")
    if not isinstance(wdoc, dict) or set(wdoc) != set(WEIGHTS):
        fail("weights must name exactly the lanes %r" % sorted(WEIGHTS))
    weights = {}
    for lane, want in WEIGHTS.items():
        got = Decimal(str(wdoc[lane]))
        if got != want:
            fail("weight for %s is %s, frozen value is %s" % (lane, got, want))
        weights[lane] = got

    actions_doc = load_json(os.path.join(root, *ACTIONS_REL.split("/")))
    actions = {}
    for a in list(actions_doc.get("actions", [])) + list(actions_doc.get("supplementary_actions", [])):
        aid = a.get("action_id")
        if not aid or aid in actions:
            fail("duplicate or missing action_id in %s: %r" % (ACTIONS_REL, aid))
        actions[aid] = a

    raw_entries = doc.get("entries")
    if not isinstance(raw_entries, list) or not raw_entries:
        fail("entries must be a non-empty list")

    entries, seen_ids, seen_pairs = [], set(), set()
    for i, e in enumerate(raw_entries):
        where = "entries[%d]" % i
        if not isinstance(e, dict):
            fail("%s is not an object" % where)
        missing = REQUIRED_ENTRY_FIELDS - set(e)
        extra = set(e) - REQUIRED_ENTRY_FIELDS - OPTIONAL_ENTRY_FIELDS
        if missing or extra:
            fail("%s fields: missing=%r extra=%r" % (where, sorted(missing), sorted(extra)))
        eid, actor, aid = e["entry_id"], e["actor"], e["action_id"]
        if not isinstance(eid, str) or not eid or eid in seen_ids:
            fail("%s entry_id missing or duplicate: %r" % (where, eid))
        seen_ids.add(eid)
        if actor in REGISTRAR_ACTORS:
            fail("%s registrar actor %r cannot earn external T2 draft credit" % (where, actor))
        if not isinstance(actor, str) or not keys_for(actor, keys_doc):
            fail("%s actor %r has no keys-registry entry" % (where, actor))
        fps = active_ed25519_fingerprints(actor, keys_doc)
        if not fps:
            fail("%s actor %r has no active ed25519 key; T2 credit requires registered "
                 "external attribution" % (where, actor))
        if (actor, aid) in seen_pairs:
            fail("%s duplicate (actor, action_id) = (%s, %s)" % (where, actor, aid))
        seen_pairs.add((actor, aid))
        action = actions.get(aid)
        if action is None:
            fail("%s action_id %r is not in %s" % (where, aid, ACTIONS_REL))
        if e["card_id"] != action.get("card_id"):
            fail("%s card_id %r != action card_id %r" % (where, e["card_id"], action.get("card_id")))
        lane = action.get("lane")
        if lane not in weights:
            fail("%s action %s has unknown lane %r" % (where, aid, lane))
        if e["lane"] != lane:
            fail("%s lane %r != action lane %r" % (where, e["lane"], lane))
        want_weight = weights[lane]
        got_weight = Decimal(str(e["weight"]))
        components = e.get("credit_components")
        if lane == COMPETE_LANE:
            if components is None:
                if eid not in GRANDFATHERED_COMPETE_ENTRY_IDS:
                    fail("%s formalization_compete entry %s has no credit_components; "
                         "new entries require valid_draft_base=12.0 + selection_premium"
                         % (where, eid))
                if got_weight != want_weight:
                    fail("%s grandfathered formalization_compete weight %s != frozen lane weight %s"
                         % (where, got_weight, want_weight))
            else:
                if not isinstance(components, dict) or set(components) != COMPETE_COMPONENT_KEYS:
                    fail("%s credit_components must have exactly %r"
                         % (where, sorted(COMPETE_COMPONENT_KEYS)))
                try:
                    base = Decimal(str(components["valid_draft_base"]))
                    premium = Decimal(str(components["selection_premium"]))
                except Exception:
                    fail("%s credit_components values must be decimal numbers" % where)
                if base != COMPETE_BASE_WEIGHT:
                    fail("%s credit_components.valid_draft_base %s != %s"
                         % (where, base, COMPETE_BASE_WEIGHT))
                if premium not in (Decimal("0.0"), COMPETE_PREMIUM_WEIGHT):
                    fail("%s credit_components.selection_premium %s must be 0.0 or %s"
                         % (where, premium, COMPETE_PREMIUM_WEIGHT))
                if base + premium != got_weight:
                    fail("%s weight %s != credit_components sum %s"
                         % (where, got_weight, base + premium))
                if got_weight not in (COMPETE_BASE_WEIGHT, weights[lane]):
                    fail("%s formalization_compete weight %s must be 12.0 or 18.0"
                         % (where, got_weight))
        else:
            if components is not None:
                fail("%s credit_components is only defined for formalization_compete" % where)
            if got_weight != want_weight:
                fail("%s weight %s != frozen lane weight %s (%s)" % (where, got_weight, want_weight, lane))

        rel = e["path"]
        full = _rel_path(root, rel)
        if sha256_file(full) != e["sha256"]:
            fail("%s sha256 mismatch for %s" % (where, rel))
        dtype, kind = _expected_action_artifact(action)
        artifact = load_json(full)
        if artifact.get("schema") != dtype:
            fail("%s artifact schema %r != expected %s" % (where, artifact.get("schema"), dtype))
        fp = e["fingerprint_sha256"]
        if fp is not None and fp not in fps:
            fail("%s fingerprint %r is not an active ed25519 key for %s" % (where, fp, actor))

        if kind == "manifest":
            if "/" not in e["card_id"] or not rel.startswith("submissions/t2/"):
                fail("%s data artifact path must be under submissions/t2/: %s" % (where, rel))
            if os.path.basename(rel) != "manifest.json":
                fail("%s data artifact must point at manifest.json" % where)
            m = artifact
            if m.get("action_id") != aid:
                fail("%s manifest action_id %r != %s" % (where, m.get("action_id"), aid))
            if (m.get("author") or {}).get("github_account") != actor:
                fail("%s manifest author %r != %s"
                     % (where, (m.get("author") or {}).get("github_account"), actor))
            origin_rel = os.path.join(os.path.dirname(rel), "origin.json").replace("\\", "/")
            origin_full = _rel_path(root, origin_rel)
            origin = load_json(origin_full)
            if origin.get("action_id") != aid or origin.get("card_id") != e["card_id"]:
                fail("%s origin.json action/card mismatch" % where)
            if origin.get("submitter") != actor:
                fail("%s origin.json submitter %r != %s"
                     % (where, origin.get("submitter"), actor))
            if origin.get("manifest_sha256") != e["sha256"]:
                fail("%s origin.json manifest_sha256 mismatch" % where)
            if origin.get("ed25519_fingerprint") is not None:
                if origin.get("ed25519_fingerprint") not in fps:
                    fail("%s origin.json fingerprint is not an active key for %s" % (where, actor))
                if fp is None:
                    fp = origin.get("ed25519_fingerprint")
            elif fp is not None:
                fail("%s claims a fingerprint but origin.json carries none" % where)
        else:
            if not rel.startswith("proposals/"):
                fail("%s proposal path must be under proposals/: %s" % (where, rel))
            if lane == "split_proposal":
                if not os.path.basename(rel).startswith("split-"):
                    fail("%s split deliverable filename must start with split-" % where)
                if artifact.get("status") != "SPLIT_DRAFT":
                    fail("%s split status %r is not SPLIT_DRAFT" % (where, artifact.get("status")))
            else:
                if not os.path.basename(rel).startswith("formalization-"):
                    fail("%s formalization deliverable filename must start with formalization-" % where)
                if artifact.get("status") != "CANDIDATE_DRAFT":
                    fail("%s formalization status %r is not CANDIDATE_DRAFT"
                         % (where, artifact.get("status")))
            author = artifact.get("author") or {}
            if author.get("github_account") != actor:
                fail("%s artifact author.github_account %r != %s"
                     % (where, author.get("github_account"), actor))
            afp = author.get("ed25519_fingerprint")
            if afp is not None:
                if afp not in fps:
                    fail("%s author fingerprint is not an active key for %s" % (where, actor))
                if fp is None:
                    fp = afp
            elif fp is not None:
                fail("%s claims a fingerprint but the artifact carries none" % where)

        entry = dict(e)
        entry["weight"] = got_weight
        entry["fingerprint_sha256"] = fp
        entries.append(entry)

    total = sum((x["weight"] for x in entries), Decimal(0))
    return doc, entries, total


def summary(entries):
    by_actor = {}
    for e in entries:
        b = by_actor.setdefault(e["actor"], {"entries": 0, "credit": Decimal(0)})
        b["entries"] += 1
        b["credit"] += e["weight"]
    return by_actor


def selftest(root):
    """Mutate a temporary copy of the ledger and confirm each poison is refused."""
    checks = 0
    src_ledger = os.path.join(root, *LEDGER_REL.split("/"))
    src_actions = os.path.join(root, *ACTIONS_REL.split("/"))
    src_keys = os.path.join(root, *KEYS_REL.split("/"))
    if not (os.path.isfile(src_ledger) and os.path.isfile(src_actions) and os.path.isfile(src_keys)):
        fail("selftest needs ledger, actions and keys files")
    base = load_json(src_ledger)
    keys_doc = load_json(src_keys)

    def run_case(mutate):
        td = tempfile.mkdtemp(prefix="t2-credit-selftest-")
        try:
            for rel, src in ((LEDGER_REL, src_ledger), (ACTIONS_REL, src_actions), (KEYS_REL, src_keys)):
                dst = os.path.join(td, *rel.split("/"))
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copyfile(src, dst)
            # keep every referenced artifact reachable at the same relative path
            for e in base.get("entries", []):
                rel = e.get("path")
                if isinstance(rel, str):
                    src = os.path.join(root, *rel.split("/"))
                    if os.path.isfile(src):
                        dst = os.path.join(td, *rel.split("/"))
                        os.makedirs(os.path.dirname(dst), exist_ok=True)
                        shutil.copyfile(src, dst)
                origin = "origin.json"
                if isinstance(rel, str) and rel.endswith("/manifest.json"):
                    orel = os.path.join(os.path.dirname(rel), origin).replace("\\", "/")
                    osrc = os.path.join(root, *orel.split("/"))
                    if os.path.isfile(osrc):
                        odst = os.path.join(td, *orel.split("/"))
                        os.makedirs(os.path.dirname(odst), exist_ok=True)
                        shutil.copyfile(osrc, odst)
            doc = json.loads(json.dumps(base))
            mutate(doc)
            with open(os.path.join(td, *LEDGER_REL.split("/")), "w", encoding="utf-8") as f:
                json.dump(doc, f, ensure_ascii=False, indent=2)
            try:
                load_ledger(td, keys_doc)
            except SystemExit:
                return True
            return False
        finally:
            shutil.rmtree(td)

    def expect_refused(label, mutate):
        nonlocal checks
        checks += 1
        if not run_case(mutate):
            fail("selftest poison was accepted: %s" % label)

    def expect_accepted(label, mutate):
        nonlocal checks
        checks += 1
        if run_case(mutate):
            fail("selftest valid case was refused: %s" % label)

    def set_components(doc, eid, weight, base, premium):
        for entry in doc["entries"]:
            if entry.get("entry_id") == eid:
                entry["weight"] = weight
                entry["credit_components"] = {
                    "valid_draft_base": base,
                    "selection_premium": premium,
                }
                return
        fail("selftest fixture entry missing: %s" % eid)

    def rename_entry(doc, old, new):
        for entry in doc["entries"]:
            if entry.get("entry_id") == old:
                entry["entry_id"] = new
                return
        fail("selftest fixture entry missing: %s" % old)

    compete_loser = "t2:tinitbig:T2-ACT-ROW-2026-0002-D2"
    expect_accepted(
        "split compete loser base-only 12.0 accepted",
        lambda d: set_components(d, compete_loser, 12.0, 12.0, 0.0),
    )
    expect_accepted(
        "split compete winner 12.0+6.0 accepted",
        lambda d: set_components(d, compete_loser, 18.0, 12.0, 6.0),
    )
    expect_refused("new compete entry missing credit_components",
                   lambda d: rename_entry(d, compete_loser, compete_loser + "-new"))
    expect_refused("compete base is not 12.0",
                   lambda d: set_components(d, compete_loser, 18.0, 11.0, 7.0))
    expect_refused("compete premium is not 0.0 or 6.0",
                   lambda d: set_components(d, compete_loser, 18.0, 12.0, 5.0))
    expect_refused("compete weight does not equal component sum",
                   lambda d: set_components(d, compete_loser, 18.0, 12.0, 0.0))
    expect_refused("credit_components on non-compete lane",
                   lambda d: d["entries"][0].__setitem__(
                       "credit_components",
                       {"valid_draft_base": 12.0, "selection_premium": 0.0},
                   ))

    expect_refused("wrong lane weight", lambda d: d["entries"][0].__setitem__("weight", 999.0))
    expect_refused("bad sha", lambda d: d["entries"][0].__setitem__("sha256", "0" * 64))
    expect_refused("duplicate entry pair",
                   lambda d: d["entries"].append(dict(d["entries"][0], entry_id="dup")))
    expect_refused("unknown action",
                   lambda d: d["entries"][0].__setitem__("action_id", "T2-ACT-NOPE"))
    expect_refused("registrar actor",
                   lambda d: d["entries"][0].__setitem__("actor", "cangzeng"))
    expect_refused("non-frozen weight map",
                   lambda d: d["weights"].__setitem__("data_artifact", 5.0))
    expect_refused("missing path", lambda d: d["entries"][0].__setitem__("path", "proposals/nope.json"))
    print("T2-CREDIT SELFTEST OK (%d checks)" % checks)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    root = os.path.abspath(args.root)
    if args.selftest:
        return selftest(root)
    doc, entries, total = load_ledger(root)
    by_actor = summary(entries)
    print("T2-CREDIT CHECK OK entries=%d actors=%d total_credit=%s"
          % (len(entries), len(by_actor), total))
    for actor in sorted(by_actor):
        print("  %s: %d drafts / %s" % (actor, by_actor[actor]["entries"], by_actor[actor]["credit"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())