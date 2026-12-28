#!/usr/bin/env python3
"""check_submission.py — the mechanical part of submissions/README.md, in one place.

Why this file exists: the four checks were prose with a human behind them, and the
workflow could only run three of them by copy-pasting shell into YAML. Copy-pasted
logic cannot be run against a fixture, so it cannot be shown to be right; it can only
be shown to have run. This script is the same checks, callable on any tree:

    python3 tools/check_submission.py                # checks ./submissions
    python3 tools/check_submission.py --root FIXTURE # checks FIXTURE/submissions

Exit 0 if every submission is well formed, 1 otherwise. It never decides whether a
theorem is true, never closes a row, and never merges anything.

Lanes. A submission directory is one of:
  lean      contains *.lean            -> needs origin.json{statement_sha256, lean_target_sha256}
  run_once  contains receipt.json only -> needs origin.json{origin_kind: run_once, task_id, one anchor}
  t2_data   submissions/t2/.../manifest.json only -> aml-t2-data-submission/v1; shape checked by t2_data_submission_check.py
The run_once lane was documented ("submit receipt.json alone") but not checkable, so a
conforming run_once submission failed the layout rule. That is what made this file
necessary; see docs/PROTOCOL-run_once-2026-12-12.md for the report.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

FORBIDDEN = ("sorry", "axiom", "admit")
RUNTIME_KEYS = ("pinned_command", "pinned_environment", "exit_code", "stdout")
CORE_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
AX_DEP_RE = re.compile(r"^\s*'([^']+)'\s+depends on axioms:\s*\[([^\]]*)\]\s*$")
AX_NONE_RE = re.compile(r"^\s*'([^']+)'\s+does not depend on any axioms\s*$")
T2_DATA_SCHEMA = "aml-t2-data-submission/v1"


def err(path, msg):
    print("::error file=%s::%s" % (path, msg))


def load_json(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f), None
    except Exception as e:  # noqa: BLE001 - report, never raise
        return None, "%s" % e


def scan_tokens(path):
    """Token scan that sees through line endings and comments.

    The workflow used grep with a word-boundary regex. On CRLF content the trailing
    \\r is not a word character, so the pattern still matched; but a token at the very
    start of a line whose file begins with a BOM did not. Splitting on non-identifier
    characters is both simpler and stricter.
    """
    hits = []
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for n, line in enumerate(f, 1):
            for tok in FORBIDDEN:
                if re.search(r"(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])" % tok, line):
                    hits.append((n, tok, line.rstrip("\r\n")[:120]))
    return hits


def check_lean(d, rel, origin):
    ok = True
    for key in ("statement_sha256", "lean_target_sha256"):
        if not origin.get(key):
            err(os.path.join(d, "origin.json"), "lean lane needs %s" % key)
            ok = False
    return ok


def check_lean_axioms(d):
    """LEAN-CLAIM-KEY v3: every S2 proof needs a parseable core-only axioms.txt."""
    p = os.path.join(d, "axioms.txt")
    if not os.path.isfile(p):
        err(p, "S2 proof needs axioms.txt with the #print axioms output (LEAN-CLAIM-KEY v3)")
        return False
    hits = []
    with open(p, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.rstrip("\r\n")
            m = AX_DEP_RE.match(line)
            if m:
                hits.append([x.strip() for x in m.group(2).split(",") if x.strip()])
                continue
            m = AX_NONE_RE.match(line)
            if m:
                hits.append([])
    if len(hits) != 1:
        err(p, "axioms.txt must contain exactly one #print axioms line, found %d" % len(hits))
        return False
    extra = set(hits[0]) - CORE_AXIOMS
    if extra:
        err(p, "axioms.txt names axioms outside the Lean core three: %s"
            % ", ".join(sorted(extra)))
        return False
    return True


def check_run_once(d, rel, origin, receipt):
    ok = True
    for key in RUNTIME_KEYS:
        if key not in receipt:
            err(os.path.join(d, "receipt.json"), "run_once receipt needs '%s' (card: must_include)" % key)
            ok = False
    code = receipt.get("exit_code")
    if not isinstance(code, int):
        err(os.path.join(d, "receipt.json"), "exit_code must be an int, got %r" % (code,))
        ok = False
    elif code != 0:
        # A non-zero receipt is a legitimate submission of a failed run, but it cannot
        # close anything, so it must say so rather than look like a success.
        if receipt.get("outcome") != "failed":
            err(os.path.join(d, "receipt.json"),
                "exit_code=%d but outcome is not 'failed'; a failing run must be labelled" % code)
            ok = False
    if not str(receipt.get("stdout") or "").strip():
        err(os.path.join(d, "receipt.json"), "stdout is empty; there is nothing to read")
        ok = False
    if origin.get("origin_kind") != "run_once":
        err(os.path.join(d, "origin.json"), "run_once lane needs origin_kind='run_once', got %r"
            % (origin.get("origin_kind"),))
        ok = False
    if not origin.get("corpus_anchor") and not origin.get("manifest_sha256"):
        err(os.path.join(d, "origin.json"),
            "run_once lane needs an anchor (corpus_anchor and/or manifest_sha256); "
            "without one the board cannot tell which bytes this receipt is about")
        ok = False
    return ok


def check_t2_data(d, rel):
    """T2 data lane: manifest-only directory under submissions/t2/."""
    ok = True
    p = os.path.join(d, "manifest.json")
    doc, e = load_json(p)
    if doc is None:
        err(p, "t2 data lane needs parseable manifest.json (%s)" % (e or "absent"))
        ok = False
    elif not isinstance(doc, dict) or doc.get("schema") != T2_DATA_SCHEMA:
        err(p, "t2 data manifest schema must be %s" % T2_DATA_SCHEMA)
        ok = False
    if not rel.startswith("t2/"):
        err(d, "manifest.json channel belongs under submissions/t2/<row>/<slot>/")
        ok = False
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".", help="repository root (default: .)")
    ap.add_argument("--poison", action="store_true", help="run method-lane poison fixtures")
    a = ap.parse_args()
    if a.poison:
        return poison()
    base = os.path.join(os.path.abspath(a.root), "submissions")
    if not os.path.isdir(base):
        print("::error::no submissions/ directory at %s" % base)
        return 1

    dirs = []
    for cur, subs, files in os.walk(base):
        if os.path.abspath(cur) == os.path.abspath(base):
            continue
        if files:
            dirs.append(os.path.relpath(cur, base).replace(os.sep, "/"))
    dirs.sort()

    if not dirs:
        print("no submission directories; nothing to check")
        return 0

    failures = 0
    for rel in dirs:
        d = os.path.join(base, rel.replace("/", os.sep))
        lean = [f for f in sorted(os.listdir(d)) if f.endswith(".lean")]
        has_receipt = os.path.isfile(os.path.join(d, "receipt.json"))
        has_method = os.path.isfile(os.path.join(d, "METHOD.md"))
        has_manifest = os.path.isfile(os.path.join(d, "manifest.json"))
        origin_path = os.path.join(d, "origin.json")
        manifest_only_t2 = (rel.startswith("t2/") and has_manifest
                            and not lean and not has_receipt and not has_method)

        print("-- %s (lean=%d receipt=%s method=%s%st2_data=%s)" % (
            rel, len(lean), has_receipt, has_method,
            " " if has_manifest else " ", "True" if manifest_only_t2 else "False"))

        if manifest_only_t2:
            if not check_t2_data(d, rel):
                failures += 1
            if os.path.isfile(origin_path):
                origin, e = load_json(origin_path)
                if origin is None:
                    err(origin_path, "unreadable origin.json (%s)" % e)
                    failures += 1
                elif origin.get("task_id") != rel:
                    err(origin_path, "task_id %r does not match the directory path %r"
                        % (origin.get("task_id"), rel))
                    failures += 1
            continue

        if not lean and not has_receipt and not has_method:
            err(d, "neither a .lean file, receipt.json, METHOD.md nor a t2 manifest.json — "
                  "nothing to judge")
            failures += 1
            continue

        origin, e = load_json(origin_path)
        if origin is None:
            err(origin_path, "missing or unreadable origin.json (%s) — the board cannot match "
                             "this submission to a claim" % (e or "absent"))
            failures += 1
            continue
        if origin.get("task_id") != rel:
            err(origin_path, "task_id %r does not match the directory path %r"
                % (origin.get("task_id"), rel))
            failures += 1

        if os.path.isfile(os.path.join(d, "Proof.lean")) and not os.path.isfile(
                os.path.join(d, "Statement.lean")):
            err(d, "Proof.lean without Statement.lean — the proof has no target of its own")
            failures += 1

        ok = True
        for f in lean:
            p = os.path.join(d, f)
            for n, tok, line in scan_tokens(p):
                err(p, "line %d contains '%s' — a submission with %s is not a certificate: %s"
                    % (n, tok, tok, line))
                ok = False
        if not ok:
            failures += 1

        # Method receipts (S1-only): no .lean and no receipt.json; judge.json must record
        # that only the pinned command's stdout hash was verified; closure_allowed must be false.
        if has_method and not lean and not has_receipt:
            judge, e = load_json(os.path.join(d, "judge.json"))
            if judge is None:
                err(os.path.join(d, "judge.json"), "method lane needs judge.json (%s)" % (e or "absent"))
                failures += 1
            elif judge.get("state") != "METHOD_RECORDED" or judge.get("closure_allowed") is not False:
                err(os.path.join(d, "judge.json"),
                    "method judge must have state=METHOD_RECORDED and closure_allowed=false")
                failures += 1
            continue

        if lean:
            if not check_lean(d, rel, origin):
                failures += 1
            if os.path.isfile(os.path.join(d, "Proof.lean")) and not check_lean_axioms(d):
                failures += 1
        else:
            receipt, e = load_json(os.path.join(d, "receipt.json"))
            if receipt is None:
                err(os.path.join(d, "receipt.json"), "not valid JSON (%s)" % e)
                failures += 1
                continue
            if not check_run_once(d, rel, origin, receipt):
                failures += 1

    print("")
    if failures:
        print("RESULT: %d submission director%s failed" % (failures, "y" if failures == 1 else "ies"))
        return 1
    print("RESULT: %d submission director%s well formed" % (len(dirs), "y" if len(dirs) == 1 else "ies"))
    return 0


def poison():
    """Method-lane layout poison fixtures (missing origin.json, task_id mismatch)."""
    ok = True

    def run_case(label, expect_pass, *, with_origin=True, task_id="ROW-TEST/method-good", with_judge=True):
        nonlocal ok
        td = tempfile.mkdtemp(prefix="check-submission-poison-")
        try:
            d = os.path.join(td, "submissions", "ROW-TEST", "method-good")
            os.makedirs(d)
            with open(os.path.join(d, "METHOD.md"), "w", encoding="utf-8", newline="\n") as f:
                f.write("# fixture\n")
            if with_origin:
                with open(os.path.join(d, "origin.json"), "w", encoding="utf-8", newline="\n") as f:
                    json.dump({"origin_kind": "method_receipt", "task_id": task_id}, f)
                    f.write("\n")
            if with_judge:
                with open(os.path.join(d, "judge.json"), "w", encoding="utf-8", newline="\n") as f:
                    json.dump({"state": "METHOD_RECORDED", "closure_allowed": False}, f)
                    f.write("\n")
            p = subprocess.run([sys.executable, os.path.abspath(__file__), "--root", td],
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            passed = (p.returncode == 0) == expect_pass
            ok = ok and passed
            print("%s  %-44s rc=%d" % ("PASS" if passed else "FAIL", label, p.returncode))
        finally:
            shutil.rmtree(td, ignore_errors=True)

    run_case("positive control: valid method lane", True)
    run_case("poison: missing origin.json", False, with_origin=False)
    run_case("poison: task_id mismatch", False, task_id="ROW-OTHER/method-good")
    run_case("poison: missing judge.json", False, with_judge=False)

    def run_t2_case(label, expect_pass, *, schema=T2_DATA_SCHEMA, with_origin=False, task_id="t2/ROW-TEST/T1-recompute"):
        nonlocal ok
        td = tempfile.mkdtemp(prefix="check-submission-poison-")
        try:
            d = os.path.join(td, "submissions", "t2", "ROW-TEST", "T1-recompute")
            os.makedirs(d)
            with open(os.path.join(d, "manifest.json"), "w", encoding="utf-8", newline="\n") as f:
                json.dump({"schema": schema, "author": {"github_account": "tester"}}, f)
                f.write("\n")
            if with_origin:
                with open(os.path.join(d, "origin.json"), "w", encoding="utf-8", newline="\n") as f:
                    json.dump({"task_id": task_id}, f)
                    f.write("\n")
            p = subprocess.run([sys.executable, os.path.abspath(__file__), "--root", td],
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            passed = (p.returncode == 0) == expect_pass
            ok = ok and passed
            print("%s  %-44s rc=%d" % ("PASS" if passed else "FAIL", label, p.returncode))
        finally:
            shutil.rmtree(td, ignore_errors=True)

    run_t2_case("positive control: manifest-only t2 data lane", True)
    run_t2_case("positive control: t2 data with matching origin", True, with_origin=True)
    run_t2_case("poison: t2 manifest wrong schema", False, schema="wrong/v1")
    run_t2_case("poison: t2 origin task_id mismatch", False, with_origin=True, task_id="t2/ROW-OTHER/T1-recompute")
    print("METHOD-POISON", "OK" if ok else "BROKEN")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
