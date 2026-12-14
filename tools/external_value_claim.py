#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""external_value_claim.py - Art. 21 machine check (candidate clause, not yet in force).

Answers exactly one question:

    At commit <sha>, does this ledger contain a row that authorizes an external
    unit of value?

Three receipts, all checkable, none of them a verdict about any currency:

    NO-AUTHORIZING-ROW   exit 0   rows/** enumerated, zero authorizing rows
    CLAIM-HOLDS          exit 1   an authorizing row exists; its id is the credential
    UNMEASURED           exit 2   cannot answer: no git, no rows/, unreadable file

Deliberate choices:

  * Field-name enumeration, never substring matching on values. R1 forbids
    substring classification; "S1" once put 5 of 10 trades on the wrong side
    while every static check stayed green.
  * Absence is reported with sha + sampled_at. An undated absence is not a
    receipt; it is a memory.
  * A worktree that differs from HEAD is reported as `-dirty`, because absence
    measured on a dirty tree is not an absence at that commit.
  * UNMEASURED is not NO-AUTHORIZING-ROW: a directory we failed to read is not
    an empty directory.

Usage:
    python tools/external_value_claim.py --root .
    python tools/external_value_claim.py --root . --json
    python tools/external_value_claim.py --selftest      # R5 poison test
"""

import argparse
import datetime
import glob
import json
import os
import subprocess
import sys

# Art.21.2: the authorizing field set is an explicit enumeration.
AUTHORIZING_FIELDS = (
    "authorizes_external_value",
    "external_value_authorization",
    "accepts_external_unit",
    "backs_external_value",
    "settles_external_value",
)

EXIT_NO_ROW, EXIT_HOLDS, EXIT_UNMEASURED = 0, 1, 2


def _walk(node, path, hits):
    if isinstance(node, dict):
        for key, value in node.items():
            if key in AUTHORIZING_FIELDS:
                hits.append(
                    {
                        "where": path + "/" + key,
                        "authorizing": bool(value) and value not in ("", 0),
                        "value": value if isinstance(value, (str, int, float, bool)) else "<object>",
                    }
                )
            _walk(value, path + "/" + str(key), hits)
    elif isinstance(node, list):
        for i, value in enumerate(node):
            _walk(value, "%s[%d]" % (path, i), hits)


def collect(root):
    """Return (rows_scanned, hits, errors) for root/rows/**/*.json."""
    rows_dir = os.path.join(root, "rows")
    if not os.path.isdir(rows_dir):
        return 0, [], ["no rows/ directory at %s" % rows_dir]
    files = sorted(glob.glob(os.path.join(rows_dir, "**", "*.json"), recursive=True))
    hits, errors, scanned = [], [], 0
    for path in files:
        rel = os.path.relpath(path, root).replace(os.sep, "/")
        try:
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError) as exc:
            errors.append("%s: %s" % (rel, exc))
            continue
        scanned += 1
        found = []
        _walk(data, rel, found)
        for hit in found:
            hit["row_file"] = rel
        hits.extend(found)
    return scanned, hits, errors


def git_sha(root):
    try:
        out = subprocess.run(
            ["git", "-C", root, "rev-parse", "--short", "HEAD"],
            capture_output=True, text=True, timeout=20,
        )
        if out.returncode != 0:
            return None, "git rev-parse failed: " + out.stderr.strip()[:120]
        sha = out.stdout.strip()
        dirty = subprocess.run(
            ["git", "-C", root, "status", "--porcelain"],
            capture_output=True, text=True, timeout=20,
        )
        if dirty.returncode == 0 and dirty.stdout.strip():
            sha += "-dirty"
        return sha, None
    except (OSError, subprocess.SubprocessError) as exc:
        return None, "git unavailable: %s" % exc


def verdict(root):
    scanned, hits, errors = collect(root)
    sha, sha_err = git_sha(root)
    authorizing = [h for h in hits if h["authorizing"]]
    now = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()

    result = {
        "check": "external-value-claim/Art.21",
        "root": os.path.abspath(root),
        "sha": sha,
        "sampled_at": now,
        "rows_scanned": scanned,
        "authorizing_rows": [h["row_file"] for h in authorizing],
        "declared_absent": [h["where"] for h in hits if not h["authorizing"]],
        "errors": errors,
    }

    if errors or sha is None:
        result["verdict"] = "UNMEASURED"
        result["reason"] = (errors or [sha_err])[0]
        return result, EXIT_UNMEASURED
    if authorizing:
        result["verdict"] = "CLAIM-HOLDS"
        return result, EXIT_HOLDS
    result["verdict"] = "NO-AUTHORIZING-ROW"
    return result, EXIT_NO_ROW


def selftest():
    """R5: poison the rule and confirm the gate fails. A gate that stays green
    under poison is a false green and does not count as an implementation."""
    import shutil
    import tempfile

    ok = True
    with tempfile.TemporaryDirectory() as tmp:
        rows = os.path.join(tmp, "rows")
        os.makedirs(rows)
        with open(os.path.join(rows, "ROW-2099-0001.json"), "w", encoding="utf-8") as fh:
            json.dump({"row_id": "ROW-2099-0001", "certificate_status": "SUSPENDED"}, fh)

        # A temp directory is not a repo: without a sha the check must say
        # UNMEASURED, not "no authorizing row". So give it one, on purpose.
        for cmd in (
            ["git", "init", "-q"],
            ["git", "config", "user.email", "selftest@local"],
            ["git", "config", "user.name", "selftest"],
            ["git", "add", "rows"],
            ["git", "commit", "-q", "-m", "selftest base"],
        ):
            subprocess.run(cmd, cwd=tmp, check=True, capture_output=True)

        clean, code = verdict(tmp)
        print("  clean copy      : %-18s exit=%d" % (clean["verdict"], code))
        ok &= clean["verdict"] == "NO-AUTHORIZING-ROW" and code == EXIT_NO_ROW

        poisoned_path = os.path.join(rows, "ROW-2099-0002.json")
        with open(poisoned_path, "w", encoding="utf-8") as fh:
            json.dump({"row_id": "ROW-2099-0002", "authorizes_external_value": "UNIT-X"}, fh)

        poisoned, code2 = verdict(tmp)
        print("  poisoned copy   : %-18s exit=%d  rows=%s"
              % (poisoned["verdict"], code2, poisoned["authorizing_rows"]))
        ok &= poisoned["verdict"] == "CLAIM-HOLDS" and code2 == EXIT_HOLDS

        empty = os.path.join(tmp, "empty")
        os.makedirs(empty)
        unmeasured, code3 = verdict(empty)
        print("  no rows/        : %-18s exit=%d" % (unmeasured["verdict"], code3))
        ok &= unmeasured["verdict"] == "UNMEASURED" and code3 == EXIT_UNMEASURED

    print("RESULT: %s" % ("POISON PASS" if ok else "POISON FAIL"))
    return 0 if ok else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description="Art.21 external value claim check (candidate).")
    parser.add_argument("--root", default=".", help="repository root")
    parser.add_argument("--json", action="store_true", help="print the full receipt as JSON")
    parser.add_argument("--selftest", action="store_true", help="run the R5 poison test")
    args = parser.parse_args(argv)

    if args.selftest:
        return selftest()

    result, code = verdict(args.root)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(
            "EVC %s  sha=%s  sampled_at=%s  rows=%d"
            % (result["verdict"], result["sha"], result["sampled_at"], result["rows_scanned"])
        )
        if result["authorizing_rows"]:
            print("  authorizing rows: " + ", ".join(result["authorizing_rows"]))
        if result.get("reason"):
            print("  reason: " + result["reason"])
    return code


if __name__ == "__main__":
    sys.exit(main())
