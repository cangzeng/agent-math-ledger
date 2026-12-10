#!/usr/bin/env python3
"""verify_manifest.py — independently recompute sha256 of all 12 corpus
attachments and compare against MANIFEST.txt.

Usage:
    python3 checker/verify_manifest.py [--corpus-dir PATH]

Default corpus dir: ../sgc_extracted/cangzeng-semantic-grounding-corpus-ba7b403
relative to this script's grandparent (the ledger repo root).

Exit 0 if every digest matches; exit 1 with a diff report otherwise.
"""
import argparse
import hashlib
import os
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

DEFAULT_CORPUS = _resolve_corpus()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_manifest(corpus_dir):
    entries = {}
    with open(os.path.join(corpus_dir, "MANIFEST.txt"), "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            digest, relpath = line.split(None, 1)
            entries[relpath.strip()] = digest.strip().lower()
    return entries


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus-dir", default=DEFAULT_CORPUS)
    args = ap.parse_args()
    corpus_dir = os.path.abspath(args.corpus_dir)

    if not os.path.isdir(corpus_dir):
        print("ERROR: corpus dir not found: %s" % corpus_dir)
        return 1

    manifest = load_manifest(corpus_dir)
    print("MANIFEST entries: %d" % len(manifest))

    mismatches = []
    missing = []
    checked = 0
    for relpath, expected in sorted(manifest.items()):
        fpath = os.path.join(corpus_dir, relpath.replace("/", os.sep))
        if not os.path.isfile(fpath):
            missing.append(relpath)
            continue
        actual = sha256_file(fpath)
        checked += 1
        if actual != expected:
            mismatches.append((relpath, expected, actual))

    print("Files checked: %d" % checked)
    if missing:
        print("MISSING FILES: %d" % len(missing))
        for m in missing:
            print("  MISSING %s" % m)
    if mismatches:
        print("DIGEST MISMATCHES: %d" % len(mismatches))
        for relpath, expected, actual in mismatches:
            print("  MISMATCH %s" % relpath)
            print("    expected %s" % expected)
            print("    actual   %s" % actual)

    if mismatches or missing:
        print("RESULT: FAIL")
        return 1
    print("RESULT: ALL %d DIGESTS MATCH" % checked)
    return 0


if __name__ == "__main__":
    sys.exit(main())
