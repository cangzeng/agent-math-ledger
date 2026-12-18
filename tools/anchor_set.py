#!/usr/bin/env python3
"""anchor_set.py — read-side batch manifest builder for the anchoring register.

This half is the *read side*. A batch manifest (`data/anchor-set.json`) lists the
local files a later chain-side sender will post as calldata. The manifest can be
checked from local bytes alone: no chain, no key, no network. The broadcast gate
is `tools/anchor.py`; the chain-side sender is not built yet.

Schema: `anchor-set/v1`

  batch       string, batch id (e.g. "b01"); aligned with the anchor.py item id
              scheme, not with a chain transaction
  created_at  YYYY-MM-DD
  algorithm   hash label. It is data in the manifest, not a verifier constant: a
              future migration changes this string, never the receipt format
  note        free text
  entries     [{path, sha256, bytes}], sorted by path
  root        sha256 over the canonical entries (see `root_digest`)

Usage:
  python tools/anchor_set.py build --root . --batch b01 --out data/anchor-set.json \\
      --entry tools/anchor.py --entry docs/RECEIPT-SHAPE.md
"""
import argparse
import hashlib
import json
import os
import sys

SCHEMA = "anchor-set/v1"
ALGORITHM = "sha256"


# ------------------------------------------------------------------ hashing

def _safe_join(root, path):
    """Resolve `path` under `root`; refuse absolute paths and `..` escapes."""
    if os.path.isabs(path) or path.startswith("/") or path.startswith("\\"):
        raise SystemExit("refuse absolute path: %s" % path)
    norm = os.path.normpath(path)
    if norm in ("..", "") or norm.split(os.sep)[0] == "..":
        raise SystemExit("refuse parent escape: %s" % path)
    return os.path.join(root, norm)


def read_bytes(root, path):
    p = _safe_join(root, path)
    if not os.path.isfile(p):
        raise SystemExit("entry not found: %s" % path)
    with open(p, "rb") as f:
        return f.read()


def file_record(root, path):
    b = read_bytes(root, path)
    return {"path": path, "sha256": hashlib.sha256(b).hexdigest(), "bytes": len(b)}


def canon_entries(entries):
    return json.dumps(entries, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"))


def root_digest(algorithm, entries):
    body = SCHEMA + "|" + algorithm + "|" + canon_entries(entries)
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


# ------------------------------------------------------------------ manifest

def build_set(root, batch, paths, created_at, note, algorithm=ALGORITHM):
    seen = set()
    entries = []
    for p in paths:
        if p in seen:
            raise SystemExit("duplicate entry: %s" % p)
        seen.add(p)
        entries.append(file_record(root, p))
    entries.sort(key=lambda e: e["path"])
    return {
        "schema": SCHEMA,
        "batch": batch,
        "created_at": created_at,
        "algorithm": algorithm,
        "note": note,
        "entries": entries,
        "root": root_digest(algorithm, entries),
    }


def write_set(path, st):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(st, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")


def load_set(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def cmd_build(a):
    st = build_set(a.root, a.batch, a.entry, a.date, a.note, a.algorithm)
    write_set(a.out, st)
    print("batch %s: %d entries, root=%s" % (st["batch"], len(st["entries"]),
                                           st["root"][:12]))
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.strip())
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("build")
    p.add_argument("--root", default=".")
    p.add_argument("--batch", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--entry", action="append", default=[])
    p.add_argument("--note", default="")
    p.add_argument("--date", default=None)
    p.add_argument("--algorithm", default=ALGORITHM)
    p.set_defaults(fn=cmd_build)
    a = ap.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
