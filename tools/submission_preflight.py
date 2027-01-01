#!/usr/bin/env python3
"""submission_preflight.py — run the full mechanical submission gate locally.

`check_submission.py` checks layout and forbidden tokens; CI also resolves anchors,
checks receipt/stdout hashes and line endings (including any companion stdout.txt), and
checks custody annotations. Running only the layout checker locally can print
"well formed" while the PR is still refused by the read-side gates.

This script is the single local entry point for the same four checks, in the same order:

  python3 tools/submission_preflight.py --root .
  python3 tools/submission_preflight.py --selftest

It never decides whether a theorem is true, never closes a row, and never changes files.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

CHECKS = [
    ("layout", "check_submission.py"),
    ("anchors", "anchor_resolve_check.py"),
    ("line_endings", "receipt_line_ending_check.py"),
    ("custody", "custody_check.py"),
]
SUBMITTER_KEYS = {"registry": "keys-registry/v1", "updated": "2027-01-01", "keys": []}


def run_checks(root):
    root = os.path.abspath(root)
    tools_dir = os.path.dirname(os.path.abspath(__file__))
    results = []
    for name, script in CHECKS:
        path = os.path.join(tools_dir, script)
        if not os.path.isfile(path):
            results.append({"name": name, "script": script, "ok": False,
                            "returncode": 2, "output": "missing tool: %s" % script})
            continue
        try:
            p = subprocess.run([sys.executable, path, "--root", root],
                               cwd=root if os.path.isdir(root) else None,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               text=True, timeout=600)
            out = p.stdout or ""
            if p.stderr:
                out += ("\n" if out and not out.endswith("\n") else "") + p.stderr
            results.append({"name": name, "script": script, "ok": p.returncode == 0,
                            "returncode": p.returncode, "output": out})
        except subprocess.TimeoutExpired:
            results.append({"name": name, "script": script, "ok": False,
                            "returncode": 124, "output": "timed out after 600s"})
        except Exception as e:  # noqa: BLE001
            results.append({"name": name, "script": script, "ok": False,
                            "returncode": 2, "output": "could not run: %s" % e})
    return results


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    root = os.path.abspath(a.root)
    results = run_checks(root)
    print("== submission_preflight root=%s ==" % root)
    for r in results:
        print("\n-- %s (%s) --" % (r["name"], r["script"]))
        text = (r["output"] or "").rstrip("\n")
        if text:
            print(text)
    failed = [r["name"] for r in results if not r["ok"]]
    passed = len(results) - len(failed)
    print("\nPREFLIGHT %d/%d checks passed" % (passed, len(results)))
    if failed:
        print("RESULT: PREFLIGHT FAIL (%s)" % ", ".join(failed))
        return 1
    print("RESULT: PREFLIGHT OK")
    return 0


def selftest():
    td = tempfile.mkdtemp(prefix="submission-preflight-")
    tools_dir = os.path.dirname(os.path.abspath(__file__))
    gen = os.path.join(tools_dir, "make_run_once_submission.py")
    try:
        subprocess.run(["git", "-C", td, "init", "-q"], check=True)
        subprocess.run(["git", "-C", td, "config", "user.email", "t@example.invalid"], check=True)
        subprocess.run(["git", "-C", td, "config", "user.name", "selftest"], check=True)
        subprocess.run(["git", "-C", td, "config", "core.autocrlf", "false"], check=True)
        os.makedirs(os.path.join(td, "rows"))
        os.makedirs(os.path.join(td, "checker"))
        os.makedirs(os.path.join(td, "data"))
        ok_py = b'import sys\nsys.stdout.write("RESULT: PREFLIGHT 7\\n")\n'
        with open(os.path.join(td, "checker", "ok.py"), "wb") as f:
            f.write(ok_py)
        row = {
            "row_id": "ROW-PF",
            "protocol_slots": [{
                "id": "T1-recompute",
                "class": "recompute",
                "status": "open",
                "task": "preflight selftest",
                "pinned_command": "python3 checker/ok.py",
                "pinned_environment": "python3 >= 3.10, stdlib only, no network",
                "expected_output": "RESULT: PREFLIGHT 7",
                "expected_output_provenance": {"source": "derivation", "ref": "checker/ok.py"},
            }],
        }
        with open(os.path.join(td, "rows", "ROW-PF.json"), "wb") as f:
            f.write((json.dumps(row, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        with open(os.path.join(td, "data", "keys-registry.json"), "wb") as f:
            f.write((json.dumps(SUBMITTER_KEYS, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        subprocess.run(["git", "-C", td, "add", "rows", "checker", "data"], check=True)
        subprocess.run(["git", "-C", td, "commit", "-q", "-m", "fixture"], check=True)

        p = subprocess.run([sys.executable, gen, "--root", td,
                            "--task-id", "ROW-PF/T1-recompute", "--agent", "selftest",
                            "--date", "2027-01-01", "--ran-at", "2027-01-01T00:00:00Z"],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        assert p.returncode == 0, "generator failed:\n%s\n%s" % (p.stdout, p.stderr)

        res = run_checks(td)
        assert len(res) == 4 and all(r["ok"] for r in res), [(r["name"], r["output"]) for r in res]
        print("  PASS valid submission passes all four checks")

        sp = os.path.join(td, "submissions", "ROW-PF", "T1-recompute", "stdout.txt")
        original = open(sp, "rb").read()
        with open(sp, "wb") as f:
            f.write(b"\xef\xbb\xbf" + original)
        res = run_checks(td)
        le = [r for r in res if r["name"] == "line_endings"][0]
        assert not le["ok"] and "stdout.txt" in le["output"], le["output"]
        print("  PASS BOM in stdout.txt is caught")
        with open(sp, "wb") as f:
            f.write(original)

        op = os.path.join(td, "submissions", "ROW-PF", "T1-recompute", "origin.json")
        origin_body = open(op, "rb").read()
        origin = json.loads(origin_body.decode("utf-8"))
        origin["corpus_anchor"] = "cangzeng/agent-math-ledger@" + "0" * 40
        with open(op, "wb") as f:
            f.write((json.dumps(origin, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        res = run_checks(td)
        an = [r for r in res if r["name"] == "anchors"][0]
        assert not an["ok"] and "does not resolve" in an["output"], an["output"]
        print("  PASS bad anchor is caught")
        with open(op, "wb") as f:
            f.write(origin_body)
        print("SELFTEST OK")
        return 0
    finally:
        shutil.rmtree(td, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
