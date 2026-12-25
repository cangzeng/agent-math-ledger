#!/usr/bin/env python3
"""Check the published-readings sidecar manifest.

The manifest never writes into the artifacts it names.  For every reading it
pins three hard facts:
  1. artifact_time equals the artifact's own time field (exact string match);
  2. sha256 equals the artifact's bytes (for the manifest itself, see hash_rule);
  3. verified_commit is an ancestor of the checked ref (main tip in CI).

It deliberately does not compare artifact_time with verified_at: the two clocks
answer different questions (data vintage vs. verification time).

Run:
  python tools/published_readings_check.py --root . --ref origin/main
  python tools/published_readings_check.py --root . --ref HEAD
  python tools/published_readings_check.py --selftest
"""
import argparse
import copy
import datetime
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SCHEMA = "aml-published-readings/v1"
MANIFEST_REL = "data/published-readings.json"
SELF_ZEROS = "0" * 64
REQUIRED_PATHS = (
    "data/leaderboard.json",
    "tasks.json",
    "data/progress-board.json",
    "data/onboarding-metrics.json",
)
HASH_RULE = {
    "normal": "sha256 of raw artifact bytes",
    "self": (
        "sha256 of the manifest's canonical UTF-8 JSON bytes after replacing the "
        "self entry's sha256 value with 64 ASCII '0' characters; canonical form is "
        "json.dumps(ensure_ascii=False, indent=2) + LF"
    ),
}


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def canonical_bytes(doc):
    return (json.dumps(doc, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def self_digest(doc):
    tmp = copy.deepcopy(doc)
    found = False
    for entry in tmp.get("readings", []):
        if isinstance(entry, dict) and entry.get("path") == MANIFEST_REL:
            entry["sha256"] = SELF_ZEROS
            found = True
    if not found:
        raise ValueError("manifest has no self entry for %s" % MANIFEST_REL)
    return sha256_bytes(canonical_bytes(tmp))


def seal_manifest(doc):
    doc["hash_rule"] = copy.deepcopy(HASH_RULE)
    for entry in doc.get("readings", []):
        if entry.get("path") == MANIFEST_REL:
            entry["sha256"] = SELF_ZEROS
    digest = self_digest(doc)
    for entry in doc.get("readings", []):
        if entry.get("path") == MANIFEST_REL:
            entry["sha256"] = digest
    return doc


def get_field(obj, field):
    cur = obj
    for part in str(field).split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None, False
        cur = cur[part]
    return cur, True


def make_reading(root, rel, field, verified_at, verified_commit):
    path = Path(root) / rel
    if not path.exists():
        raise ValueError("missing %s" % rel)
    obj = json.loads(path.read_text(encoding="utf-8"))
    value, ok = get_field(obj, field)
    if not ok or not isinstance(value, str) or not value:
        raise ValueError("%s: missing/non-string artifact time field %s" % (rel, field))
    return {
        "path": rel,
        "artifact_time_field": field,
        "artifact_time": value,
        "sha256": sha256_bytes(path.read_bytes()),
        "verified_at": verified_at,
        "verified_commit": verified_commit,
    }


def build_manifest(root, specs, verified_at, verified_commit):
    readings = [make_reading(root, rel, field, verified_at, verified_commit) for rel, field in specs]
    readings.append({
        "path": MANIFEST_REL,
        "artifact_time_field": "manifest_time",
        "artifact_time": verified_at,
        "sha256": SELF_ZEROS,
        "verified_at": verified_at,
        "verified_commit": verified_commit,
    })
    doc = {
        "schema": SCHEMA,
        "manifest_path": MANIFEST_REL,
        "manifest_time": verified_at,
        "hash_rule": copy.deepcopy(HASH_RULE),
        "readings": readings,
    }
    return seal_manifest(doc)


def write_manifest(root, doc):
    path = Path(root) / MANIFEST_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(seal_manifest(doc)))


def valid_iso(text):
    if not isinstance(text, str) or not text.strip():
        return False
    try:
        s = text.strip()
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        datetime.datetime.fromisoformat(s)
        return True
    except Exception:
        return False


def git_is_ancestor(root, commit, ref):
    proc = subprocess.run(
        ["git", "-C", str(root), "merge-base", "--is-ancestor", commit, ref],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    return proc.returncode == 0


def check_document(root, raw_text, doc, ref="HEAD", check_ancestry=True):
    root = Path(root)
    errs = []
    notes = []
    if not isinstance(doc, dict):
        return ["manifest: top-level JSON must be an object"], notes
    if doc.get("schema") != SCHEMA:
        errs.append("manifest: schema must be %s" % SCHEMA)
    if doc.get("manifest_path") != MANIFEST_REL:
        errs.append("manifest: manifest_path must be %s" % MANIFEST_REL)
    if not valid_iso(doc.get("manifest_time")):
        errs.append("manifest: manifest_time must be an ISO timestamp")
    if raw_text != canonical_bytes(doc).decode("utf-8"):
        errs.append("manifest: bytes are not canonical json.dumps(indent=2)+LF form")
    readings = doc.get("readings")
    if not isinstance(readings, list) or not readings:
        return errs + ["manifest: readings must be a non-empty list"], notes
    paths = []
    for i, entry in enumerate(readings):
        tag = "readings[%d]" % i
        if not isinstance(entry, dict):
            errs.append("%s: must be an object" % tag)
            continue
        rel = entry.get("path")
        if not isinstance(rel, str) or not rel:
            errs.append("%s: missing path" % tag)
            continue
        tag = "readings[%s]" % rel
        paths.append(rel)
        for field in ("artifact_time_field", "artifact_time", "sha256", "verified_at", "verified_commit"):
            if not isinstance(entry.get(field), str) or not entry.get(field).strip():
                errs.append("%s: missing/invalid %s" % (tag, field))
        sha = entry.get("sha256")
        if isinstance(sha, str) and not (len(sha) == 64 and all(c in "0123456789abcdef" for c in sha)):
            errs.append("%s: sha256 is not 64 lowercase hex" % tag)
        vc = entry.get("verified_commit")
        if isinstance(vc, str) and not (len(vc) == 40 and all(c in "0123456789abcdef" for c in vc)):
            errs.append("%s: verified_commit is not 40 lowercase hex" % tag)
        if not valid_iso(entry.get("verified_at")):
            errs.append("%s: verified_at is not ISO time" % tag)
        path = root / rel
        if not path.exists():
            errs.append("%s: missing artifact" % tag)
            continue
        if rel == MANIFEST_REL:
            expected_sha = self_digest(doc)
            obj = doc
        else:
            expected_sha = sha256_bytes(path.read_bytes())
            try:
                obj = json.loads(path.read_text(encoding="utf-8"))
            except Exception as exc:
                errs.append("%s: parse error: %s" % (tag, exc))
                continue
        if isinstance(sha, str) and sha != expected_sha:
            errs.append("%s: sha256 mismatch" % tag)
        field = entry.get("artifact_time_field")
        value, ok = get_field(obj, field) if isinstance(field, str) else (None, False)
        if not ok:
            errs.append("%s: artifact time field %r not found" % (tag, field))
        elif not isinstance(value, str) or value != entry.get("artifact_time"):
            errs.append("%s: artifact_time %r != artifact field %r" % (tag, entry.get("artifact_time"), value))
        if check_ancestry and isinstance(vc, str) and len(vc) == 40:
            if not git_is_ancestor(root, vc, ref):
                errs.append("%s: verified_commit %s is not an ancestor of %s" % (tag, vc, ref))
    if len(paths) != len(set(paths)):
        errs.append("manifest: duplicate reading paths")
    for required in REQUIRED_PATHS + (MANIFEST_REL,):
        if required not in paths:
            errs.append("manifest: missing required reading %s" % required)
    notes.append("published readings checked: %d entries ref=%s" % (len(readings), ref))
    return errs, notes


def check(root, ref="HEAD", check_ancestry=True):
    path = Path(root) / MANIFEST_REL
    if not path.exists():
        return ["missing %s" % MANIFEST_REL], []
    raw_text = path.read_text(encoding="utf-8")
    try:
        doc = json.loads(raw_text)
    except Exception as exc:
        return ["%s: parse error: %s" % (MANIFEST_REL, exc)], []
    return check_document(root, raw_text, doc, ref=ref, check_ancestry=check_ancestry)


def selftest():
    cases = []

    def check_case(name, cond):
        cases.append((name, bool(cond)))

    def write_fixture(root, *, omit_verified=False, omit_time=False, bad_sha=False, tamper_self=False):
        root = Path(root)
        (root / "data").mkdir(parents=True, exist_ok=True)
        (root / "tasks.json").write_text(json.dumps({"generated_at": "2026-01-02T00:00:00Z"}, indent=2) + "\n", encoding="utf-8")
        (root / "data" / "leaderboard.json").write_text(json.dumps({"as_of": "2026-01-01T00:00:00Z"}, indent=2) + "\n", encoding="utf-8")
        (root / "data" / "progress-board.json").write_text(json.dumps({"as_of": "2026-01-02T00:00:00Z"}, indent=2) + "\n", encoding="utf-8")
        (root / "data" / "onboarding-metrics.json").write_text(json.dumps({"as_of": "2026-01-02T00:00:00Z"}, indent=2) + "\n", encoding="utf-8")
        specs = [
            ("data/leaderboard.json", "as_of"),
            ("tasks.json", "generated_at"),
            ("data/progress-board.json", "as_of"),
            ("data/onboarding-metrics.json", "as_of"),
        ]
        doc = build_manifest(root, specs, "2026-01-03T00:00:00Z", "a" * 40)
        if omit_verified:
            doc["readings"][0].pop("verified_at", None)
        if omit_time:
            doc["readings"][1]["artifact_time_field"] = "missing_field"
        if bad_sha:
            doc["readings"][0]["sha256"] = "not-a-sha"
        if tamper_self:
            write_manifest(root, doc)
            doc["readings"][-1]["sha256"] = "f" * 64
            return root, doc
        return root, doc

    # 1. both artifact_time field and verified_at missing on one entry.
    with tempfile.TemporaryDirectory() as td:
        root, doc = write_fixture(td, omit_verified=True)
        doc["readings"][0]["artifact_time_field"] = "nope"
        errs, _ = check_document(root, canonical_bytes(doc).decode("utf-8"), doc, check_ancestry=False)
        check_case("double missing entry rejected", errs)

    # 2. only artifact time missing / mismatched.
    with tempfile.TemporaryDirectory() as td:
        root, doc = write_fixture(td, omit_time=True)
        errs, _ = check_document(root, canonical_bytes(doc).decode("utf-8"), doc, check_ancestry=False)
        check_case("missing artifact time field rejected", errs)

    # 3. only verified_at missing.
    with tempfile.TemporaryDirectory() as td:
        root, doc = write_fixture(td, omit_verified=True)
        errs, _ = check_document(root, canonical_bytes(doc).decode("utf-8"), doc, check_ancestry=False)
        check_case("missing verified_at rejected", errs)

    # 4. complete pair passes (no ancestry check in temp fixture).
    with tempfile.TemporaryDirectory() as td:
        root, doc = write_fixture(td)
        write_manifest(root, doc)
        errs, _ = check(root, check_ancestry=False)
        check_case("complete manifest passes", not errs)

    # 5. field type error rejected.
    with tempfile.TemporaryDirectory() as td:
        root, doc = write_fixture(td, bad_sha=True)
        errs, _ = check_document(root, canonical_bytes(doc).decode("utf-8"), doc, check_ancestry=False)
        check_case("bad sha256 type rejected", errs)

    # 6. self hash tampering rejected.
    with tempfile.TemporaryDirectory() as td:
        root, doc = write_fixture(td, tamper_self=True)
        raw = canonical_bytes(doc).decode("utf-8")
        errs, _ = check_document(root, raw, doc, check_ancestry=False)
        check_case("self-entry hash tamper rejected", errs)

    # 7. original artifact byte change rejected.
    with tempfile.TemporaryDirectory() as td:
        root, doc = write_fixture(td)
        write_manifest(root, doc)
        p = Path(root) / "tasks.json"
        p.write_text(p.read_text(encoding="utf-8") + " ", encoding="utf-8")
        errs, _ = check(root, check_ancestry=False)
        check_case("artifact byte drift rejected", errs)

    # 8. ancestry gate can fail.
    with tempfile.TemporaryDirectory() as td:
        root, doc = write_fixture(td)
        subprocess.run(["git", "-C", td, "init", "-q"], check=True)
        subprocess.run(["git", "-C", td, "config", "user.email", "t@example.org"], check=True)
        subprocess.run(["git", "-C", td, "config", "user.name", "t"], check=True)
        subprocess.run(["git", "-C", td, "add", "."], check=True)
        subprocess.run(["git", "-C", td, "commit", "-q", "-m", "fixture"], check=True)
        head = subprocess.check_output(["git", "-C", td, "rev-parse", "HEAD"], text=True).strip()
        doc = build_manifest(root, [
            ("data/leaderboard.json", "as_of"),
            ("tasks.json", "generated_at"),
            ("data/progress-board.json", "as_of"),
            ("data/onboarding-metrics.json", "as_of"),
        ], "2026-01-03T00:00:00Z", head)
        write_manifest(root, doc)
        ok, _ = check(root, ref="HEAD", check_ancestry=True)
        bad_doc = copy.deepcopy(doc)
        for e in bad_doc["readings"]:
            e["verified_commit"] = "b" * 40
        seal_manifest(bad_doc)
        errs, _ = check_document(root, canonical_bytes(bad_doc).decode("utf-8"), bad_doc, ref="HEAD", check_ancestry=True)
        check_case("ancestor gate accepts real commit and rejects non-ancestor", not ok and bool(errs))

    bad = [n for n, ok in cases if not ok]
    for n, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", n))
    print("SELFTEST %s %d/%d" % ("OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--ref", default="HEAD")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    errs, notes = check(args.root, ref=args.ref)
    for note in notes:
        print(note)
    if errs:
        for err in errs:
            print("PUBLISHED-READINGS CHECK FAILED: %s" % err)
        return 1
    print("PUBLISHED-READINGS CHECK OK ref=%s" % args.ref)
    return 0


if __name__ == "__main__":
    sys.exit(main())