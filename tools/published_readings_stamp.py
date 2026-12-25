#!/usr/bin/env python3
"""Refresh sidecar manifest rows without touching the artifacts themselves.

Used by the rebuild-derived bot after regenerating tasks.json or
data/onboarding-metrics.json.  It updates only the named entries and the
manifest's self entry, then reseals the self hash.

Run:
  python tools/published_readings_stamp.py . --path tasks.json --verified-commit <sha>
  python tools/published_readings_stamp.py --selftest
"""
import argparse
import copy
import datetime
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import published_readings_check as prc


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def update_manifest(root, doc, paths, verified_at, verified_commit):
    root = Path(root)
    if doc.get("schema") != prc.SCHEMA:
        raise ValueError("manifest schema mismatch")
    readings = doc.get("readings")
    if not isinstance(readings, list):
        raise ValueError("manifest readings missing")
    by_path = {e.get("path"): e for e in readings if isinstance(e, dict)}
    updated = []
    for rel in paths:
        if rel == prc.MANIFEST_REL:
            raise ValueError("self entry is refreshed automatically; do not pass it")
        old = by_path.get(rel)
        if not old or not isinstance(old.get("artifact_time_field"), str):
            raise ValueError("no existing manifest entry/field for %s" % rel)
        updated.append(prc.make_reading(root, rel, old["artifact_time_field"], verified_at, verified_commit))
    if not updated:
        raise ValueError("no paths to stamp")
    for new in updated:
        for i, entry in enumerate(readings):
            if entry.get("path") == new["path"]:
                readings[i] = new
                break
    doc["manifest_time"] = verified_at
    for entry in readings:
        if entry.get("path") == prc.MANIFEST_REL:
            entry["artifact_time"] = verified_at
            entry["verified_at"] = verified_at
            entry["verified_commit"] = verified_commit
            entry["sha256"] = prc.SELF_ZEROS
    return prc.seal_manifest(doc)


def selftest():
    import tempfile
    cases = []

    def check_case(name, cond):
        cases.append((name, bool(cond)))

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "data").mkdir(parents=True, exist_ok=True)
        (root / "tasks.json").write_text(json.dumps({"generated_at": "2026-01-02T00:00:00Z"}, indent=2) + "\n", encoding="utf-8")
        (root / "data" / "leaderboard.json").write_text(json.dumps({"as_of": "2026-01-01T00:00:00Z"}, indent=2) + "\n", encoding="utf-8")
        (root / "data" / "progress-board.json").write_text(json.dumps({"as_of": "2026-01-02T00:00:00Z"}, indent=2) + "\n", encoding="utf-8")
        (root / "data" / "onboarding-metrics.json").write_text(json.dumps({"as_of": "2026-01-02T00:00:00Z"}, indent=2) + "\n", encoding="utf-8")
        specs = [("data/leaderboard.json", "as_of"), ("tasks.json", "generated_at"),
                 ("data/progress-board.json", "as_of"), ("data/onboarding-metrics.json", "as_of")]
        doc = prc.build_manifest(root, specs, "2026-01-03T00:00:00Z", "a" * 40)
        prc.write_manifest(root, doc)
        # regenerate tasks only, then stamp
        (root / "tasks.json").write_text(json.dumps({"generated_at": "2026-01-04T00:00:00Z"}, indent=2) + "\n", encoding="utf-8")
        before = copy.deepcopy(doc)
        update_manifest(root, doc, ["tasks.json"], "2026-01-05T00:00:00Z", "b" * 40)
        prc.write_manifest(root, doc)
        errs, _ = prc.check(root, check_ancestry=False)
        check_case("stamped tasks entry verifies", not errs)
        check_case("unstamped entries keep old verification",
                   before["readings"][0]["verified_at"] == doc["readings"][0]["verified_at"]
                   and doc["readings"][1]["artifact_time"] == "2026-01-04T00:00:00Z")
        check_case("self entry refreshed", doc["manifest_time"] == "2026-01-05T00:00:00Z"
                   and doc["readings"][-1]["verified_commit"] == "b" * 40)
        check_case("self hash is nonzero and verifies",
                   doc["readings"][-1]["sha256"] == prc.self_digest(doc)
                   and doc["readings"][-1]["sha256"] != prc.SELF_ZEROS)

        # unknown path refused
        raised = False
        try:
            update_manifest(root, doc, ["no-such.json"], "2026-01-06T00:00:00Z", "c" * 40)
        except ValueError:
            raised = True
        check_case("unknown path refused", raised)

        # self path refused
        raised = False
        try:
            update_manifest(root, doc, [prc.MANIFEST_REL], "2026-01-06T00:00:00Z", "c" * 40)
        except ValueError:
            raised = True
        check_case("self path refused", raised)

        # schema mismatch refused
        raised = False
        try:
            update_manifest(root, {"schema": "wrong"}, ["tasks.json"], "2026-01-06T00:00:00Z", "c" * 40)
        except ValueError:
            raised = True
        check_case("schema mismatch refused", raised)

    bad = [n for n, ok in cases if not ok]
    for n, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", n))
    print("SELFTEST %s %d/%d" % ("OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("root", nargs="?", default=".")
    ap.add_argument("--path", action="append", default=[])
    ap.add_argument("--verified-commit", default=None)
    ap.add_argument("--verified-at", default=None)
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    root = Path(args.root).resolve()
    if not args.path:
        print("STAMP FAILED: at least one --path is required")
        return 1
    manifest_path = root / prc.MANIFEST_REL
    if not manifest_path.exists():
        print("STAMP FAILED: missing %s" % prc.MANIFEST_REL)
        return 1
    try:
        doc = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception as exc:
        print("STAMP FAILED: parse error: %s" % exc)
        return 1
    commit = args.verified_commit
    if not commit:
        proc = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
        if proc.returncode != 0:
            print("STAMP FAILED: cannot resolve HEAD")
            return 1
        commit = proc.stdout.decode().strip()
    if not (len(commit) == 40 and all(c in "0123456789abcdef" for c in commit)):
        print("STAMP FAILED: verified-commit must be full 40-hex")
        return 1
    verified_at = args.verified_at or utc_now()
    try:
        doc = update_manifest(root, doc, args.path, verified_at, commit)
    except Exception as exc:
        print("STAMP FAILED: %s" % exc)
        return 1
    prc.write_manifest(root, doc)
    print("STAMP OK paths=%s verified_at=%s verified_commit=%s" % (
        ",".join(args.path), verified_at, commit))
    return 0


if __name__ == "__main__":
    sys.exit(main())