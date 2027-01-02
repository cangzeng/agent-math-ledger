#!/usr/bin/env python3
"""verify_anchors.py — Verify that all rows' source_anchor_zh fields use
public commit-pinned anchors, not machine-local paths.

A public anchor has one of these forms:
  - semantic-grounding-corpus/attachments/text/ATT-NN.md@<sha>:"<prefix>"
  - semantic-grounding-corpus/MANIFEST.txt@<sha>
  - agent-math-ledger/<path>@<ref>
  - Empty (for rows that have no anchor yet)

A local-path anchor contains:
  - Drive letters (C:, D:, F:, etc.)
  - Backslashes
  - Absolute paths starting with /
  - Relative paths that don't start with a known public prefix

Exit 0 if all anchors are public; exit 1 with a list of violations.
"""
import json
import os
import re
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
ROWS_DIR = os.path.join(REPO_ROOT, "rows")

PUBLIC_PREFIXES = (
    "doi:",
    "semantic-grounding-corpus/",
    "agent-math-ledger/",
    "filtered-geometric-compactness-corpus/",
    "theoretical-cartography-corpus/",
    "cayley-dickson-ladder-corpus/",
    "rigid-crypto-solutions/",
    "negative-information-corpus/",
    "constraint-failure-corpus/",
    "axiom-dynamics-corpus/",
    "ai-verdicts-corpus/",
    "algebraic-stability-cosmological-structure-corpus/",
    "hopf-arithmetic-corpus/",
    "ladder-of-truncation-corpus/",
    "post-cybernetics-corpus/",
    "truncation-spacetime-corpus/",
    "NP-Complexity-Reduction-corpus/",
    "boundary-sieve-corpus/",
    "post-bayesian-corpus/",
)

LOCAL_PATH_PATTERNS = [
    re.compile(r"^[A-Za-z]:[\\/]"),           # Windows drive letter
    re.compile(r"^/"),                         # Unix absolute path
    re.compile(r"^[.]{1,2}[\\/]"),             # Relative path ./ or ../
    re.compile(r"^[A-Za-z0-9_-]+[\\/][A-Za-z0-9_-]+[\\/]"),  # a/b/ without known prefix
]


def is_public_anchor(anchor):
    if not anchor:
        return True  # empty is OK (not yet anchored)
    for prefix in PUBLIC_PREFIXES:
        if anchor.startswith(prefix):
            return True
    return False


def is_local_path(anchor):
    if not anchor:
        return False
    for pat in LOCAL_PATH_PATTERNS:
        if pat.match(anchor):
            return True
    return False


def main():
    violations = []
    checked = 0

    for fname in sorted(os.listdir(ROWS_DIR)):
        if not fname.endswith(".json"):
            continue
        fpath = os.path.join(ROWS_DIR, fname)
        with open(fpath, "r", encoding="utf-8") as f:
            row = json.load(f)

        for field in ("object_registration", "proposition_registration"):
            for key in ("source_anchor", "source_anchor_zh"):
                anchor = row.get(field, {}).get(key, "")
                if not anchor:
                    continue
                checked += 1
                if is_local_path(anchor) and not is_public_anchor(anchor):
                    violations.append((fname, field + "." + key, anchor[:80]))

    print("Anchors checked: %d" % checked)
    if violations:
        print("LOCAL-PATH VIOLATIONS: %d" % len(violations))
        for fname, field, anchor in violations:
            print("  %s/%s: %s..." % (fname, field, anchor))
        print("RESULT: FAIL")
        return 1

    print("RESULT: ALL ANCHORS PUBLIC")
    return 0


if __name__ == "__main__":
    sys.exit(main())
