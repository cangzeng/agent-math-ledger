#!/usr/bin/env python3
"""Leave-one-out replay fixtures for two historical fail-closed paths.

Fixture A (published-readings squash):
  Build a manifest on a feature branch, squash-merge the branch so the
  original verified_commit is no longer an ancestor of main, and replay the
  restamp + reseal fix.  A complete restamp passes; omitting the self entry,
  omitting any one artifact entry, or tampering with the self hash fails.

Fixture B (global-credit duplicate entries):
  Build a valid synthetic global-credit ledger, then replay duplicate-id and
  duplicate-artifact mutations.  Both must be rejected by the ledger checker;
  removing the duplicated entry must restore acceptance.

The fixtures live only in temporary directories and never modify repository
data, credit, rows, tasks, feeds, or the leaderboard.

Run:
  python tools/loo_replay_check.py --selftest
  python tools/loo_replay_check.py --poison
  python tools/loo_replay_check.py --selftest --fixture published-readings
  python tools/loo_replay_check.py --poison --fixture global-credit
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import global_credit_check as gcc
import published_readings_check as prc
import published_readings_stamp as prs

FIXTURES = ("published-readings", "global-credit")
ARTIFACT_SPECS = (
    ("data/leaderboard.json", "as_of"),
    ("tasks.json", "generated_at"),
    ("data/progress-board.json", "as_of"),
    ("data/onboarding-metrics.json", "as_of"),
)
FIXTURE_TIME_1 = "2026-01-02T00:00:00Z"
FIXTURE_TIME_2 = "2026-01-03T00:00:00Z"


def _git(root, *args):
    return subprocess.run(
        ["git", "-C", str(root)] + list(args),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=True,
    ).stdout.strip()


def _init_repo(root):
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "fixture@example.org")
    _git(root, "config", "user.name", "fixture")
    _git(root, "config", "commit.gpgsign", "false")


def _write_artifacts(root):
    root = Path(root)
    (root / "data").mkdir(parents=True, exist_ok=True)
    payloads = {
        "data/leaderboard.json": {"as_of": "2026-01-01T00:00:00Z"},
        "tasks.json": {"generated_at": "2026-01-02T00:00:00Z"},
        "data/progress-board.json": {"as_of": "2026-01-02T00:00:00Z"},
        "data/onboarding-metrics.json": {"as_of": "2026-01-02T00:00:00Z"},
    }
    for rel, obj in payloads.items():
        (root / rel).write_text(
            json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )


def _prepare_squash_repo(root):
    """Return (squash_commit, stale_manifest_doc) for fixture A."""
    root = Path(root)
    _init_repo(root)
    (root / "README.md").write_text("fixture\n", encoding="utf-8")
    _git(root, "add", "README.md")
    _git(root, "commit", "-q", "-m", "base")

    _git(root, "switch", "-q", "-c", "feature")
    _write_artifacts(root)
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "feature artifacts")
    branch_commit = _git(root, "rev-parse", "HEAD")
    stale_doc = prc.build_manifest(
        root, ARTIFACT_SPECS, FIXTURE_TIME_1, branch_commit
    )
    prc.write_manifest(root, stale_doc)
    _git(root, "add", prc.MANIFEST_REL)
    _git(root, "commit", "-q", "-m", "seal manifest on feature")

    _git(root, "switch", "-q", "master")
    _git(root, "merge", "--squash", "-q", "feature")
    _git(root, "commit", "-q", "-m", "squash merge feature")
    squash_commit = _git(root, "rev-parse", "HEAD")
    return squash_commit, stale_doc


def _commit_manifest(root, doc, message):
    prc.write_manifest(root, doc)
    _git(root, "add", prc.MANIFEST_REL)
    _git(root, "commit", "-q", "-m", message)
    return _git(root, "rev-parse", "HEAD")


def _expect_rejected(checker, *args, **kwargs):
    try:
        checker(*args, **kwargs)
    except Exception:
        return True
    return False


def _record(results, name, ok, detail=""):
    results.append((name, bool(ok), detail))


def fixture_published_readings_selftest(results):
    with tempfile.TemporaryDirectory(prefix="loo-pr-") as td:
        root = Path(td)
        squash_commit, stale_doc = _prepare_squash_repo(root)

        errs, _ = prc.check(root, ref="HEAD", check_ancestry=True)
        _record(
            results,
            "published-readings/squash stale verified_commit rejected",
            any("not an ancestor" in e for e in errs),
            "errors=%d" % len(errs),
        )

        # Full fix: refresh all four artifact entries plus the self entry.
        base = copy.deepcopy(stale_doc)
        fixed_doc = prs.update_manifest(
            root,
            base,
            [rel for rel, _ in ARTIFACT_SPECS],
            FIXTURE_TIME_2,
            squash_commit,
        )
        fix_commit = _commit_manifest(root, fixed_doc, "restamp after squash")
        errs, notes = prc.check(root, ref=fix_commit, check_ancestry=True)
        self_entry = next(
            e for e in fixed_doc["readings"] if e.get("path") == prc.MANIFEST_REL
        )
        _record(
            results,
            "published-readings/full restamp passes",
            not errs,
            "; ".join(notes),
        )
        _record(
            results,
            "published-readings/self entry resealed consistently",
            self_entry["sha256"] == prc.self_digest(fixed_doc)
            and self_entry["sha256"] != prc.SELF_ZEROS,
            "self=%s" % self_entry["sha256"][:12],
        )

        # Leave-one-out #1: omit the self entry from the restamp.
        omit_self = copy.deepcopy(stale_doc)
        for entry in omit_self["readings"]:
            if entry.get("path") != prc.MANIFEST_REL:
                entry["verified_at"] = FIXTURE_TIME_2
                entry["verified_commit"] = squash_commit
        prc.seal_manifest(omit_self)
        errs, _ = prc.check_document(
            root,
            prc.canonical_bytes(omit_self).decode("utf-8"),
            omit_self,
            ref=fix_commit,
            check_ancestry=True,
        )
        _record(
            results,
            "published-readings/omitting self restamp rejected",
            any("not an ancestor" in e or "sha256 mismatch" in e for e in errs),
            "errors=%d" % len(errs),
        )

        # Leave-one-out #2: omit each artifact entry in turn from the restamp.
        for omitted, _ in ARTIFACT_SPECS:
            partial = copy.deepcopy(stale_doc)
            keep = [rel for rel, _ in ARTIFACT_SPECS if rel != omitted]
            partial = prs.update_manifest(
                root, partial, keep, FIXTURE_TIME_2, squash_commit
            )
            errs, _ = prc.check_document(
                root,
                prc.canonical_bytes(partial).decode("utf-8"),
                partial,
                ref=fix_commit,
                check_ancestry=True,
            )
            _record(
                results,
                "published-readings/omitting %s rejected" % omitted,
                bool(errs),
                "errors=%d" % len(errs),
            )

        # Leave-one-out #3: tamper only the self seal after a clean restamp.
        tampered = copy.deepcopy(fixed_doc)
        for entry in tampered["readings"]:
            if entry.get("path") == prc.MANIFEST_REL:
                entry["sha256"] = "f" * 64
        errs, _ = prc.check_document(
            root,
            prc.canonical_bytes(tampered).decode("utf-8"),
            tampered,
            ref=fix_commit,
            check_ancestry=True,
        )
        _record(
            results,
            "published-readings/tampered self seal rejected",
            any("sha256 mismatch" in e for e in errs),
            "errors=%d" % len(errs),
        )


def _synthetic_credit_doc():
    source_commit = "a" * 40
    snapshots = {
        name: {
            "commit": source_commit,
            "url": "https://github.com/cangzeng/%s" % name,
        }
        for name in gcc.LEDGERS
    }
    entries = []
    specs = (
        ("G-001", "alice", "agent-math-ledger", "method_receipt", "docs/receipts/a.md", 4.0),
        ("G-002", "bob", "agent-physics-ledger", "reproduction", "docs/repro/b.md", 4.0),
        ("G-003", "carol", "falsification-ledger", "s1_artifact", "docs/artifacts/c.md", 2.0),
    )
    for entry_id, actor, ledger, lane, artifact, weight in specs:
        entries.append(
            {
                "id": entry_id,
                "actor": actor,
                "ledger": ledger,
                "lane": lane,
                "ref": "fixture-ref-%s" % entry_id,
                "label": "fixture %s" % lane,
                "artifact": artifact,
                "url": "https://github.com/cangzeng/%s/blob/%s/%s" % (
                    ledger, source_commit, artifact
                ),
                "recorded_at": "2026-01-02",
                "source_commit": source_commit,
                "evidence_sha256": "b" * 64,
                "weight": weight,
                "note": "synthetic fixture",
            }
        )
    closure_entries = [
        {
            "id": "G-CL-001",
            "actor": "dave",
            "ledger": "agent-physics-ledger",
            "lane": "closure",
            "row_id": "PHY-0001",
            "state": "CLOSED",
            "closed_at": "2026-01-02",
            "source": "rows/ROW-2026-0001.json",
            "url": "https://github.com/cangzeng/agent-physics-ledger/blob/%s/rows/ROW-2026-0001.json"
            % source_commit,
            "source_commit": source_commit,
            "evidence_sha256": "c" * 64,
            "weight": 4.0,
            "note": "synthetic closure",
        }
    ]
    return {
        "schema": gcc.SCHEMA,
        "weights": {**gcc.WEIGHTS, "closure": gcc.CLOSURE_WEIGHT},
        "source_snapshots": snapshots,
        "entries": entries,
        "closure_entries": closure_entries,
        "summary": _credit_summary(entries, closure_entries),
    }


def _credit_summary(entries, closure_entries):
    return {
        "work_entries": len(entries),
        "work_credit_total": round(sum(e["weight"] for e in entries), 6),
        "closure_entries": len(closure_entries),
        "closure_credit_total": round(
            sum(e["weight"] for e in closure_entries), 6
        ),
    }


def _recompute_credit_summary(doc):
    doc["summary"] = _credit_summary(doc["entries"], doc["closure_entries"])
    return doc


def _validate_credit_ok(doc):
    try:
        gcc.validate(doc)
    except gcc.LedgerError:
        return False
    return True


def fixture_global_credit_selftest(results):
    doc = _synthetic_credit_doc()
    _record(results, "global-credit/valid base ledger passes", _validate_credit_ok(doc))

    # Leave-one-out over work entries: every single removal remains valid.
    for i, removed in enumerate(doc["entries"]):
        candidate = copy.deepcopy(doc)
        candidate["entries"] = [
            e for j, e in enumerate(candidate["entries"]) if j != i
        ]
        _recompute_credit_summary(candidate)
        _record(
            results,
            "global-credit/leave-one-out entry %s still valid" % removed["id"],
            _validate_credit_ok(candidate),
        )

    # Duplicate id must be rejected.
    dup_id = copy.deepcopy(doc)
    dup_id["entries"][1]["id"] = dup_id["entries"][0]["id"]
    dup_id = _recompute_credit_summary(dup_id)
    _record(
        results,
        "global-credit/duplicate id rejected",
        not _validate_credit_ok(dup_id),
    )

    # Duplicate (ledger, artifact) with a fresh id must be rejected.
    dup_artifact = copy.deepcopy(doc)
    dup_artifact["entries"][1]["id"] = "G-999"
    dup_artifact["entries"][1]["ledger"] = dup_artifact["entries"][0]["ledger"]
    dup_artifact["entries"][1]["artifact"] = dup_artifact["entries"][0]["artifact"]
    dup_artifact = _recompute_credit_summary(dup_artifact)
    _record(
        results,
        "global-credit/duplicate artifact rejected",
        not _validate_credit_ok(dup_artifact),
    )

    # Removing the duplicated entry must restore acceptance: the rejection is
    # caused by duplication, not by a malformed fixture.
    recovered = copy.deepcopy(dup_artifact)
    recovered["entries"] = [recovered["entries"][0]] + recovered["entries"][2:]
    recovered = _recompute_credit_summary(recovered)
    _record(
        results,
        "global-credit/removing duplicate restores acceptance",
        _validate_credit_ok(recovered),
    )


def run_selftest(fixtures):
    results = []
    if "published-readings" in fixtures:
        fixture_published_readings_selftest(results)
    if "global-credit" in fixtures:
        fixture_global_credit_selftest(results)
    return _emit("SELFTEST", results)


def run_poison(fixtures):
    """Negative-only replay: each intentional break must be rejected."""
    results = []
    if "published-readings" in fixtures:
        with tempfile.TemporaryDirectory(prefix="loo-pr-poison-") as td:
            root = Path(td)
            squash_commit, stale_doc = _prepare_squash_repo(root)
            errs, _ = prc.check(root, ref="HEAD", check_ancestry=True)
            _record(
                results,
                "published-readings/poison stale squash commit",
                bool(errs),
                "errors=%d" % len(errs),
            )

            fixed_doc = prs.update_manifest(
                root,
                copy.deepcopy(stale_doc),
                [rel for rel, _ in ARTIFACT_SPECS],
                FIXTURE_TIME_2,
                squash_commit,
            )
            fix_commit = _commit_manifest(root, fixed_doc, "poison restamp")
            bad_self = copy.deepcopy(fixed_doc)
            for entry in bad_self["readings"]:
                if entry.get("path") == prc.MANIFEST_REL:
                    entry["sha256"] = "0" * 64
            errs, _ = prc.check_document(
                root,
                prc.canonical_bytes(bad_self).decode("utf-8"),
                bad_self,
                ref=fix_commit,
                check_ancestry=True,
            )
            _record(
                results,
                "published-readings/poison zeroed self seal",
                any("sha256 mismatch" in e for e in errs),
                "errors=%d" % len(errs),
            )

            stale_commit = copy.deepcopy(fixed_doc)
            for entry in stale_commit["readings"]:
                entry["verified_commit"] = "d" * 40
            stale_commit = prc.seal_manifest(stale_commit)
            errs, _ = prc.check_document(
                root,
                prc.canonical_bytes(stale_commit).decode("utf-8"),
                stale_commit,
                ref=fix_commit,
                check_ancestry=True,
            )
            _record(
                results,
                "published-readings/poison non-ancestor verified_commit",
                any("sha256 mismatch" in e or "not an ancestor" in e for e in errs),
                "errors=%d" % len(errs),
            )

    if "global-credit" in fixtures:
        base = _synthetic_credit_doc()
        dup_id = copy.deepcopy(base)
        dup_id["entries"][1]["id"] = dup_id["entries"][0]["id"]
        _record(
            results,
            "global-credit/poison duplicate id rejected",
            _expect_rejected(gcc.validate, dup_id),
        )
        dup_artifact = copy.deepcopy(base)
        dup_artifact["entries"][1]["id"] = "G-999"
        dup_artifact["entries"][1]["ledger"] = dup_artifact["entries"][0]["ledger"]
        dup_artifact["entries"][1]["artifact"] = dup_artifact["entries"][0]["artifact"]
        _record(
            results,
            "global-credit/poison duplicate artifact rejected",
            _expect_rejected(gcc.validate, dup_artifact),
        )
        bad_summary = copy.deepcopy(base)
        bad_summary["summary"]["work_entries"] += 1
        _record(
            results,
            "global-credit/poison stale summary rejected",
            _expect_rejected(gcc.validate, bad_summary),
        )

    return _emit("POISON", results)


def _emit(label, results):
    bad = []
    for name, ok, detail in results:
        suffix = " [%s]" % detail if detail else ""
        print("  %s %s%s" % ("PASS" if ok else "FAIL", name, suffix))
        if not ok:
            bad.append(name)
    print(
        "LOO REPLAY %s %s %d/%d"
        % (label, "OK" if not bad else "FAIL", len(results) - len(bad), len(results))
    )
    return 0 if not bad else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--fixture",
        choices=("all",) + FIXTURES,
        default="all",
        help="run only one fixture (default: all)",
    )
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--poison", action="store_true")
    args = ap.parse_args(argv)
    if not args.selftest and not args.poison:
        ap.error("choose --selftest and/or --poison")
    fixtures = FIXTURES if args.fixture == "all" else (args.fixture,)
    rc = 0
    if args.selftest:
        rc = max(rc, run_selftest(fixtures))
    if args.poison:
        rc = max(rc, run_poison(fixtures))
    return rc


if __name__ == "__main__":
    sys.exit(main())