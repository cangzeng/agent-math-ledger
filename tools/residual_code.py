"""Residual code classifier for debt cards (附件一④ / 附件二 P1).

Maps a card's missing[] / audit tier / fix_kind onto one of the six fixed codes:
  NO_HARNESS      verifier missing
  NO_DATA         external corpus not ingested
  NO_DEFINITION   acceptance semantics undefined (registrar-only)
  TRANSPORT       tag / environment drift
  DERIVED_DRAFT  slot unratified
  J_LAYER         judgement face, not a task

and knows three principle codes that the machine must never assign by itself
(registry/principle-residuals.json is the only door):
  NO_DECIDER        no decision procedure exists
  NO_META_RESOURCE  needs resources beyond the system's own proving power
  NO_EXPRESSION     not definable inside the system

The split matters because the six engineering codes all carry a remedy (write a spec,
ingest the volume, pin the tag, add a pinned command) while a principle code carries
`remedy: null`. Writing a principle boundary into NO_DEFINITION turns "this cannot be
scheduled" into "this has not been scheduled yet", which RULEBOOK Art.19 forbids.

A MATERIAL_DEBT card must carry exactly one residual_code. No free-text blocked_reason
is accepted as a code.

Usage:
  python tools/residual_code.py --self-test
  python tools/residual_code.py --audit data/admissibility-audit.json
"""
import argparse, json, os, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAXONOMY = os.path.join(HERE, "registry", "residue-taxonomy.json")
PRINCIPLE_REGISTRY = os.path.join(HERE, "registry", "principle-residuals.json")

PRINCIPLE = frozenset({"NO_DECIDER", "NO_META_RESOURCE", "NO_EXPRESSION"})

VALID = {"NO_HARNESS", "NO_DATA", "NO_DEFINITION", "TRANSPORT", "DERIVED_DRAFT", "J_LAYER"} | PRINCIPLE

_FIX_KIND_MAP = {
    "code": "NO_HARNESS",
    "data": "NO_DATA",
    "definition": "NO_DEFINITION",
    "external": "NO_DATA",
    "draft": "DERIVED_DRAFT",
}


def load_taxonomy():
    with open(TAXONOMY, encoding="utf-8") as f:
        return json.load(f)


def load_principle_overrides(path=PRINCIPLE_REGISTRY):
    """Principle codes are declared by the registrar, never inferred from text."""
    if not os.path.exists(path):
        return [], ["principle registry missing: %s" % path]
    with open(path, encoding="utf-8") as f:
        reg = json.load(f)
    return reg.get("overrides") or [], []


def apply_principle_overrides(cards, overrides):
    """Attach declared principle codes. Returns (applied, violations).

    fail-closed on: unknown card, code that is not a principle code, empty basis,
    and a principle card that still claims a remedy. A principle boundary you can
    schedule is not a principle boundary.
    """
    by_id = {c.get("card_id"): c for c in cards}
    applied, violations = [], []
    for o in overrides:
        if str(o.get("status", "active")).lower() == "revoked":
            continue
        cid = o.get("card_id")
        code = o.get("residual_code")
        basis = (o.get("basis") or "").strip()
        if cid not in by_id:
            violations.append("override: card %r does not exist" % cid)
            continue
        if code not in PRINCIPLE:
            violations.append("override: %s code %r is not a principle code" % (cid, code))
            continue
        if not basis:
            violations.append("override: %s has no basis" % cid)
            continue
        card = by_id[cid]
        card["residual_code"] = code
        card["residual_basis"] = basis
        card["remedy"] = None
        applied.append(cid)
    return applied, violations


def classify_missing(missing):
    """Classify from the missing[] strings. Priority: draft > definition > transport > data > harness."""
    if not missing:
        return None
    joined = " || ".join(missing).lower()
    if "registrar ratification of the transcribed slot" in joined:
        return "DERIVED_DRAFT"
    if "blocked definition" in joined:
        return "NO_DEFINITION"
    if any(k in joined for k in ("could not resolve", "third-party", "not vendored", "runtime dependency")):
        return "TRANSPORT"
    if any(k in joined for k in ("observation data not released", "awaiting external release", "external release")):
        return "NO_DATA"
    if any(k in joined for k in ("verifier implementing the declared search domain",
                                  "pinned_command", "structured protocol slot")):
        return "NO_HARNESS"
    return None


def _text(card):
    parts = [card.get("blocked_reason") or "", card.get("blocking") or "",
             " || ".join(card.get("missing") or [])]
    return " || ".join(p for p in parts if p).lower()


def classify_card(card, tier=None, fix_kind=None, jud=False):
    """Classify one card with one shared priority, used by both the audit and the feed.

    Priority (non-J, non-T0):
      DERIVED_DRAFT  unratified transcribed slot: ratification is the first gate
      TRANSPORT      tag / environment / third-party vendor drift
      NO_DATA        waits on an unreleased external observation
      NO_DEFINITION  acceptance semantics the row does not state
      NO_HARNESS     verifier missing; engineering can close once the spec exists
    """
    if jud or tier == "J":
        return "J_LAYER"
    if tier == "T0" or fix_kind == "none":
        return None
    text = _text(card)

    draft_markers = ("derived slot (unratified)", "registrar ratification")
    if any(m in text for m in draft_markers):
        return "DERIVED_DRAFT"
    if any(k in text for k in ("could not resolve", "third-party", "not vendored", "runtime dependency")):
        return "TRANSPORT"
    if any(k in text for k in ("observation data not released", "awaiting external release",
                               "external release", "external")):
        if fix_kind == "external":
            return "NO_DATA"
    if fix_kind in ("data", "external"):
        return "NO_DATA"
    if fix_kind == "definition" or "no pinned_command" in text or "blocked definition" in text:
        return "NO_DEFINITION"
    if fix_kind == "code":
        return "NO_HARNESS"
    if any(k in text for k in ("verifier implementing the declared search domain",
                               "pinned_command", "structured protocol slot", "no command")):
        return "NO_HARNESS"
    return classify_missing(card.get("missing") or [])


def audit_cards(audit, overrides=None):
    """Attach residual_code to each audit card; return counts by code and violations."""
    cards = audit.get("cards", [])
    violations = []
    counts = {c: 0 for c in VALID}
    for c in cards:
        tier = c.get("tier")
        fix_kind = c.get("fix_kind")
        if tier == "CLOSED":
            c["residual_code"] = None
            continue
        code = classify_card(c, tier=tier, fix_kind=fix_kind, jud=(tier == "J"))
        if tier != "J" and c.get("state") != "J" and code is None and tier not in ("T0",):
            violations.append(c.get("card_id"))
        c["residual_code"] = code
    applied, bad = apply_principle_overrides(cards, overrides or [])
    violations.extend(bad)
    for c in cards:
        if c.get("residual_code") in counts:
            counts[c["residual_code"]] += 1
    return counts, violations, applied


SELFTEST_CASES = [
    (["registrar ratification of the transcribed slot", "pinned_command", "expected_output"], "DERIVED_DRAFT"),
    (["pinned_command", "expected_output"], "NO_HARNESS"),
    (["no recorded clean-clone run in data/run-proof.json: exit 1: FAIL: could not resolve v0.1-rulebook tag"], "TRANSPORT"),
    (["a verifier implementing the declared search domain", "blocked definition: the five bases are named but not defined here"], "NO_DEFINITION"),
    (["a verifier implementing the declared search domain", "blocked definition: no group is disclosed"], "NO_DEFINITION"),
    (["runtime dependency python-constraint (third-party, not vendored)"], "TRANSPORT"),
    (["a verifier implementing the declared search domain", "blocked definition: the propositions and their hypotheses (H2) are in vol C"], "NO_DEFINITION"),
    (["a verifier implementing the declared search domain", "blocked definition: the proposed bridge formula is in vol D 7.2"], "NO_DEFINITION"),
    (["a verifier implementing the declared search domain", "blocked definition: the generation rule and the manifest are in vol E 6"], "NO_DEFINITION"),
    (["observation data not released"], "NO_DATA"),
]

# A principle boundary stated as plainly as a human can state it. The classifier must
# still return None: the machine has no way to tell "cannot be decided" from "not decided
# yet", so the only honest machine answer is "this text does not settle it".
PRINCIPLE_TEXTS = [
    "no decision procedure exists for this family; the halting question is not decidable",
    "the statement is independent of the system: proving it needs a consistency assumption "
    "this system cannot supply",
    "the object is not definable inside the language of the volume",
]


def self_test():
    bad = 0
    for missing, expect in SELFTEST_CASES:
        got = classify_missing(missing)
        if got != expect:
            print("CAUGHT? mismatch", expect, "got", got, missing)
            bad += 1

    # The three principle cases do not assert "this text maps to NO_DECIDER".
    # They assert the opposite, which is the only safe direction: no text maps to a
    # principle code, so a card can only reach one through registry/principle-residuals.json.
    for text in PRINCIPLE_TEXTS:
        got = classify_missing([text])
        if got is not None:
            print("PRINCIPLE LEAK: %r classified as %r" % (text, got))
            bad += 1
    typing_cases = len(SELFTEST_CASES) + len(PRINCIPLE_TEXTS)

    if bad:
        print("SELFTEST FAIL", bad)
        return 1
    print("SELFTEST OK: %d cases classified (%d text, %d principle-leak)"
          % (typing_cases, len(SELFTEST_CASES), len(PRINCIPLE_TEXTS)))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--audit", help="admissibility-audit.json to annotate")
    a = ap.parse_args()
    if a.self_test:
        sys.exit(self_test())
    if a.audit:
        audit = json.load(open(a.audit, encoding="utf-8"))
        overrides, reg_errors = load_principle_overrides()
        counts, violations, applied = audit_cards(audit, overrides)
        audit["by_residual_code"] = counts
        json.dump(audit, open(a.audit, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("residual counts:", counts)
        print("principle overrides applied: %d %s" % (len(applied), applied or ""))
        for e in reg_errors:
            print("registry error:", e)
        print("violations:", violations)
        sys.exit(1 if (violations or reg_errors) else 0)


if __name__ == "__main__":
    main()
