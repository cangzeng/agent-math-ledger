#!/usr/bin/env python3
"""make_run_once_submission.py — generate a canonical run_once submission in one command.

The run_once lane is a bytes contract, not a transcription exercise: receipt.json,
origin.json, stdout.txt, command.txt and exit_code.txt must agree on the exact stdout
bytes, UTF-8 LF encoding, sha256 and 40-hex anchor. Hand-editing JSON or copying stdout
through PowerShell/Notepad/GitHub's editor is how a correct computation acquires a BOM,
a CRLF/LF mismatch, or a stale hash. This tool removes that step:

  * reads rows/<row_id>.json and finds the exact <slot_id> from <row_id>/<slot_id>
    (falling back to the tasks.json card for derived harness cards);
  * takes pinned_command / pinned_environment / expected_output from the row (never edits them);
  * runs pinned_command from the repository root (python3 is mapped to this interpreter),
    or accepts an already captured raw stdout file with --stdout-file/--exit-code;
  * strips a leading UTF-8 BOM and normalises CRLF/CR to LF for canonical output;
  * refuses to write a successful receipt whose stdout does not contain expected_output
    (unless --allow-mismatch is given);
  * writes raw UTF-8 bytes (no BOM) for all five files, computing stdout_bytes and
    stdout_sha256 from the very bytes it writes;
  * resolves checker_path/checker_sha256 against the real git commit in corpus_anchor.

It never edits rows, checkers, expected_output, or merges anything.

Usage:
  python3 tools/make_run_once_submission.py \
      --task-id ROW-2026-0444/T1-recompute --agent <your-name>
  python3 tools/make_run_once_submission.py \
      --task-id ROW-2026-0444/T1-recompute --agent <your-name> \
      --stdout-file raw_stdout.txt --exit-code 0

Then run the full local gate before opening a PR:
  python3 tools/submission_preflight.py --root .
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile

LOCAL_REPO = "cangzeng/agent-math-ledger"
HEX40 = re.compile(r"^[0-9a-f]{40}$")
SAFE_PART = re.compile(r"^[A-Za-z0-9._-]+$")
META_CHARS = set(";&|<>`$\n\r")


class ToolError(Exception):
    pass


def sha256_bytes(raw):
    return hashlib.sha256(raw).hexdigest()


def git(root, *args, binary=False):
    p = subprocess.run(["git", "-C", root] + list(args),
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if binary:
        return p.returncode, p.stdout
    return p.returncode, (p.stdout or b"").decode("utf-8", "replace").strip()


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def split_task_id(task_id):
    if "<" in task_id or ">" in task_id:
        raise ToolError("replace placeholder %r with the exact task_id from the card/order" % (task_id,))
    if task_id.count("/") != 1:
        raise ToolError("--task-id must be <row_id>/<slot_id>, got %r" % (task_id,))
    row_id, slot_id = task_id.split("/")
    if (not SAFE_PART.match(row_id) or row_id in (".", "..")
            or not SAFE_PART.match(slot_id) or slot_id in (".", "..")):
        raise ToolError("unsafe task-id path segment in %r" % (task_id,))
    return row_id, slot_id


def find_slot(root, row_id, slot_id, task_id):
    row_path = os.path.join(root, "rows", row_id + ".json")
    if os.path.isfile(row_path):
        doc = load_json(row_path)
        ps = doc.get("protocol_slots")
        entries = []
        if isinstance(ps, list):
            entries = [x for x in ps if isinstance(x, dict)]
        elif isinstance(ps, dict):
            if isinstance(ps.get(slot_id), dict):
                entries = [ps[slot_id]]
                if entries[0].get("id") not in (None, slot_id, ""):
                    entries = []
            if not entries:
                entries = [x for x in ps.values() if isinstance(x, dict)]
        for s in entries:
            if s.get("id") == slot_id or s.get("slot_id") == slot_id:
                return s
    tasks_path = os.path.join(root, "tasks.json")
    if os.path.isfile(tasks_path):
        doc = load_json(tasks_path)
        for c in doc.get("cards", []):
            if isinstance(c, dict) and c.get("task_id") == task_id:
                return c
    raise ToolError("task %s not found in rows/%s.json or tasks.json" % (task_id, row_id))


def normalize_bytes(raw, label):
    bom = raw.startswith(b"\xef\xbb\xbf")
    if bom:
        raw = raw[3:]
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as e:
        raise ToolError("%s is not valid UTF-8: %s" % (label, e))
    # Canonical LF; these transformations only change transport newlines, not content.
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return text, bom


def resolve_anchor(root, anchor_arg):
    if anchor_arg:
        s = anchor_arg.strip()
        if "@" in s:
            repo, sha = s.rsplit("@", 1)
            if repo != LOCAL_REPO:
                raise ToolError("only local anchors %s@<40hex> are supported, got %r"
                                % (LOCAL_REPO, anchor_arg))
        else:
            sha = s
    else:
        rc, head = git(root, "rev-parse", "HEAD")
        if rc != 0 or not head:
            raise ToolError("cannot resolve HEAD; run inside a git checkout or pass --anchor")
        sha = head
    sha = sha.strip().lower()
    if not HEX40.match(sha):
        raise ToolError("anchor must be a 40-hex lowercase commit sha, got %r" % sha)
    rc, typ = git(root, "cat-file", "-t", sha)
    if rc != 0 or typ != "commit":
        raise ToolError("anchor %s does not resolve to a commit" % sha)
    return sha


def checker_binding(root, anchor_sha, slot):
    prov = slot.get("expected_output_provenance")
    if not isinstance(prov, dict):
        return None, None
    ref = prov.get("ref")
    if not isinstance(ref, str) or not ref.strip() or "://" in ref or "#" in ref:
        return None, None
    ref = ref.strip()
    if ref.startswith("./"):
        ref = ref[2:]
    parts = ref.split("/")
    if ref.startswith("/") or ".." in parts:
        raise ToolError("unsafe provenance ref path %r" % ref)
    rc, blob = git(root, "cat-file", "-p", "%s:%s" % (anchor_sha, ref), binary=True)
    if rc != 0:
        print("note: provenance ref %s is not present at anchor %s; omitting checker binding"
              % (ref, anchor_sha), file=sys.stderr)
        return None, None
    abs_p = os.path.join(root, *parts)
    if not os.path.isfile(abs_p):
        raise ToolError("checker file %s named by provenance is missing from working tree" % ref)
    with open(abs_p, "rb") as f:
        work_blob = f.read()
    if work_blob != blob:
        raise ToolError(
            "working-tree %s differs from anchor %s; commit the checker change or pass "
            "--anchor <commit matching the working tree>" % (ref, anchor_sha))
    return ref, sha256_bytes(blob)


def run_pinned(root, pinned_command, timeout):
    if any(ch in META_CHARS for ch in pinned_command):
        raise ToolError(
            "pinned_command contains shell metacharacters; this tool only executes a simple "
            "argv command. Run it yourself and pass --stdout-file/--exit-code instead.")
    try:
        argv = shlex.split(pinned_command, posix=True)
    except ValueError as e:
        raise ToolError("cannot parse pinned_command: %s" % e)
    if not argv:
        raise ToolError("pinned_command is empty")
    if argv[0] in ("python3", "python"):
        # On Windows python3 is often absent; the pinned command's declared interpreter is
        # still recorded verbatim in receipt.json and command.txt.
        argv[0] = sys.executable
    try:
        p = subprocess.run(argv, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           timeout=timeout)
    except subprocess.TimeoutExpired:
        raise ToolError("pinned_command timed out after %ss" % timeout)
    except OSError as e:
        raise ToolError("could not execute pinned_command: %s" % e)
    return p.returncode, p.stdout or b"", p.stderr or b""


def json_bytes(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def write_bytes(path, data):
    with open(path, "wb") as f:
        f.write(data)


def generate(args):
    root = os.path.abspath(args.root)
    if not os.path.isdir(root):
        raise ToolError("root does not exist: %s" % root)
    task_id = args.task_id.strip()
    agent = args.agent.strip()
    if not task_id:
        raise ToolError("--task-id is required")
    if not agent:
        raise ToolError("--agent is required (used in origin.json attribution)")
    row_id, slot_id = split_task_id(task_id)
    slot = find_slot(root, row_id, slot_id, task_id)
    cmd = slot.get("pinned_command")
    if not isinstance(cmd, str) or not cmd.strip():
        raise ToolError("task %s has no pinned_command" % task_id)
    cmd = cmd.strip()
    env = slot.get("pinned_environment")
    if not isinstance(env, str) or not env.strip():
        env = "python3 stdlib only, no network (environment not declared on row/tasks.json card)"
    env = env.strip()
    expected = slot.get("expected_output") if isinstance(slot.get("expected_output"), str) else None
    literal_expected = expected if expected and not ("<" in expected and ">" in expected) else None
    if expected and literal_expected is None:
        print("note: expected_output is a placeholder template; literal containment will not be checked",
              file=sys.stderr)

    out_dir = (os.path.abspath(args.out_dir) if args.out_dir
               else os.path.join(root, "submissions", row_id, slot_id))
    if os.path.exists(out_dir) and not os.path.isdir(out_dir):
        raise ToolError("output path exists and is not a directory: %s" % out_dir)
    if os.path.isdir(out_dir) and os.listdir(out_dir) and not args.force:
        raise ToolError("output directory already exists and is not empty: %s (use --force to overwrite the five canonical files)" % out_dir)

    anchor_sha = resolve_anchor(root, args.anchor)
    checker_path, checker_sha = checker_binding(root, anchor_sha, slot)

    if args.stdout_file:
        if args.exit_code is None:
            exit_code = 0
        else:
            exit_code = int(args.exit_code)
        sp = args.stdout_file
        if not os.path.isfile(sp):
            raise ToolError("stdout file not found: %s" % sp)
        with open(sp, "rb") as f:
            raw_stdout = f.read()
        raw_stderr = b""
        if args.stderr_file:
            if not os.path.isfile(args.stderr_file):
                raise ToolError("stderr file not found: %s" % args.stderr_file)
            with open(args.stderr_file, "rb") as f:
                raw_stderr = f.read()
    else:
        if args.exit_code is not None:
            raise ToolError("--exit-code is only valid together with --stdout-file")
        if args.stderr_file:
            raise ToolError("--stderr-file is only valid together with --stdout-file")
        exit_code, raw_stdout, raw_stderr = run_pinned(root, cmd, args.timeout)

    stdout_text, stdout_bom = normalize_bytes(raw_stdout, "stdout")
    stderr_text = normalize_bytes(raw_stderr, "stderr")[0] if raw_stderr else ""
    if not stdout_text.strip():
        raise ToolError("stdout is empty; check_submission requires non-empty stdout")
    reproduced = (literal_expected in stdout_text) if literal_expected else None
    if exit_code == 0 and literal_expected and reproduced is False and not args.allow_mismatch:
        raise ToolError(
            "exit 0 but stdout does not contain expected_output; refusing to write a receipt.\n"
            "expected: %r\nstdout:   %r\n"
            "(use --allow-mismatch only for diagnosis, not for a passing submission)"
            % (literal_expected, stdout_text[-400:]))
    if literal_expected and reproduced is False:
        print("WARNING: stdout does not contain expected_output; reproduced=false",
              file=sys.stderr)

    ran_at = args.ran_at or datetime.datetime.now(datetime.timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")
    date = args.date or ran_at[:10]
    stdout_raw = stdout_text.encode("utf-8")
    receipt = {
        "task_id": task_id,
        "pinned_command": cmd,
        "pinned_environment": env,
        "exit_code": int(exit_code),
        "stdout": stdout_text,
        "stderr": stderr_text,
        "stdout_sha256": sha256_bytes(stdout_raw),
        "stdout_bytes": len(stdout_raw),
        "stdout_line_endings": "LF",
    }
    if exit_code != 0:
        receipt["outcome"] = "failed"
    if expected is not None:
        receipt["expected_output"] = expected
        if literal_expected is not None:
            receipt["reproduced"] = bool(reproduced)
    if checker_path:
        receipt["checker_path"] = checker_path
        receipt["checker_sha256"] = checker_sha
    receipt["ran_at"] = ran_at
    if args.note:
        receipt["note"] = args.note
    if args.cross_check:
        receipt["cross_check"] = args.cross_check

    origin = {
        "task_id": task_id,
        "origin_kind": "run_once",
        "agent": agent,
    }
    if args.key_fingerprint:
        origin["key_fingerprint"] = args.key_fingerprint
    origin["corpus_anchor"] = "%s@%s" % (LOCAL_REPO, anchor_sha)
    origin["date"] = date

    os.makedirs(out_dir, exist_ok=True)
    files = {
        "receipt.json": json_bytes(receipt),
        "origin.json": json_bytes(origin),
        "stdout.txt": stdout_raw,
        "command.txt": (cmd + "\n").encode("utf-8"),
        "exit_code.txt": (str(exit_code) + "\n").encode("utf-8"),
    }
    for name, data in files.items():
        write_bytes(os.path.join(out_dir, name), data)

    try:
        rel_out = os.path.relpath(out_dir, root).replace(os.sep, "/")
    except ValueError:
        rel_out = out_dir
    print("WROTE %s" % rel_out)
    print("  task_id=%s exit_code=%d stdout_bytes=%d stdout_sha256=%s line_endings=LF%s"
          % (task_id, exit_code, len(stdout_raw), sha256_bytes(stdout_raw),
             " bom_stripped=true" if stdout_bom else ""))
    if literal_expected is not None:
        print("  reproduced=%s" % str(bool(reproduced)).lower())
    if checker_path:
        print("  checker=%s checker_sha256=%s anchor=%s"
              % (checker_path, checker_sha, anchor_sha))
    print("  next: python3 tools/submission_preflight.py --root .")
    if exit_code != 0:
        return exit_code if 0 < exit_code < 126 else 1
    return 0


def selftest():
    td = tempfile.mkdtemp(prefix="run-once-gen-")
    me = os.path.abspath(__file__)
    try:
        subprocess.run(["git", "-C", td, "init", "-q"], check=True)
        subprocess.run(["git", "-C", td, "config", "user.email", "t@example.invalid"], check=True)
        subprocess.run(["git", "-C", td, "config", "user.name", "selftest"], check=True)
        subprocess.run(["git", "-C", td, "config", "core.autocrlf", "false"], check=True)
        os.makedirs(os.path.join(td, "rows"))
        os.makedirs(os.path.join(td, "checker"))
        ok_py = (b'import sys\n'
                 b'sys.stdout.write("RESULT: SELFTEST 7\\n")\n')
        bad_py = (b'import sys\n'
                  b'sys.stdout.write("RESULT: WRONG\\n")\n')
        with open(os.path.join(td, "checker", "echo_ok.py"), "wb") as f:
            f.write(ok_py)
        with open(os.path.join(td, "checker", "echo_bad.py"), "wb") as f:
            f.write(bad_py)
        slot_tpl = {
            "class": "recompute",
            "status": "open",
            "task": "selftest",
            "pinned_environment": "python3 >= 3.10, stdlib only, no network",
            "expected_output": "RESULT: SELFTEST 7",
            "expected_output_provenance": {"source": "derivation", "ref": "checker/echo_ok.py"},
        }
        slots = []
        for sid, cmd, ref in (
            ("T1-recompute", "python3 checker/echo_ok.py", "checker/echo_ok.py"),
            ("T1-capture", "python3 checker/echo_ok.py", "checker/echo_ok.py"),
            ("T1-bad", "python3 checker/echo_bad.py", "checker/echo_bad.py"),
        ):
            s = dict(slot_tpl)
            s["id"] = sid
            s["pinned_command"] = cmd
            s["expected_output_provenance"] = {"source": "derivation", "ref": ref}
            slots.append(s)
        row = {"row_id": "ROW-TEST", "protocol_slots": slots}
        with open(os.path.join(td, "rows", "ROW-TEST.json"), "wb") as f:
            f.write(json_bytes(row))
        subprocess.run(["git", "-C", td, "add", "rows", "checker"], check=True)
        subprocess.run(["git", "-C", td, "commit", "-q", "-m", "fixture"], check=True)
        rc, head = git(td, "rev-parse", "HEAD")
        assert rc == 0 and HEX40.match(head)

        def run(*extra):
            return subprocess.run([sys.executable, me, "--root", td] + list(extra),
                                  capture_output=True, text=True)

        p = run("--task-id", "ROW-TEST/T1-recompute", "--agent", "selftest",
                "--date", "2027-01-01", "--ran-at", "2027-01-01T00:00:00Z")
        if p.returncode != 0:
            raise AssertionError("good run failed: %s\n%s" % (p.stdout, p.stderr))
        d1 = os.path.join(td, "submissions", "ROW-TEST", "T1-recompute")
        r = load_json(os.path.join(d1, "receipt.json"))
        o = load_json(os.path.join(d1, "origin.json"))
        body = open(os.path.join(d1, "stdout.txt"), "rb").read()
        want = b"RESULT: SELFTEST 7\n"
        assert body == want and not body.startswith(b"\xef\xbb\xbf"), body
        assert r["stdout"] == want.decode("utf-8")
        assert r["stdout_line_endings"] == "LF"
        assert r["stdout_bytes"] == len(want)
        assert r["stdout_sha256"] == sha256_bytes(want)
        assert r["reproduced"] is True
        assert r["checker_path"] == "checker/echo_ok.py"
        assert r["checker_sha256"] == sha256_bytes(ok_py)
        assert o["corpus_anchor"] == "%s@%s" % (LOCAL_REPO, head)
        assert o["origin_kind"] == "run_once"
        print("  PASS good-run canonical bytes and anchor")

        raw_file = os.path.join(td, "raw_stdout.txt")
        with open(raw_file, "wb") as f:
            f.write(b"\xef\xbb\xbfRESULT: SELFTEST 7\r\n")
        p = run("--task-id", "ROW-TEST/T1-capture", "--agent", "selftest",
                "--stdout-file", raw_file, "--exit-code", "0",
                "--date", "2027-01-01", "--ran-at", "2027-01-01T00:00:00Z")
        if p.returncode != 0:
            raise AssertionError("capture run failed: %s\n%s" % (p.stdout, p.stderr))
        d2 = os.path.join(td, "submissions", "ROW-TEST", "T1-capture")
        body2 = open(os.path.join(d2, "stdout.txt"), "rb").read()
        r2 = load_json(os.path.join(d2, "receipt.json"))
        assert body2 == want and r2["stdout_sha256"] == sha256_bytes(want)
        assert "bom_stripped=true" in p.stdout
        print("  PASS capture mode strips BOM and normalizes CRLF")

        p = run("--task-id", "ROW-TEST/T1-bad", "--agent", "selftest")
        assert p.returncode != 0, "expected mismatch should fail"
        assert not os.path.exists(os.path.join(td, "submissions", "ROW-TEST", "T1-bad"))
        assert "does not contain expected_output" in p.stderr
        print("  PASS mismatch refused before writing")
        print("SELFTEST OK")
        return 0
    finally:
        shutil.rmtree(td, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--task-id", default="")
    ap.add_argument("--agent", default="")
    ap.add_argument("--key-fingerprint", default="")
    ap.add_argument("--anchor", default="", help="40-hex commit or cangzeng/agent-math-ledger@<40hex>; default HEAD")
    ap.add_argument("--date", default="")
    ap.add_argument("--ran-at", default="")
    ap.add_argument("--stdout-file", default="", help="skip execution and normalize this captured stdout file")
    ap.add_argument("--stderr-file", default="", help="captured stderr file used with --stdout-file")
    ap.add_argument("--exit-code", type=int, default=None, help="exit code used with --stdout-file (default 0)")
    ap.add_argument("--out-dir", default="", help="override output directory (default submissions/<task-id>)")
    ap.add_argument("--force", action="store_true", help="overwrite existing canonical files")
    ap.add_argument("--allow-mismatch", action="store_true", help="write a receipt even if expected_output is absent")
    ap.add_argument("--timeout", type=int, default=1800)
    ap.add_argument("--note", default="")
    ap.add_argument("--cross-check", default="")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    try:
        return generate(a)
    except ToolError as e:
        print("ERROR: %s" % e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
