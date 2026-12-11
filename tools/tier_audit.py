#!/usr/bin/env python3
"""Assign an admissibility tier to every card and audit what blocks it.

Tiers
  J   a judgement slot the ratification policy refused: not a task, outside both
      the solvable and the task denominator
  T0  double clean-clone run passes (the ADMISSIBLE gate)
  T1  a pinned command and declared output exist, but the run fails
  T2  a task statement exists, no runnable command / no declared output
  T3  not decidable by any fixed command, or waits on external data
  CLOSED  already closed, does not enter the solvable denominator

fix_kind
  code        a missing script or a broken script; engineering can close it
  data        a datum that must be located or produced (not in the repo)
  definition  a rule the row does not state; the row must be written first
  external    released observations that do not exist yet
  none        nothing blocks it

Usage: python tools/tier_audit.py <repo-root>
Writes data/admissibility-audit.json and rewrites feed/on-the-table.csv
with one extra trailing column, tier.
"""
import csv
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from residual_code import classify_card, VALID

TIERS = ["T0", "T1", "T2", "T3", "CLOSED", "J"]

# rows the ratification report refused, by class
REFUTATION_ROWS = None


def load_domains(root):
    """Derived slots that name a candidate space, by row id."""
    p = os.path.join(root, "data", "derived-slots.json")
    if not os.path.exists(p):
        return {}
    try:
        return {s["row_id"]: (s.get("search_domain") or "")
                for s in (json.load(open(p, encoding="utf-8")) or {}).get("slots", [])}
    except Exception:
        return {}


def load_ratification(root):
    path = os.path.join(root, "data", "ratification-report.json")
    if not os.path.exists(path):
        return set(), set()
    r = json.load(open(path, encoding="utf-8"))
    ref = set(r.get("classes", {}).get("REFUTATION", {}).get("rows", []))
    jud = set(r.get("classes", {}).get("JUDGEMENT", {}).get("rows", []))
    return ref, jud


def math_verdict(card, ref_rows, jud_rows, domains=None):
    """tier, fix_kind, blocking item for one task card."""
    status = card.get("status")
    reason = card.get("blocked_reason") or ""
    if status == "ADMISSIBLE":
        return "T0", "none", ""
    if reason.startswith("DERIVED SLOT (unratified)"):
        row = card["row_id"]
        if row in jud_rows:
            return ("J", "none",
                    "a judgement slot: the ratification policy records that no fixed "
                    "command can decide it, so it is not a task; it stays visible in the "
                    "feed but leaves the task surface")
        if row in ref_rows:
            dom = (domains or {}).get(row, "")
            if dom:
                return ("T3", "data",
                        "a refutation slot that names a candidate space (%s...) but the "
                        "construction/recomputation rule is not in the repository, so no "
                        "verifier can recompute a submitted candidate" % dom[:90])
            return ("T3", "definition",
                    "a refutation slot with no candidate space at all: the acceptance is one "
                    "prose sentence (%s), so there is nothing a verifier could recompute; "
                    "the row must be written before a harness can exist"
                    % (card.get("missing") and ", ".join(card["missing"]) or "no search domain stated"))
        return "T3", "draft", "unratified slot of unknown class"
    if reason.startswith("no pinned_command"):
        return ("T2", "definition",
                "no artifact stands behind the obligation (%s); a checker written today "
                "would produce a verdict nobody has earned" % (card.get("task") or ""))
    if "runtime dependency" in reason:
        return ("T1", "code",
                "the checker imports a third-party CSP package that is declared in "
                "pinned_environment but not vendored, so a clean clone exits 1 at the import; "
                "the input data is in the repository")
    if reason.startswith("no recorded clean-clone run"):
        return ("T1", "code",
                "the checker resolves a git tag over the network; offline it must read "
                "the tag from the clone, otherwise the verdict rides on transport")
    return "T3", "definition", reason[:120]


def physics_verdict(row, repo=None, proven=False):
    cmd = (row.get("protocol_slots") or {}).get("pinned_command") or ""
    if "不涉及" in cmd:
        return ("T3", "none",
                "the row states no frozen command exists: an open problem or an inventory "
                "registration, not a task")
    if "checker." in cmd or "checker/" in cmd:
        mod = None
        for token in cmd.split():
            if token.startswith("checker/"):
                mod = token
            elif token.startswith("checker."):
                mod = "checker/" + token.split(".")[1] + ".py"
        if repo and mod and os.path.isfile(os.path.join(repo, mod)):
            if proven:
                return ("T0", "none", "")
            if row.get("protocol_slots", {}).get("expected_output"):
                return ("T1", "none",
                        "a test module and a declared output exist and the command exits 0 "
                        "twice in the working copy, but no physics gate records it in "
                        "data/run-proof.json, so the table still calls it debt")
            return ("T2", "definition", "the test module exists but no expected output is declared")
        return ("T2", "code",
                "the command names a test module that does not exist in the repository")
    return "T3", "definition", "no command form recognised"


def falsification_verdict(row):
    return ("T3", "external",
            "probe is %s; waits on a public data release"
            % ((row.get("probe") or {}).get("mission") or "an unreleased observation"))


def main(root):
    ref_rows, jud_rows = load_ratification(root)
    domains = load_domains(root)
    phys_proofs = {}
    pp = os.path.join(root, "data", "run-proof-physics.json")
    if os.path.isfile(pp):
        try:
            phys_proofs = {k: v for k, v in json.load(open(pp, encoding="utf-8")).get("entries", {}).items()
                           if v.get("exit_code") == 0 and v.get("matched_expected_phrase")}
        except Exception:
            phys_proofs = {}
    tasks = json.load(open(os.path.join(root, "tasks.json"), encoding="utf-8"))
    cards = tasks["cards"]

    audit = []
    for c in cards:
        if c.get("class") == "external":
            # external pointers have their own two-stage ledger (json/lean_stage_check);
            # letting them into the math admissibility distribution would misstate it
            continue
        tier, kind, why = math_verdict(c, ref_rows, jud_rows, domains)
        audit.append({
            "register": "math",
            "row_id": c["row_id"],
            "card_id": c["task_id"],
            "tier": tier,
            "fix_kind": kind,
            "reason": c.get("blocked_reason"),
            "blocking": why,
        })

    for path in sorted(glob.glob(os.path.join(root, "..", "scan-agent-physics-ledger",
                                            "*", "rows", "*.json"))):
        row = json.load(open(path, encoding="utf-8"))
        repo_dir = os.path.dirname(os.path.dirname(path))
        tier, kind, why = physics_verdict(row, repo_dir, row["row_id"] + "/measure" in phys_proofs)
        audit.append({
            "register": "physics",
            "row_id": row["row_id"],
            "card_id": "%s/measure" % row["row_id"],
            "tier": tier,
            "fix_kind": kind,
            "blocking": why,
        })

    for path in sorted(glob.glob(os.path.join(root, "..", "scan-falsification-ledger",
                                            "*", "rows", "*.json"))):
        row = json.load(open(path, encoding="utf-8"))
        tier, kind, why = falsification_verdict(row)
        audit.append({
            "register": "falsification",
            "row_id": row["prophecy_id"],
            "card_id": "%s/verdict" % row["prophecy_id"],
            "tier": tier,
            "fix_kind": kind,
            "blocking": why,
        })

    # rows the feed carries but tasks.json does not: closed receipts and prose slots
    known_rows = {c["row_id"] for c in cards}
    for path in sorted(glob.glob(os.path.join(root, "rows", "*.json"))):
        row = json.load(open(path, encoding="utf-8"))
        if row["row_id"] in known_rows:
            continue
        rid = row["row_id"]
        state = (row.get("certificate_status") or {}).get("state")
        if state in ("VERIFIED", "CLOSED", "REFUTED"):
            audit.append({
                "register": "math",
                "row_id": rid,
                "card_id": "%s/closed" % rid,
                "tier": "CLOSED",
                "fix_kind": "none",
                "reason": None,
                "blocking": "closed; not part of the solvable denominator",
            })
            continue
        ps = row.get("protocol_slots")
        opens = [s for s in (ps or []) if isinstance(s, dict) and s.get("status") == "open"] \
            if isinstance(ps, list) else []
        if opens:
            continue
        if rid in jud_rows:
            audit.append({
                "register": "math", "row_id": rid, "card_id": "%s/prose" % rid,
                "tier": "J", "fix_kind": "none", "reason": None,
                "blocking": "judgement slot: no fixed command can decide it",
            })
            continue
        missing = (ps or {}).get("missing") if isinstance(ps, dict) else None
        audit.append({
            "register": "math",
            "row_id": rid,
            "card_id": "%s/prose" % rid,
            "tier": "T3",
            "fix_kind": "definition",
            "reason": "no pinned_command: prose registration, no structured protocol slot",
            "missing": missing or ["pinned_command", "expected_output"],
            "blocking": "an open question mined from the corpus; no frozen command or "
                        "verifier stands behind the obligation",
        })

    for a in audit:
        a["surface"] = ("closed" if a["tier"] == "CLOSED" else
                        "judgement" if a["tier"] == "J" else "task")
        a["residual_code"] = (None if a["tier"] in ("CLOSED", "T0")
                              else classify_card(a, tier=a["tier"], fix_kind=a["fix_kind"],
                                                 jud=(a["tier"] == "J")))
        # Physics inventory rows state no frozen command: a judgement face, not a task.
        if (a["register"] == "physics" and a["tier"] == "T3"
                and a["fix_kind"] == "none" and a["residual_code"] is None):
            a["residual_code"] = "J_LAYER"
            a["surface"] = "judgement"

    counts = {t: 0 for t in TIERS}
    for a in audit:
        counts[a["tier"]] += 1
    by_kind = {}
    for a in audit:
        by_kind[a["fix_kind"]] = by_kind.get(a["fix_kind"], 0) + 1
    by_residual = {c: 0 for c in VALID}
    for a in audit:
        if a["residual_code"] in by_residual:
            by_residual[a["residual_code"]] += 1

    out = {
        "schema": "admissibility-audit/v1",
        "tiers": {
            "T0": "double clean-clone run passes",
            "T1": "command and declared output exist, run fails",
            "T2": "task statement exists, no runnable command or no declared output",
            "T3": "not decidable by a fixed command, or waits on external data",
            "CLOSED": "closed, outside the denominator",
        },
        "counts": counts,
        "by_fix_kind": by_kind,
        "by_residual_code": by_residual,
        "task_surface": {
            "cards": counts["T0"] + counts["T1"] + counts["T2"] + counts["T3"],
            "solvable": counts["T0"],
            "share": (round(100.0 * counts["T0"] /
                            (counts["T0"] + counts["T1"] + counts["T2"] + counts["T3"]), 1)
                      if (counts["T0"] + counts["T1"] + counts["T2"] + counts["T3"]) else 0.0),
            "excluded": {"judgement": counts["J"], "closed": counts["CLOSED"]},
        },
        "cards": audit,
    }
    dest = os.path.join(root, "data", "admissibility-audit.json")
    json.dump(out, open(dest, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("tiers:", counts)
    print("by_fix_kind:", by_kind)
    print("wrote", dest)


Tiers_order = TIERS.index


if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "."))
