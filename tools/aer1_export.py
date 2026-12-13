#!/usr/bin/env python3
"""Export one closed row's receipt into an AER-1-shaped record.

Why this file exists
--------------------
AER-1 (https://zambo.dev/aer1) is a *corpus* format: a directory of vector files,
each carrying a sha256, plus one evaluated_set_digest over the set. This ledger's
unit is different: a row pins a command and the exact stdout that command produced.

So the export adopts AER-1's digest machinery verbatim (it is the only part that is
transport-independent), and states plainly in `aer1_bridge` what it does NOT claim.
An AER-1 implementation can recompute `evaluated_set_digest` from the `files` block
without running any code here and without trusting this repository.

Digest rule (copied from AER-1 corpus.json, not paraphrased):
  SHA-256 of UTF-8 concatenation of path + NUL + lowercase SHA-256 of exact file
  bytes + LF, for evaluated vector files sorted by ASCII relative path.

Usage
-----
  python3 tools/aer1_export.py --row ROW-2026-0018 [--card T2-manifest]
  python3 tools/aer1_export.py --row ROW-2026-0018 --out build/aer1-0018.json
  python3 tools/aer1_export.py --check build/aer1-0018.json

Exit codes: 0 ok, 1 mismatch (--check), 2 refuse / bad input.
"""

import argparse
import hashlib
import json
import os
import re
import sys

DIGEST_ALGORITHM = (
    "SHA-256 of UTF-8 concatenation of path + NUL + lowercase SHA-256 of exact file "
    "bytes + LF, for evaluated vector files sorted by ASCII relative path. "
    "Excludes index, runners and license."
)

ROLES = (
    ("rows/", "row-record"),
    ("submissions/", "receipt-record"),
    ("checker/", "pinned-checker"),
    ("tools/", "pinned-tool"),
    ("external/", "anchor"),
)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 16), b""):
            h.update(block)
    return h.hexdigest()


def set_digest(entries):
    """entries: [(path, sha256hex)] -> digest of the AER-1 concatenation."""
    payload = "".join("%s\x00%s\n" % (p, s) for p, s in sorted(entries, key=lambda e: e[0]))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def role_of(path):
    for prefix, role in ROLES:
        if path.startswith(prefix):
            return role
    return "other"


def repo_root(start):
    here = os.path.abspath(start)
    while True:
        if os.path.isdir(os.path.join(here, "rows")):
            return here
        parent = os.path.dirname(here)
        if parent == here:
            raise SystemExit("REFUSE: no rows/ directory above %s" % start)
        here = parent


def find_card(sub_root):
    hits = []
    for name in sorted(os.listdir(sub_root)):
        d = os.path.join(sub_root, name)
        if os.path.isdir(d) and os.path.isfile(os.path.join(d, "receipt.json")):
            hits.append((name, d))
    return hits


def claimed_from_prose(row):
    prop = row.get("proposition_registration") or {}
    for key in ("statement", "claim", "prose", "text"):
        if isinstance(prop.get(key), str):
            return prop[key]
    return None


def build(root, row_id, card=None):
    row_path = os.path.join(root, "rows", "%s.json" % row_id)
    if not os.path.isfile(row_path):
        raise SystemExit("REFUSE: no row file %s" % row_path)
    with open(row_path, encoding="utf-8") as f:
        row = json.load(f)

    sub_root = os.path.join(root, "submissions", row_id)
    if not os.path.isdir(sub_root):
        raise SystemExit("REFUSE: no submissions/%s" % row_id)
    cards = find_card(sub_root)
    if not cards:
        raise SystemExit("REFUSE: no card with receipt.json under submissions/%s" % row_id)
    if card is None:
        if len(cards) > 1:
            raise SystemExit("REFUSE: %d cards, pass --card: %s"
                             % (len(cards), [c[0] for c in cards]))
        card, card_dir = cards[0]
    else:
        match = [c for c in cards if c[0] == card]
        if not match:
            raise SystemExit("REFUSE: no card %r (have %s)" % (card, [c[0] for c in cards]))
        card, card_dir = match[0]

    with open(os.path.join(card_dir, "receipt.json"), encoding="utf-8") as f:
        receipt = json.load(f)
    with open(os.path.join(card_dir, "origin.json"), encoding="utf-8") as f:
        origin = json.load(f)

    # File set: the three record files, plus every repo path that the pinned
    # command names. Nothing is inferred, nothing outside the tree is included.
    rel = ["rows/%s.json" % row_id,
           "submissions/%s/%s/origin.json" % (row_id, card),
           "submissions/%s/%s/receipt.json" % (row_id, card)]
    command = receipt.get("pinned_command", "")
    for token in re.split(r"[\s&|;]+", command):
        token = token.strip("'\"")
        if "/" in token and not token.startswith("-") and os.path.isfile(os.path.join(root, token)):
            if token not in rel:
                rel.append(token)

    files = []
    for p in sorted(set(rel)):
        full = os.path.join(root, p)
        files.append({
            "path": p,
            "sha256": sha256_file(full),
            "bytes": os.path.getsize(full),
            "role": role_of(p),
        })

    digest = set_digest([(f["path"], f["sha256"]) for f in files])
    stdout = receipt.get("stdout", "")
    stdout_sha256 = hashlib.sha256(stdout.encode("utf-8")).hexdigest()

    # The registered claim counts one thing; the receipt counts another. Compare the
    # numbers only after comparing their units, or the export invents a contradiction.
    claim_text = claimed_from_prose(row) or ""
    verified = receipt.get("verification") or {}
    entries = verified.get("manifest_entries")
    matched = verified.get("digests_matched")
    cm = re.search(r"\b(\d+)\b", claim_text)
    claim_val = int(cm.group(1)) if cm else None
    claim_unit = " ".join(claim_text[cm.end():].strip().split()[:2]).strip(" .,:") if cm else None
    note = " ".join(str(s.get("design_note") or "")
                    for s in (row.get("protocol_slots") or [])).strip()
    ratio = None
    if claim_val and entries and claim_val != entries and entries % claim_val == 0:
        ratio = entries // claim_val
    if claim_val is None or entries is None:
        status = "undetermined"
    elif claim_val == entries:
        status = "same unit, values agree"
    elif ratio and ratio > 1:
        status = "different units, reconciled by a whole-number ratio"
    else:
        status = "values disagree and no whole-number ratio explains them"
    consistency = {
        "claim": {"value": claim_val, "unit": claim_unit, "text": claim_text},
        "receipt": {"value": entries, "unit": "manifest entries checked",
                    "digests_matched": matched},
        "relation": (None if not ratio else
                     "%d %s -> %d manifest entries (%d per attachment)"
                     % (claim_val, claim_unit or "units", entries, ratio)),
        "basis": note or None,
        "status": status,
    }

    doc = {
        "format": "ledger-receipt-export/1",
        "about": (
            "One closed ledger row, exported so that a machine that knows only the "
            "AER-1 digest rule can recompute the set digest without running our code."
        ),
        "source": {
            "repository": "https://github.com/cangzeng/agent-math-ledger",
            "row": row_id,
            "card": card,
            "card_commit": origin.get("commit") or origin.get("corpus_anchor"),
            "closed": True,
        },
        "claim": claim_text or None,
        "consistency": consistency,
        "vector": {
            "id": "%s/%s" % (row_id, card),
            "command": command,
            "environment": receipt.get("pinned_environment"),
            "observed": {
                "exit_code": receipt.get("exit_code"),
                "stdout": stdout,
                "stdout_sha256": stdout_sha256,
                "stderr": receipt.get("stderr", ""),
            },
            "expected_anchors": {
                "manifest_sha256": (receipt.get("verification") or {}).get("manifest_sha256"),
                "manifest_entries": (receipt.get("verification") or {}).get("manifest_entries"),
                "corpus_anchor": (receipt.get("provisioning") or {}).get("corpus_anchor"),
            },
            "digests": {
                "native": {
                    "rule": "SHA-256 over the receipt's exact stdout bytes (UTF-8)",
                    "value": stdout_sha256,
                    "scope": "one receipt",
                },
                "aer1_set": {
                    "rule": DIGEST_ALGORITHM,
                    "value": "sha256:" + digest,
                    "scope": "the %d files below" % len(files),
                },
            },
        },
        "files": files,
        "evaluated_set_digest": "sha256:" + digest,
        "digest_algorithm": DIGEST_ALGORITHM,
        "aer1_bridge": {
            "target_format": "aer1-evaluated-corpus/1",
            "status": "partial",
            "adopted": [
                "digest_algorithm (verbatim)",
                "per-file sha256 over exact bytes",
                "one set digest over files sorted by ASCII relative path",
            ],
            "not_claimed": [
                {
                    "field": "vector_count",
                    "why": "AER-1 vectors are input/expected pairs evaluated by a runner; "
                           "this export carries one receipt, so no vector count is asserted.",
                },
                {
                    "field": "check_count",
                    "why": "checks are asserted by the AER-1 runner; the equivalent here is "
                           "the receipt's exit code plus the digest comparison, which is a "
                           "different unit and is not re-labelled as a check.",
                },
            ],
            "what_a_third_party_can_do": (
                "Take the `files` block, fetch those paths at source.card_commit, hash the "
                "bytes, sort by ASCII path, and apply the digest rule above. The result must "
                "equal evaluated_set_digest. No code from this repository is needed."
            ),
        },
        "reproduce": {
            "check": "python3 tools/aer1_export.py --check <this file>",
            "independent": "tools/aer1_verify_min.py <this file> <repo root>",
        },
    }
    return doc


def do_check(path, root):
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    entries = []
    bad = []
    for f_ in doc.get("files", []):
        full = os.path.join(root, f_["path"])
        if not os.path.isfile(full):
            bad.append((f_["path"], "missing"))
            continue
        got = sha256_file(full)
        entries.append((f_["path"], got))
        if got != f_["sha256"]:
            bad.append((f_["path"], "%s != %s" % (got[:12], f_["sha256"][:12])))
    got_digest = "sha256:" + set_digest(entries)
    want = doc.get("evaluated_set_digest")
    print("files: %d | digest: %s" % (len(entries), got_digest))
    print("export says: %s" % want)
    if bad:
        print("PER-FILE MISMATCH:")
        for p, why in bad:
            print("  %-52s %s" % (p, why))
    if bad or got_digest != want:
        print("RESULT: MISMATCH")
        return 1
    print("RESULT: DIGEST MATCHES")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Export a closed row as an AER-1-shaped record.")
    ap.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument("--row")
    ap.add_argument("--card")
    ap.add_argument("--out")
    ap.add_argument("--check")
    args = ap.parse_args(argv)

    root = repo_root(args.root)

    if args.check:
        return do_check(args.check, root)
    if not args.row:
        ap.error("--row is required unless --check is used")

    doc = build(root, args.row, args.card)
    text = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        print("wrote %s (%d bytes)" % (args.out, len(text.encode("utf-8"))))
    else:
        sys.stdout.write(text)
    print("files=%d  aer1_set=%s  native=%s"
          % (len(doc["files"]), doc["evaluated_set_digest"],
             doc["vector"]["digests"]["native"]["value"][:16] + "..."),
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
