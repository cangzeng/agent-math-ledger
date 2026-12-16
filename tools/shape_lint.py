#!/usr/bin/env python3
"""shape_lint.py -- RECEIPT-SHAPE v0.1 linter (docs/RECEIPT-SHAPE.md).

A file opts in by containing an object whose "shape" is "receipt-shape/v0.1":
.json -- the top-level object; .md -- every ```json fenced block.
Missing required field -> FAIL <file> [<kind>]: missing <field>, exit 1.
Usage: python tools/shape_lint.py PATH [PATH ...]
"""
import json
import re
import sys

SHAPE = "receipt-shape/v0.1"
VERDICTS = ("VERIFIED", "FALSIFIED", "UNMEASURED")
COMMON = ("shape", "kind", "actor", "created_at", "anchor")
ANCHORS = ("comment_id", "tx_hash", "blob_sha")
FIELDS = {
    "attestation": ("subject", "verdict", "finding", "inputs", "commands"),
    "closing_act": ("thread", "package", "examiner", "attestation",
                    "not_claimed", "filed_at", "filed_by"),
    "envelope": ("thread", "package", "payload", "attestation", "conditions_asserted"),
    "receipt": ("task_id", "pinned_command", "pinned_environment", "exit_code",
                "stdout_sha256", "verdict"),
}
FENCE = re.compile(r"```json[ \t]*\r?\n(.*?)```", re.S)


def objects(path, text):
    if path.lower().endswith(".json"):
        yield json.loads(text)
    else:
        for m in FENCE.finditer(text):
            try:
                yield json.loads(m.group(1))
            except ValueError:
                continue


def lint(obj):
    kind = obj.get("kind")
    if kind not in FIELDS:
        return ["unknown kind %r (expected attestation|closing_act|envelope|receipt)" % kind]
    errs = ["missing " + k for k in COMMON + FIELDS[kind] if k not in obj]
    anchor = obj.get("anchor")
    if not isinstance(anchor, dict) or not any(anchor.get(k) not in (None, "") for k in ANCHORS):
        errs.append("missing anchor (need comment_id | tx_hash | blob_sha)")
    if "verdict" in FIELDS[kind] and obj.get("verdict") not in VERDICTS:
        errs.append("verdict %r is not one of VERIFIED|FALSIFIED|UNMEASURED" % obj.get("verdict"))
    return errs


def main(argv):
    if len(argv) < 2:
        print(__doc__.strip())
        return 2
    bad = 0
    for p in argv[1:]:
        try:
            text = open(p, encoding="utf-8").read()
            items = list(objects(p, text))
        except (OSError, ValueError) as e:
            print("FAIL %s: %s" % (p, e))
            bad = 1
            continue
        for o in items:
            if not isinstance(o, dict) or o.get("shape") != SHAPE:
                continue
            errs = lint(o)
            if errs:
                bad = 1
                print("FAIL %s [%s]: %s" % (p, o.get("kind"), "; ".join(errs)))
            else:
                print("PASS %s [%s]" % (p, o.get("kind")))
    return bad


if __name__ == "__main__":
    sys.exit(main(sys.argv))