#!/usr/bin/env python3
"""Independent re-computation of an AER-1 set digest from an export file.

Deliberately does NOT import tools/aer1_export.py: this is the "someone who does not
run your code" check, kept short enough to read in one screen.

  python3 tools/aer1_verify_min.py <export.json> <repo-root>
"""
import hashlib
import json
import os
import sys

export, root = sys.argv[1], sys.argv[2]
doc = json.load(open(export, encoding="utf-8"))

rows = []
for item in doc["files"]:
    with open(os.path.join(root, item["path"]), "rb") as fh:
        h = hashlib.sha256(fh.read()).hexdigest()
    if h != item["sha256"]:
        print("BAD FILE %s\n  got  %s\n  said %s" % (item["path"], h, item["sha256"]))
        sys.exit(1)
    rows.append((item["path"], h))

rows.sort()
blob = "".join(p + "\x00" + h + "\n" for p, h in rows).encode("utf-8")
got = "sha256:" + hashlib.sha256(blob).hexdigest()

print("files checked : %d" % len(rows))
print("recomputed    : %s" % got)
print("export claims : %s" % doc["evaluated_set_digest"])
print("RESULT: %s" % ("MATCH" if got == doc["evaluated_set_digest"] else "MISMATCH"))
sys.exit(0 if got == doc["evaluated_set_digest"] else 1)
