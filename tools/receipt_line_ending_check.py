#!/usr/bin/env python3
"""receipt_line_ending_check.py — make stdout hash / line-ending declarations agree.

For receipts with stdout_sha256:
  * stdout_sha256 must equal sha256(stdout.encode('utf-8')) as stored;
  * stdout_line_endings must be LF or CRLF and must match the actual line endings;
  * stdout_bytes, when present, must equal the byte length of stdout;
  * if a companion stdout.txt exists, its raw bytes must equal receipt.stdout's UTF-8
    bytes (a leading BOM or changed newline in the file is an error, not a variant);
  * the LF-normalised hash is printed for cross-environment comparison.

Historical receipts that predate the declaration rule are listed in LEGACY_UNDECLARED:
for them the hash is still checked by raw-or-LF match, but a missing declaration is a
warning.  Every other receipt must declare stdout_line_endings.

Run: python3 tools/receipt_line_ending_check.py [--root .] [--selftest]
"""
import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile

LEGACY_UNDECLARED = {
    "ROW-2026-0011/ALIGN-0005",
    "ROW-2026-0017/T3-hunt-P17",
    "ROW-2026-0018/T2-manifest",
    "ROW-2026-0132/Pi-witness-jacobian",
    "ROW-2026-0194/T1-enumerate",
    "ROW-2026-0245/A1-artifact",
    "ROW-2026-0347/A1-artifact",
}
VALID_LE = ("LF", "CRLF")


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def check_receipt(rel, r):
    errs, warns = [], []
    s = r.get("stdout")
    if not isinstance(s, str) or not s:
        return ["stdout missing or not a string"], warns, None
    raw = s.encode("utf-8")
    raw_sha = sha256(raw)
    lf = s.replace("\r\n", "\n")
    lf_sha = sha256(lf.encode("utf-8"))
    crlf_sha = sha256(lf.replace("\n", "\r\n").encode("utf-8"))
    declared = r.get("stdout_line_endings")
    recorded = str(r.get("stdout_sha256") or "").lower()
    if recorded and raw_sha != recorded:
        if declared in (None, "") and rel in LEGACY_UNDECLARED and lf_sha == recorded:
            warns.append("%s: legacy stdout_sha256 is LF-normalised" % rel)
        elif declared in (None, "") and rel in LEGACY_UNDECLARED and crlf_sha == recorded:
            warns.append("%s: legacy stdout_sha256 is CRLF-normalised while JSON stdout is LF" % rel)
        elif declared == "LF" and lf_sha == recorded:
            errs.append("%s: declared LF but stored stdout bytes hash %s != %s"
                        % (rel, raw_sha, recorded))
        else:
            errs.append("%s: stdout_sha256 mismatch (recorded %s, raw %s, LF %s)"
                        % (rel, recorded, raw_sha, lf_sha))
    if "stdout_bytes" in r and r.get("stdout_bytes") != len(raw):
        errs.append("%s: stdout_bytes=%r but received %d bytes"
                    % (rel, r.get("stdout_bytes"), len(raw)))
    if declared is None:
        if rel not in LEGACY_UNDECLARED:
            errs.append("%s: missing stdout_line_endings (must declare LF or CRLF)" % rel)
        else:
            warns.append("%s: legacy receipt has no stdout_line_endings" % rel)
    elif declared not in VALID_LE:
        errs.append("%s: stdout_line_endings must be LF or CRLF, got %r" % (rel, declared))
    elif declared == "LF":
        if "\r" in s:
            errs.append("%s: declared LF but stdout contains CR" % rel)
    elif declared == "CRLF":
        if s.replace("\r\n", "").count("\n") or s.replace("\r\n", "").count("\r"):
            errs.append("%s: declared CRLF but stdout contains unpaired CR/LF" % rel)
    rec = {"path": rel, "declared": declared, "bytes": len(raw), "raw_sha256": raw_sha,
           "lf_sha256": lf_sha}
    return errs, warns, rec


def stdout_file_error(rel, r, raw):
    """Compare a companion stdout.txt with the stdout string stored in receipt.json."""
    s = r.get("stdout") if isinstance(r, dict) else None
    if not isinstance(s, str):
        return None
    want = s.encode("utf-8")
    if raw == want:
        return None
    if raw.startswith(b"\xef\xbb\xbf"):
        why = "leading UTF-8 BOM"
    elif raw.replace(b"\r\n", b"\n") == want.replace(b"\r\n", b"\n"):
        why = "newline style differs"
    else:
        why = "bytes differ"
    return ("%s: stdout.txt does not match receipt.stdout (%s; file %d bytes, receipt %d bytes)"
            % (rel, why, len(raw), len(want)))


def validate(root):
    base = os.path.join(root, "submissions")
    errors, warnings, records = [], [], []
    if not os.path.isdir(base):
        return {"errors": ["no submissions/ directory"], "warnings": warnings, "records": records}
    for cur, dirs, files in os.walk(base):
        if "receipt.json" not in files:
            continue
        rel = os.path.relpath(cur, base).replace(os.sep, "/")
        try:
            with open(os.path.join(cur, "receipt.json"), encoding="utf-8") as f:
                r = json.load(f)
        except Exception as e:  # noqa: BLE001
            errors.append("%s: unreadable receipt.json: %s" % (rel, e))
            continue
        e, w, rec = check_receipt(rel, r)
        errors.extend(e)
        warnings.extend(w)
        if rec:
            records.append(rec)
        sp = os.path.join(cur, "stdout.txt")
        if os.path.isfile(sp):
            try:
                with open(sp, "rb") as f:
                    body = f.read()
            except OSError as ex:
                errors.append("%s: unreadable stdout.txt: %s" % (rel, ex))
            else:
                msg = stdout_file_error(rel, r, body)
                if msg:
                    errors.append(msg)
    return {"errors": errors, "warnings": warnings, "records": records}


def selftest():
    td = tempfile.mkdtemp(prefix="le-check-")
    try:
        cases = [
            ("lf-good", {"stdout": "a\nb\n", "stdout_sha256": sha256(b"a\nb\n"),
                         "stdout_line_endings": "LF", "stdout_bytes": 4}, False),
            ("crlf-good", {"stdout": "a\r\nb\r\n", "stdout_sha256": sha256(b"a\r\nb\r\n"),
                           "stdout_line_endings": "CRLF", "stdout_bytes": 6}, False),
            ("declared-crlf-but-lf", {"stdout": "a\nb\n", "stdout_sha256": sha256(b"a\nb\n"),
                                      "stdout_line_endings": "CRLF"}, True),
            ("hash-mismatch", {"stdout": "a\nb\n", "stdout_sha256": "0" * 64,
                               "stdout_line_endings": "LF"}, True),
            ("missing-declaration", {"stdout": "a\nb\n", "stdout_sha256": sha256(b"a\nb\n")}, True),
            ("bad-declaration", {"stdout": "a\nb\n", "stdout_sha256": sha256(b"a\nb\n"),
                                 "stdout_line_endings": "lf"}, True),
            ("bytes-mismatch", {"stdout": "a\nb\n", "stdout_sha256": sha256(b"a\nb\n"),
                                "stdout_line_endings": "LF", "stdout_bytes": 99}, True),
        ]
        ok = True
        for name, r, want_error in cases:
            e, w, rec = check_receipt(name, r)
            good = bool(e) == want_error
            ok = ok and good
            print("  %s %s" % ("PASS" if good else "FAIL", name))
        body = b"a\nb\n"
        base_r = {"stdout": "a\nb\n"}
        file_cases = [
            ("stdout-file-match", body, False),
            ("stdout-file-bom", b"\xef\xbb\xbf" + body, True),
            ("stdout-file-crlf", b"a\r\nb\r\n", True),
            ("stdout-file-other", b"a\nc\n", True),
        ]
        for name, raw, want_error in file_cases:
            msg = stdout_file_error(name, base_r, raw)
            good = bool(msg) == want_error
            ok = ok and good
            print("  %s %s" % ("PASS" if good else "FAIL", name))
        print("SELFTEST %s" % ("OK" if ok else "FAIL"))
        return 0 if ok else 1
    finally:
        shutil.rmtree(td, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    res = validate(a.root)
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        for w in res["warnings"]:
            print("WARN " + w)
        for e in res["errors"]:
            print("::error::" + e)
        print("receipts checked=%d warnings=%d errors=%d"
              % (len(res["records"]), len(res["warnings"]), len(res["errors"])))
    print("RESULT: %s" % ("FAIL" if res["errors"] else "LINE ENDINGS OK"))
    return 1 if res["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())