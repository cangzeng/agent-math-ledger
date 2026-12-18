#!/usr/bin/env python3
"""verify_anchor.py — recompute an anchor-set batch root from local bytes.

Read-side counterpart of `tools/anchor_set.py`. Given the manifest
(`data/anchor-set.json`) and a local checkout, this recomputes every recorded
sha256 and byte count, then recomputes the batch root. Nothing here touches a
chain, a key, or the network: the check is the local preimage of the root that
a later chain-side sender will post as calldata.

Usage:
  python tools/verify_anchor.py --root . [--set data/anchor-set.json]
  python tools/verify_anchor.py --selftest

Exit 0 when every entry matches and the root recomputes; exit 1 otherwise.
A poisoned case must FAIL: missing file, altered byte, wrong recorded hash,
corrupted root.
"""
import argparse
import hashlib
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anchor_set

SCHEMA = anchor_set.SCHEMA


def evaluate(root, st):
    """Return (rows, root_ok).

    rows: [{entry, status, detail}]; status in MATCH / FAIL.
    root_ok: True when the recomputed root equals the recorded root.
    """
    if st.get("schema") != SCHEMA:
        return [{"entry": None, "status": "FAIL",
                 "detail": "schema %r != %s" % (st.get("schema"), SCHEMA)}], False
    algorithm = st.get("algorithm", "sha256")
    rows = []
    recomputed = []
    for rec in st.get("entries", []):
        path = rec.get("path")
        try:
            b = anchor_set.read_bytes(root, path)
        except SystemExit as e:
            rows.append({"entry": path, "status": "FAIL", "detail": str(e)})
            continue
        sha = hashlib.sha256(b).hexdigest()
        entry = {"path": path, "sha256": sha, "bytes": len(b)}
        recomputed.append(entry)
        problems = []
        if len(b) != rec.get("bytes"):
            problems.append("bytes %d != %s" % (len(b), rec.get("bytes")))
        if sha != rec.get("sha256"):
            problems.append("sha256 %s != %s" % (sha[:12], str(rec.get("sha256"))[:12]))
        rows.append({"entry": path, "status": "FAIL" if problems else "MATCH",
                     "detail": "; ".join(problems) or "sha256 + bytes match"})
    recomputed.sort(key=lambda e: e["path"])
    expect_root = anchor_set.root_digest(algorithm, recomputed)
    root_ok = expect_root == st.get("root")
    return rows, root_ok, expect_root


def run(root, set_path):
    st = anchor_set.load_set(set_path)
    rows, root_ok, expect_root = evaluate(root, st)
    bad = [r for r in rows if r["status"] != "MATCH"]
    for r in rows:
        print("  %-5s %-44s %s" % (r["status"], r["entry"] or "-", r["detail"]))
    if not root_ok:
        print("  FAIL  root: recomputed %s != recorded %s"
              % (expect_root[:12], str(st.get("root"))[:12]))
    else:
        print("  MATCH root=%s (%d entries)" % (st["root"][:12], len(rows)))
    ok = not bad and root_ok
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def selftest():
    cases = []
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "docs"))
        f1 = os.path.join(td, "docs", "a.txt")
        f2 = os.path.join(td, "b.txt")
        with open(f1, "wb") as f:
            f.write(b"alpha\n")
        with open(f2, "wb") as f:
            f.write(b"beta\n")

        st = anchor_set.build_set(td, "b01", ["docs/a.txt", "b.txt"],
                                  "2026-12-18", "selftest")

        def ok_clean():
            rows, root_ok, _ = evaluate(td, st)
            return root_ok and all(r["status"] == "MATCH" for r in rows)

        cases.append(("clean manifest verifies", ok_clean()))

        # poison 1: one altered byte
        tampered = json.loads(json.dumps(st))
        with open(f1, "wb") as f:
            f.write(b"alpz\n")
        rows, root_ok, _ = evaluate(td, tampered)
        cases.append(("altered byte -> FAIL", not root_ok or any(r["status"] == "FAIL" for r in rows)))

        # poison 2: missing file
        os.remove(f2)
        rows, root_ok, _ = evaluate(td, json.loads(json.dumps(st)))
        cases.append(("missing file -> FAIL", any(r["status"] == "FAIL" for r in rows)))
        with open(f2, "wb") as f:
            f.write(b"beta\n")

        # poison 3: recorded entry sha256 corrupted
        tampered = json.loads(json.dumps(st))
        tampered["entries"][0]["sha256"] = "0" * 64
        rows, root_ok, _ = evaluate(td, tampered)
        cases.append(("corrupted entry hash -> FAIL", any(r["status"] == "FAIL" for r in rows)))

        # poison 4: root corrupted
        tampered = json.loads(json.dumps(st))
        tampered["root"] = "1" * 64
        _, root_ok, _ = evaluate(td, tampered)
        cases.append(("corrupted root -> FAIL", not root_ok))

    bad = [n for n, good in cases if not good]
    for n, good in cases:
        print("  %s %s" % ("PASS" if good else "FAIL", n))
    print("SELFTEST %s %d/%d" % ("OK" if not bad else "FAIL",
                                len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__.strip())
    ap.add_argument("--root", default=".")
    ap.add_argument("--set", default=os.path.join("data", "anchor-set.json"))
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    return run(a.root, a.set)


if __name__ == "__main__":
    sys.exit(main())
