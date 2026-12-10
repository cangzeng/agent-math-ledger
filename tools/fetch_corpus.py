"""Fetch the pinned public corpus so the align / manifest checkers can run on a clean clone.

This repository does not store article text (README: hashes only). This script downloads
one immutable commit of `cangzeng/semantic-grounding-corpus`, writes it under `corpus/`,
and verifies:
  1. `MANIFEST.txt` against the sha256 pinned in `corpus/ANCHOR.json`
  2. every per-file digest listed inside `MANIFEST.txt` (24 entries: 12 pdf + 12 md)

Usage:
  python3 tools/fetch_corpus.py            # skip if already fetched and valid
  python3 tools/fetch_corpus.py --force    # re-download
Exit code 0 on success, 1 on any mismatch.
"""
import argparse
import hashlib
import json
import os
import sys
import tempfile
import urllib.request
import zipfile

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
ANCHOR = os.path.join(REPO_ROOT, "corpus", "ANCHOR.json")
DEST = os.path.join(REPO_ROOT, "corpus")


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


def verify(corpus_dir, anchor):
    mf = os.path.join(corpus_dir, "MANIFEST.txt")
    if not os.path.isfile(mf):
        return "MANIFEST.txt missing"
    actual = sha256_file(mf)
    if actual != anchor["manifest_sha256"]:
        return "MANIFEST.txt sha256 mismatch: %s != %s" % (actual, anchor["manifest_sha256"])
    entries = load_manifest(corpus_dir)
    if len(entries) != anchor["manifest_entries"]:
        return "manifest entry count %d != %d" % (len(entries), anchor["manifest_entries"])
    bad = []
    for relpath, expected in sorted(entries.items()):
        p = os.path.join(corpus_dir, relpath.replace("/", os.sep))
        if not os.path.isfile(p):
            bad.append("MISSING " + relpath)
        elif sha256_file(p) != expected:
            bad.append("MISMATCH " + relpath)
    if bad:
        return "%d bad of %d: %s" % (len(bad), len(entries), "; ".join(bad[:4]))
    return "OK: %d digests match" % len(entries)


def fetch(anchor, force):
    url = "https://codeload.github.com/%s/zip/%s" % (anchor["repo"], anchor["commit"])
    tmp = tempfile.mkdtemp(prefix="sgc-")
    zpath = os.path.join(tmp, "corpus.zip")
    print("GET %s" % url)
    with urllib.request.urlopen(url, timeout=180) as r, open(zpath, "wb") as f:
        f.write(r.read())
    with zipfile.ZipFile(zpath) as z:
        wanted = [n for n in z.namelist()
                  if not n.endswith("/")
                  and (n.endswith("/MANIFEST.txt") or "/attachments/" in n)]
        for n in wanted:
            rel = n.split("/", 1)[1]
            out = os.path.join(DEST, rel.replace("/", os.sep))
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with z.open(n) as src, open(out, "wb") as dst:
                dst.write(src.read())
    print("extracted %d files into corpus/" % len(wanted))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    anchor = json.load(open(ANCHOR, encoding="utf-8"))

    if not a.force and os.path.isdir(os.path.join(DEST, "attachments", "text")):
        st = verify(DEST, anchor)
        print("corpus present:", st)
        if st.startswith("OK"):
            return 0
        print("re-fetching because verification failed")

    fetch(anchor, a.force)
    st = verify(DEST, anchor)
    print("after fetch:", st)
    return 0 if st.startswith("OK") else 1


if __name__ == "__main__":
    sys.exit(main())
