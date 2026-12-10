#!/usr/bin/env python3
"""align_0005.py — Verify the English rendering of ROW-2026-0005 against its
verbatim anchor in ATT-01.md and exclude two most plausible mistranslations.

The anchor passage (ATT-01.md lines 26-28, 201-246) states:
  "the separation of truncated verification from global decidability:
   a truncated proposition defined by a Kleene normal-form predicate can be
   verified point by point, while its universal closure is undecidable"

ROW-2026-0005 statement_en:
  "Separation of truncated verification from total decidability; formal objects
   T(e,x,y), S(e,m), Tot(e), TOT."

Two most plausible mistranslations to exclude:
  M1: "total decidability" vs "global decidability" — the anchor uses "global",
      not "total". "Total" would conflate with Tot(e) (totality of a machine),
      which is a different concept from global decidability of the TOT set.
  M2: "formal objects T(e,x,y), S(e,m), Tot(e), TOT" — the anchor does not
      introduce these as "formal objects" in the separation statement; they are
      defined in the theorem statement. The separation is about the *relation*
      between truncated verification and global decidability, not about the
      objects themselves.

Exit 0 if the check passes (statement_en is consistent with anchor, and the
two mistranslations are correctly excluded); exit 1 otherwise.
"""
import json
import os
import re
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
def _resolve_corpus():
    """corpus/ if fetched, else $SGC_CORPUS_DIR, else the historical sibling checkout."""
    env = os.environ.get("SGC_CORPUS_DIR")
    if env and os.path.isdir(env):
        return env
    local = os.path.join(REPO_ROOT, "corpus")
    if os.path.isdir(os.path.join(local, "attachments", "text")):
        return local
    return os.path.join(REPO_ROOT, "..", "sgc_extracted",
                        "cangzeng-semantic-grounding-corpus-ba7b403")

CORPUS_DIR = _resolve_corpus()
ATT01 = os.path.join(CORPUS_DIR, "attachments", "text", "ATT-01.md")
ROW_0005 = os.path.join(REPO_ROOT, "rows", "ROW-2026-0005.json")


def read_att01():
    with open(ATT01, "r", encoding="utf-8") as f:
        return f.read()


def read_row_0005():
    with open(ROW_0005, "r", encoding="utf-8") as f:
        return json.load(f)


def main():
    att01 = read_att01()
    row = read_row_0005()
    stmt = row["object_registration"]["statement_en"]

    errors = []

    # --- Check 1: statement_en must contain the core separation claim ---
    # The anchor says "separation of truncated verification from global decidability"
    # The row says "Separation of truncated verification from total decidability"
    # We check that the row's rendering is a faithful translation of the Chinese
    # anchor "截断核验与整体可判定性的分离" — "整体可判定性" = "global decidability",
    # NOT "total decidability".
    if "total decidability" in stmt.lower():
        errors.append(
            "M1 FAIL: statement_en uses 'total decidability' but the anchor "
            "uses 'global decidability'. 'Total' conflates with Tot(e) "
            "(machine totality), which is a different concept."
        )
    elif "global decidability" in stmt.lower():
        print("M1 PASS: 'global decidability' correctly used (not 'total decidability')")
    else:
        errors.append(
            "M1 FAIL: statement_en does not contain 'global decidability' or "
            "'total decidability' — cannot verify the separation claim."
        )

    # --- Check 2: the anchor's separation is about the *relation*, not the objects ---
    # The anchor says the separation is between truncated verification and global
    # decidability. A mistranslation would phrase it as if the separation is
    # *between* the formal objects (e.g., "separation of T(e,x,y) from TOT").
    # We check that the separation claim does not attribute the separation to
    # the objects themselves.
    # Good: "Separation of truncated verification from global decidability. Formal objects: ..."
    # Bad:  "Separation of T(e,x,y) from TOT" or "separation of formal objects"
    if re.search(r"separation\s+of\s+(?:the\s+)?formal\s+objects", stmt, re.I):
        errors.append(
            "M2 FAIL: statement_en says 'separation of formal objects' — "
            "the anchor states the separation is between truncated verification "
            "and global decidability, not between the objects themselves."
        )
    elif re.search(r"separation\s+of\s+T\(e", stmt, re.I):
        errors.append(
            "M2 FAIL: statement_en attributes separation to T(e,x,y) — "
            "the anchor states the separation is between truncated verification "
            "and global decidability."
        )
    else:
        print("M2 PASS: separation correctly attributed to verification vs decidability, not to formal objects")

    # --- Check 3: anchor consistency — the row must reference the correct anchor ---
    anchor_zh = row["object_registration"].get("source_anchor_zh", "")
    if "截断核验与整体可判定性分离" in anchor_zh or "truncated verification" in anchor_zh:
        print("ANCHOR PASS: source_anchor_zh references the correct passage")
    else:
        errors.append(
            "ANCHOR FAIL: source_anchor_zh does not reference the expected "
            "truncated-verification passage."
        )

    # --- Check 4: verify the anchor text actually exists in ATT-01 ---
    if "separation of truncated verification from global decidability" in att01:
        print("ATT01 PASS: anchor text found in ATT-01.md")
    else:
        errors.append(
            "ATT01 FAIL: expected anchor text not found in ATT-01.md — "
            "corpus may be corrupted or wrong version."
        )

    if errors:
        print("\n".join(errors))
        print("RESULT: FAIL")
        return 1

    print("RESULT: ALL CHECKS PASS — statement_en is consistent with anchor; "
          "M1 (total vs global) and M2 (object conflation) correctly excluded.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
