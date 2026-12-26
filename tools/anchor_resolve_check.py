#!/usr/bin/env python3
"""anchor_resolve_check.py — push-time resolution for local ledger anchors.

For every submissions/**/origin.json carrying a local anchor of the form
`cangzeng/agent-math-ledger@<hex>`, verify that the commit exists and is a commit,
and that a receipt's pinned checker_path/checker_sha256 pair matches the blob at that
commit.  External-repository anchors are out of scope (no local git lookup).

Legacy exceptions are explicit and emitted as warnings:
  * ROW-2026-0245/A1-artifact carries a 12-hex anchor from before the 40-hex rule.
  * two historical receipts pin a checker_path that was added after their anchor commit.

Run: python3 tools/anchor_resolve_check.py [--root .] [--selftest]
"""
import argparse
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
ANCHOR = re.compile(r"^([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)@([0-9A-Za-z]+)$")
LEGACY_SHORT_OK = {"ROW-2026-0245/A1-artifact"}
LEGACY_PATH_ABSENT_OK = {
    ("ROW-2026-0245/A1-artifact", "58b5766ed8f3", "checker/enumerate_coalitions_0245.py"),
    ("ROW-2026-0347/A1-artifact", "759c339bfa4810d90e504bdb8d6ae517a164c1a7",
     "submissions/ROW-2026-0347/A1-artifact/crown_family.py"),
}


def git(root, *args, binary=False):
    p = subprocess.run(["git", "-C", root] + list(args),
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if binary:
        return p.returncode, p.stdout
    return p.returncode, p.stdout.decode("utf-8", "replace").strip()


def commit_ok(root, sha):
    rc, typ = git(root, "cat-file", "-t", sha)
    return rc == 0 and typ == "commit"


def resolve_short(root, sha):
    rc, out = git(root, "rev-parse", "--verify", sha + "^{commit}")
    return out if rc == 0 and HEX40.match(out) else None


def checker_pair(origin, receipt):
    if isinstance(receipt, dict) and receipt.get("checker_path") and receipt.get("checker_sha256"):
        return receipt["checker_path"], str(receipt["checker_sha256"]).lower()
    if isinstance(origin, dict) and origin.get("checker_path") and origin.get("checker_sha256"):
        return origin["checker_path"], str(origin["checker_sha256"]).lower()
    if isinstance(receipt, dict) and receipt.get("checker_sha256") and receipt.get("pinned_command"):
        try:
            toks = shlex.split(str(receipt["pinned_command"]))
        except ValueError:
            toks = []
        cand = sorted({t for t in toks if t.endswith(".py") and ("/" in t)})
        if len(cand) == 1:
            return cand[0], str(receipt["checker_sha256"]).lower()
    return None, None


def validate(root):
    base = os.path.join(root, "submissions")
    errors, warnings, checked, external = [], [], 0, 0
    if not os.path.isdir(base):
        return {"errors": ["no submissions/ directory"], "warnings": warnings,
                "checked": 0, "external": 0}
    for cur, dirs, files in os.walk(base):
        if "origin.json" not in files:
            continue
        rel = os.path.relpath(cur, base).replace(os.sep, "/")
        try:
            with open(os.path.join(cur, "origin.json"), encoding="utf-8") as f:
                origin = json.load(f)
        except Exception as e:  # noqa: BLE001
            errors.append("%s: unreadable origin.json: %s" % (rel, e))
            continue
        anchor = origin.get("corpus_anchor")
        if not anchor:
            continue
        m = ANCHOR.match(str(anchor))
        if not m:
            if str(anchor).startswith(LOCAL_REPO + "@"):
                errors.append("%s: malformed local anchor %r" % (rel, anchor))
            continue
        repo, sha = m.group(1), m.group(2)
        if repo != LOCAL_REPO:
            external += 1
            continue
        checked += 1
        raw_sha = sha
        if HEX40.match(sha):
            if not commit_ok(root, sha):
                errors.append("%s: anchor commit %s does not resolve to a commit" % (rel, sha))
                continue
        elif rel in LEGACY_SHORT_OK and 7 <= len(sha) < 40 and re.match(r"^[0-9a-f]+$", sha):
            full = resolve_short(root, sha)
            if not full:
                errors.append("%s: legacy short anchor %s does not resolve to a commit" % (rel, sha))
                continue
            warnings.append("%s: legacy short anchor %s resolves to %s" % (rel, sha, full))
            sha = full
        else:
            errors.append("%s: anchor sha must be 40 lowercase hex, got %r" % (rel, sha))
            continue
        receipt = None
        rp = os.path.join(cur, "receipt.json")
        if os.path.isfile(rp):
            try:
                with open(rp, encoding="utf-8") as f:
                    receipt = json.load(f)
            except Exception as e:  # noqa: BLE001
                errors.append("%s: unreadable receipt.json: %s" % (rel, e))
        path, want = checker_pair(origin, receipt)
        if not path:
            continue
        if path.startswith("./"):
            path = path[2:]
        rc, blob = git(root, "cat-file", "-p", "%s:%s" % (sha, path), binary=True)
        if rc != 0:
            if (rel, raw_sha, path) in LEGACY_PATH_ABSENT_OK:
                warnings.append("%s: legacy checker_path %s is absent at anchor %s; skipped"
                                % (rel, path, raw_sha))
                continue
            errors.append("%s: checker_path %s not present at anchor commit %s" % (rel, path, sha))
            continue
        got = hashlib.sha256(blob).hexdigest()
        if got != want:
            errors.append("%s: checker_sha256 mismatch for %s at %s (want %s, got %s)"
                          % (rel, path, sha, want, got))
    return {"errors": errors, "warnings": warnings, "checked": checked, "external": external}


def selftest():
    td = tempfile.mkdtemp(prefix="anchor-check-")
    try:
        subprocess.run(["git", "-C", td, "init", "-q"], check=True)
        subprocess.run(["git", "-C", td, "config", "user.email", "t@example.invalid"], check=True)
        subprocess.run(["git", "-C", td, "config", "user.name", "test"], check=True)
        os.makedirs(os.path.join(td, "checker"))
        with open(os.path.join(td, "checker", "c.py"), "wb") as f:
            f.write(b"print('ok')\n")
        subprocess.run(["git", "-C", td, "add", "checker/c.py"], check=True)
        subprocess.run(["git", "-C", td, "commit", "-q", "-m", "a"], check=True)
        rc, sha = git(td, "rev-parse", "HEAD")
        good = hashlib.sha256(b"print('ok')\n").hexdigest()
        cases = []
        def add_case(name, anchor, receipt, want_error):
            d = os.path.join(td, "submissions", name)
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, "origin.json"), "w", encoding="utf-8") as f:
                json.dump({"corpus_anchor": anchor}, f)
            if receipt is not None:
                with open(os.path.join(d, "receipt.json"), "w", encoding="utf-8") as f:
                    json.dump(receipt, f)
            cases.append((name, want_error))
        add_case("good", LOCAL_REPO + "@" + sha,
                 {"checker_path": "checker/c.py", "checker_sha256": good}, False)
        add_case("external", "other/repo@" + sha, None, False)
        add_case("bad-hex", LOCAL_REPO + "@" + "0" * 40, None, True)
        add_case("short-nonlegacy", LOCAL_REPO + "@" + sha[:12], None, True)
        add_case("path-mismatch", LOCAL_REPO + "@" + sha,
                 {"checker_path": "checker/c.py", "checker_sha256": "0" * 64}, True)
        add_case("path-absent", LOCAL_REPO + "@" + sha,
                 {"checker_path": "checker/missing.py", "checker_sha256": good}, True)
        ok = True
        for name, want_error in cases:
            one = tempfile.mkdtemp(prefix="anchor-one-")
            try:
                subprocess.run(["git", "-C", one, "clone", "-q", td, "."], check=True)
                shutil.copytree(os.path.join(td, "submissions", name),
                                os.path.join(one, "submissions", name))
                got = bool(validate(one)["errors"])
                good_case = got == want_error
                ok = ok and good_case
                print("  %s %s" % ("PASS" if good_case else "FAIL", name))
            finally:
                shutil.rmtree(one, ignore_errors=True)
        print("SELFTEST %s" % ("OK" if ok else "FAIL"))
        return 0 if ok else 1
    finally:
        shutil.rmtree(td, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    res = validate(a.root)
    for w in res["warnings"]:
        print("WARN " + w)
    for e in res["errors"]:
        print("::error::" + e)
    print("anchors local=%d external=%d warnings=%d errors=%d"
          % (res["checked"], res["external"], len(res["warnings"]), len(res["errors"])))
    print("RESULT: %s" % ("FAIL" if res["errors"] else "ANCHORS RESOLVED"))
    return 1 if res["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())