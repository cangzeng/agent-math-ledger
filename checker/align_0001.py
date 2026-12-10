#!/usr/bin/env python3
"""align_0001.py — Verify the English rendering of ROW-2026-0001 against its
verbatim anchor in ATT-01.md and exclude two most plausible mistranslations.

The anchor passage (ATT-01.md Chapter 5, lines 1103-1199) states:
  "the Riemann hypothesis was proposed by Riemann in 1859, asserting that
   the real part of every nontrivial zero of the ζ function is 1/2"

ROW-2026-0001 statement_en:
  "Riemann Hypothesis: every nontrivial zero of ζ lies on Re(s)=1/2."

Two most plausible mistranslations to exclude:
  M1: "lies on Re(s)=1/2" vs "real part is 1/2" — the anchor uses "real part",
      not "lies on". "Lies on" suggests the zero is a point on the line,
      which is geometrically correct but loses the analytical meaning of
      "real part equals 1/2". The anchor's phrasing is about the real part
      of the zero, not about the zero lying on a line.
  M2: "every nontrivial zero of ζ" vs "every nontrivial zero of the ζ function"
      — the anchor uses "the ζ function", not just "ζ". The definite article
      and the word "function" are part of the registered object; dropping
      them changes the reference from the function to the symbol.

Exit 0 if the check passes; exit 1 otherwise.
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
ROW_0001 = os.path.join(REPO_ROOT, "rows", "ROW-2026-0001.json")


def read_att01():
    with open(ATT01, "r", encoding="utf-8") as f:
        return f.read()


def read_row_0001():
    with open(ROW_0001, "r", encoding="utf-8") as f:
        return json.load(f)


def main():
    att01 = read_att01()
    row = read_row_0001()
    stmt = row["proposition_registration"]["statement_en"]

    errors = []

    # --- Check 1: statement_en must use "real part" not "lies on" ---
    # The anchor says "the real part of every nontrivial zero ... is 1/2"
    # A mistranslation would say "lies on Re(s)=1/2" which reifies the line
    # rather than stating the property of the real part.
    if "lies on" in stmt.lower() and "re(s)" in stmt.lower():
        errors.append(
            "M1 FAIL: statement_en uses 'lies on Re(s)=1/2' but the anchor "
            "uses 'the real part of every nontrivial zero ... is 1/2'. "
            "'Lies on' reifies the critical line as a geometric locus, "
            "whereas the anchor states a property of the real part."
        )
    elif "real part" in stmt.lower():
        print("M1 PASS: 'real part' correctly used (not 'lies on')")
    else:
        errors.append(
            "M1 FAIL: statement_en does not contain 'real part' — "
            "cannot verify the property attribution."
        )

    # --- Check 2: statement_en must refer to "the ζ function" not just "ζ" ---
    # The anchor says "every nontrivial zero of the ζ function"
    # Dropping "the" and "function" changes the reference from the function
    # to the bare symbol, which is a different registered object.
    if re.search(r"zero\s+of\s+ζ\b", stmt) and "function" not in stmt.lower():
        errors.append(
            "M2 FAIL: statement_en says 'zero of ζ' without 'the ... function'. "
            "The anchor uses 'the ζ function'; dropping the article and noun "
            "changes the reference from the function to the bare symbol."
        )
    elif "ζ function" in stmt or "zeta function" in stmt.lower():
        print("M2 PASS: 'ζ function' / 'zeta function' correctly used")
    else:
        errors.append(
            "M2 FAIL: statement_en does not contain 'ζ function' or "
            "'zeta function' — cannot verify the object reference."
        )

    # --- Check 3: anchor consistency ---
    anchor_zh = row["proposition_registration"].get("source_anchor_zh", "")
    if "黎曼猜想" in anchor_zh or "Riemann" in anchor_zh:
        print("ANCHOR PASS: source_anchor_zh references the Riemann hypothesis")
    else:
        errors.append(
            "ANCHOR FAIL: source_anchor_zh does not reference the Riemann hypothesis."
        )

    # --- Check 4: verify the anchor text actually exists in ATT-01 ---
    # The anchor may span multiple lines; check for the key phrase.
    if "real part of every nontrivial zero" in att01 and "1/2" in att01:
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
          "M1 (lies on vs real part) and M2 (ζ vs the ζ function) correctly excluded.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
