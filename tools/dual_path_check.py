#!/usr/bin/env python3
"""dual_path_check.py -- gate for the dual-path promotion rule.

A judgment-class checker may not be the sole basis for terminal rights until it
has two independent implementations that agree, case by case, on a frozen canned
corpus.  Both stdout hashes are recorded in receipts/meta/dual-path-<lane>.json.

Registry: data/dual-path-registry.json (schema aml-dual-path-registry/v1)
Receipt : receipts/meta/dual-path-<lane>.json (schema aml-dual-path-receipt/v1)

Checks:
  DP1 registry shape and lane identities
  DP2 terminal_rights != none requires a CERTIFIED dual-path lane
  DP3 independence: different files/hashes, no import of each other, no shared
      non-stdlib import, distinct declared algorithms, low source similarity
  DP4 current implementation hashes match receipt
  DP5 each implementation runs the canned corpus and agrees on stdout bytes and
      exit code
  DP6 receipt case hashes match a fresh live run (no stale receipt)

Usage:
  python tools/dual_path_check.py --root . --check
  python tools/dual_path_check.py --root . --lane decomposition --record
  python tools/dual_path_check.py --root . --selftest
"""
import argparse
import ast
import difflib
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

REGISTRY_REL = "data/dual-path-registry.json"
REGISTRY_SCHEMA = "aml-dual-path-registry/v1"
RECEIPT_SCHEMA = "aml-dual-path-receipt/v1"
CASES_SCHEMA = "aml-dual-path-cases/v1"
TERMINAL_RIGHTS = ("none", "OFFICIAL", "CLOSURE", "STATE_CHANGE")
DUAL_STATUSES = ("CERTIFIED", "SINGLE_PATH")
SIMILARITY_LIMIT = 0.90


class GateError(Exception):
    def __init__(self, code, message):
        Exception.__init__(self, "%s: %s" % (code, message))
        self.code = code
        self.message = message


def _is_nonempty_str(value):
    return isinstance(value, str) and bool(value.strip())


def _read_json(path, code="DP0"):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except Exception as exc:
        raise GateError(code, "cannot read JSON %s: %s" % (path, exc))
    if not isinstance(data, dict):
        raise GateError(code, "JSON root is not an object: %s" % path)
    return data


def _sha_file(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def _abs(root, rel):
    return os.path.abspath(os.path.join(os.path.abspath(root), rel.replace("/", os.sep)))


def load_registry(root):
    path = os.path.join(os.path.abspath(root), REGISTRY_REL)
    doc = _read_json(path, "DP0")
    if doc.get("schema") != REGISTRY_SCHEMA:
        raise GateError("DP1", "registry schema must be %s" % REGISTRY_SCHEMA)
    lanes = doc.get("lanes")
    if not isinstance(lanes, list) or not lanes:
        raise GateError("DP1", "registry lanes must be a non-empty list")
    seen = set()
    for idx, lane in enumerate(lanes):
        if not isinstance(lane, dict):
            raise GateError("DP1", "lanes[%d] must be an object" % idx)
        name = lane.get("lane")
        if not _is_nonempty_str(name):
            raise GateError("DP1", "lanes[%d].lane must be non-empty" % idx)
        if name in seen:
            raise GateError("DP1", "duplicate lane %s" % name)
        seen.add(name)
        if lane.get("class") != "judgment":
            raise GateError("DP1", "lane %s class must be judgment (compute rows are exempt)" % name)
        if lane.get("terminal_rights") not in TERMINAL_RIGHTS:
            raise GateError("DP1", "lane %s terminal_rights must be one of %s"
                            % (name, ", ".join(TERMINAL_RIGHTS)))
        checker = lane.get("checker")
        if not _is_nonempty_str(checker):
            raise GateError("DP1", "lane %s checker missing" % name)
        if not os.path.isfile(_abs(root, checker)):
            raise GateError("DP1", "lane %s checker not found: %s" % (name, checker))
        dp = lane.get("dual_path")
        if not isinstance(dp, dict):
            raise GateError("DP1", "lane %s dual_path must be an object" % name)
        if dp.get("status") not in DUAL_STATUSES:
            raise GateError("DP1", "lane %s dual_path.status invalid" % name)
        if dp.get("status") == "SINGLE_PATH" and lane.get("terminal_rights") != "none":
            raise GateError("DP2", "lane %s claims terminal rights %s with SINGLE_PATH only"
                            % (name, lane.get("terminal_rights")))
    return doc


def _imports_of(path):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            tree = ast.parse(handle.read(), filename=path)
    except Exception as exc:
        raise GateError("DP3", "cannot parse implementation %s: %s" % (path, exc))
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                found.add(node.module.split(".")[0])
    return found


def _source_lines(path):
    with open(path, "r", encoding="utf-8") as handle:
        return [line.strip() for line in handle.read().splitlines() if line.strip()]


def independence_info(root, primary_rel, second_rel, algo_primary, algo_second):
    root = os.path.abspath(root)
    p_abs, s_abs = _abs(root, primary_rel), _abs(root, second_rel)
    if not os.path.isfile(p_abs):
        raise GateError("DP3", "primary implementation not found: %s" % primary_rel)
    if not os.path.isfile(s_abs):
        raise GateError("DP3", "second implementation not found: %s" % second_rel)
    if os.path.realpath(p_abs) == os.path.realpath(s_abs):
        raise GateError("DP3", "primary and second implementation are the same file")
    p_sha, s_sha = _sha_file(p_abs), _sha_file(s_abs)
    if p_sha == s_sha:
        raise GateError("DP3", "primary and second implementation have identical bytes")
    if not _is_nonempty_str(algo_primary) or not _is_nonempty_str(algo_second):
        raise GateError("DP3", "both algorithm descriptions must be non-empty")
    if algo_primary.strip() == algo_second.strip():
        raise GateError("DP3", "primary and second algorithms are declared identical")
    p_imp, s_imp = _imports_of(p_abs), _imports_of(s_abs)
    p_stem = os.path.splitext(os.path.basename(p_abs))[0]
    s_stem = os.path.splitext(os.path.basename(s_abs))[0]
    if p_stem in s_imp:
        raise GateError("DP3", "second implementation imports primary module %s" % p_stem)
    if s_stem in p_imp:
        raise GateError("DP3", "primary implementation imports second module %s" % s_stem)
    stdlib = set(getattr(sys, "stdlib_module_names", ()))
    shared = sorted((p_imp & s_imp) - stdlib)
    if shared:
        raise GateError("DP3", "implementations share non-stdlib imports: %s" % ", ".join(shared))
    similarity = round(difflib.SequenceMatcher(
        None, _source_lines(p_abs), _source_lines(s_abs)).ratio(), 4)
    if similarity > SIMILARITY_LIMIT:
        raise GateError("DP3", "source similarity %.4f exceeds %.2f (possible skin change)"
                        % (similarity, SIMILARITY_LIMIT))
    return {
        "same_file": False,
        "same_sha256": False,
        "imports_primary": sorted(p_imp),
        "imports_second": sorted(s_imp),
        "shared_non_stdlib_imports": shared,
        "source_similarity": similarity,
        "source_similarity_limit": SIMILARITY_LIMIT,
        "algorithm_primary": algo_primary,
        "algorithm_second": algo_second,
    }


def _substitute(template, repo_root, case_root, proposal):
    return (template.replace("{repo}", repo_root)
                    .replace("{root}", case_root)
                    .replace("{proposal}", proposal))


def _run_impl(repo_root, impl, case_root, proposal):
    if not isinstance(impl, dict):
        raise GateError("DP1", "implementation entry must be an object")
    entry_rel = impl.get("path")
    if not _is_nonempty_str(entry_rel):
        raise GateError("DP1", "implementation path missing")
    entry = _abs(repo_root, entry_rel)
    if not os.path.isfile(entry):
        raise GateError("DP4", "implementation not found: %s" % entry_rel)
    args = impl.get("args")
    if not isinstance(args, list) or not all(isinstance(a, str) for a in args):
        raise GateError("DP1", "implementation args must be a list of strings")
    cmd = [sys.executable, entry] + [_substitute(a, repo_root, case_root, proposal) for a in args]
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    try:
        proc = subprocess.run(cmd, cwd=repo_root, env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, timeout=180)
    except Exception as exc:
        raise GateError("DP5", "cannot run %s: %s" % (entry_rel, exc))
    return proc.returncode, proc.stdout, proc.stderr


def _load_cases(root, rel, lane):
    path = _abs(root, rel)
    doc = _read_json(path, "DP1")
    if doc.get("schema") != CASES_SCHEMA:
        raise GateError("DP1", "cases schema must be %s" % CASES_SCHEMA)
    if doc.get("lane") != lane:
        raise GateError("DP1", "cases lane %r does not match %r" % (doc.get("lane"), lane))
    cases = doc.get("cases")
    if not isinstance(cases, list) or not cases:
        raise GateError("DP1", "cases list must be non-empty")
    seen = set()
    for idx, case in enumerate(cases):
        if not isinstance(case, dict):
            raise GateError("DP1", "cases[%d] must be an object" % idx)
        cid = case.get("case_id")
        if not _is_nonempty_str(cid) or cid in seen:
            raise GateError("DP1", "case_id missing or duplicate at index %d" % idx)
        seen.add(cid)
        for field in ("root", "proposal"):
            if not _is_nonempty_str(case.get(field)):
                raise GateError("DP1", "case %s missing %s" % (cid, field))
        case_root = _abs(root, case["root"])
        proposal = _abs(root, case["proposal"])
        if not os.path.isdir(case_root):
            raise GateError("DP1", "case %s root not found: %s" % (cid, case["root"]))
        if not os.path.isfile(proposal):
            raise GateError("DP1", "case %s proposal not found: %s" % (cid, case["proposal"]))
    return cases


def _dual_path_fields(lane):
    dp = lane.get("dual_path") or {}
    if dp.get("status") != "CERTIFIED":
        raise GateError("DP2", "lane %s dual_path.status is %r, not CERTIFIED"
                        % (lane.get("lane"), dp.get("status")))
    primary = dp.get("primary")
    second = dp.get("second")
    if not isinstance(primary, dict) or not isinstance(second, dict):
        raise GateError("DP1", "CERTIFIED lane %s needs primary and second entries" % lane["lane"])
    return dp, primary, second


def run_cases(root, lane):
    root = os.path.abspath(root)
    dp, primary, second = _dual_path_fields(lane)
    deps = independence_info(root, primary.get("path"), second.get("path"),
                             dp.get("algorithm_primary"), dp.get("algorithm_second"))
    cases = _load_cases(root, dp.get("cases"), lane["lane"])
    results = []
    for case in cases:
        case_root = _abs(root, case["root"])
        proposal = _abs(root, case["proposal"])
        rc1, out1, err1 = _run_impl(root, primary, case_root, proposal)
        rc2, out2, err2 = _run_impl(root, second, case_root, proposal)
        h1, h2 = hashlib.sha256(out1).hexdigest(), hashlib.sha256(out2).hexdigest()
        agree = (rc1 == rc2 and h1 == h2 and out1 == out2)
        results.append({
            "case_id": case["case_id"],
            "root": case["root"],
            "proposal": case["proposal"],
            "proposal_sha256": _sha_file(proposal),
            "exit_code_primary": rc1,
            "exit_code_second": rc2,
            "primary_stdout_sha256": h1,
            "second_stdout_sha256": h2,
            "agree": agree,
            "stderr_bytes": {"primary": len(err1), "second": len(err2)},
        })
    return deps, primary, second, results


def record_lane(root, lane_name):
    root = os.path.abspath(root)
    registry = load_registry(root)
    lane = next((item for item in registry["lanes"] if item["lane"] == lane_name), None)
    if lane is None:
        raise GateError("DP1", "lane not found in registry: %s" % lane_name)
    deps, primary, second, results = run_cases(root, lane)
    bad = [item["case_id"] for item in results if not item["agree"]]
    if bad:
        raise GateError("DP5", "dual-path disagreement on cases: %s" % ", ".join(bad))
    dp = lane["dual_path"]
    receipt_rel = dp.get("receipt") or os.path.join("receipts", "meta",
                                                    "dual-path-%s.json" % lane_name)
    receipt_abs = _abs(root, receipt_rel)
    receipts_dir = registry.get("receipts_dir") or "receipts/meta"
    expected_prefix = os.path.abspath(os.path.join(root, receipts_dir))
    if os.path.commonpath([expected_prefix, os.path.abspath(receipt_abs)]) != expected_prefix:
        raise GateError("DP1", "receipt path must live under %s" % receipts_dir)
    receipt = {
        "schema": RECEIPT_SCHEMA,
        "lane": lane_name,
        "policy_ref": registry.get("policy_ref"),
        "primary": {"path": primary["path"], "sha256": _sha_file(_abs(root, primary["path"]))},
        "second": {"path": second["path"], "sha256": _sha_file(_abs(root, second["path"]))},
        "independence": deps,
        "cases": results,
        "all_cases_agree": True,
    }
    os.makedirs(os.path.dirname(receipt_abs), exist_ok=True)
    with open(receipt_abs, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n")
    return receipt_rel, receipt


def check_lane(root, lane):
    root = os.path.abspath(root)
    if lane.get("terminal_rights") != "none" and lane["dual_path"].get("status") != "CERTIFIED":
        raise GateError("DP2", "lane %s claims %s without a dual-path certificate"
                        % (lane["lane"], lane.get("terminal_rights")))
    if lane["dual_path"].get("status") == "SINGLE_PATH":
        return {
            "lane": lane["lane"],
            "state": "SINGLE_PATH",
            "terminal_rights": lane["terminal_rights"],
            "receipt": None,
            "cases": 0,
        }
    dp, primary, second = _dual_path_fields(lane)
    receipt_rel = dp.get("receipt")
    if not _is_nonempty_str(receipt_rel):
        raise GateError("DP4", "CERTIFIED lane %s has no receipt path" % lane["lane"])
    receipt_abs = _abs(root, receipt_rel)
    if not os.path.isfile(receipt_abs):
        raise GateError("DP4", "dual-path receipt missing: %s" % receipt_rel)
    receipt = _read_json(receipt_abs, "DP4")
    if receipt.get("schema") != RECEIPT_SCHEMA or receipt.get("lane") != lane["lane"]:
        raise GateError("DP4", "receipt schema/lane invalid: %s" % receipt_rel)
    deps, primary_now, second_now, results = run_cases(root, lane)
    p_sha = _sha_file(_abs(root, primary["path"]))
    s_sha = _sha_file(_abs(root, second["path"]))
    if receipt.get("primary") != {"path": primary["path"], "sha256": p_sha}:
        raise GateError("DP4", "primary implementation hash/path differs from receipt")
    if receipt.get("second") != {"path": second["path"], "sha256": s_sha}:
        raise GateError("DP4", "second implementation hash/path differs from receipt")
    if receipt.get("independence") != deps:
        raise GateError("DP4", "independence metadata differs from receipt")
    if not receipt.get("all_cases_agree"):
        raise GateError("DP6", "receipt does not say all_cases_agree=true")
    by_id = {item.get("case_id"): item for item in receipt.get("cases", [])
             if isinstance(item, dict)}
    if set(by_id) != {item["case_id"] for item in results}:
        raise GateError("DP6", "receipt case set differs from current manifest")
    for item in results:
        old = by_id[item["case_id"]]
        if not item["agree"]:
            raise GateError("DP5", "live dual-path disagreement on case %s" % item["case_id"])
        for field in ("proposal_sha256", "exit_code_primary", "exit_code_second",
                      "primary_stdout_sha256", "second_stdout_sha256", "agree"):
            if old.get(field) != item[field]:
                raise GateError("DP6", "receipt mismatch on %s field %s"
                                % (item["case_id"], field))
    return {
        "lane": lane["lane"],
        "state": "CERTIFIED",
        "terminal_rights": lane["terminal_rights"],
        "receipt": receipt_rel,
        "cases": len(results),
    }


def check_all(root):
    registry = load_registry(root)
    results = [check_lane(root, lane) for lane in registry["lanes"]]
    return results


# ------------------------------------------------------------------ selftest

def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def _write_json(path, obj):
    _write(path, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def _registry_doc(second_path="scripts/second.py", terminal_rights="none",
                  status="CERTIFIED", receipt="receipts/meta/dual-path-selftest.json"):
    return {
        "schema": REGISTRY_SCHEMA,
        "policy_ref": "selftest",
        "receipts_dir": "receipts/meta",
        "lanes": [{
            "lane": "selftest",
            "class": "judgment",
            "terminal_rights": terminal_rights,
            "checker": "scripts/primary.py",
            "dual_path": {
                "status": status,
                "algorithm_primary": "json-boolean-reading",
                "algorithm_second": "json-truthiness-reading",
                "primary": {"path": "scripts/primary.py", "args": ["--input", "{proposal}"]},
                "second": {"path": second_path, "args": ["--input", "{proposal}"]},
                "cases": "fixtures/cases.json",
                "receipt": receipt,
            },
        }],
        "exemptions": [{"class": "compute_rows", "reason": "pinned command defines the result"}],
    }


def selftest():
    passed = 0
    total = 0

    def expect(label, cond, extra=""):
        nonlocal passed, total
        total += 1
        if cond:
            passed += 1
        else:
            raise GateError("SELFTEST", "%s failed %s" % (label, extra))

    td = tempfile.mkdtemp(prefix="dual-path-selftest-")
    try:
        primary = """import json, sys
path = sys.argv[sys.argv.index('--input') + 1]
doc = json.load(open(path, encoding='utf-8'))
print(json.dumps({'decision': 'PASS' if doc.get('ok') is True else 'FAIL',
                  'n': doc.get('n')}, sort_keys=True, separators=(',', ':')))
"""
        second = """import json
import sys
p = sys.argv[sys.argv.index('--input') + 1]
with open(p, encoding='utf-8') as fh:
    payload = json.load(fh)
verdict = 'PASS' if bool(payload['ok']) else 'FAIL'
sys.stdout.write(json.dumps({'decision': verdict, 'n': int(payload['n'])},
                            sort_keys=True, separators=(',', ':')) + '\\n')
"""
        _write(os.path.join(td, "scripts", "primary.py"), primary)
        _write(os.path.join(td, "scripts", "second.py"), second)
        _write_json(os.path.join(td, "fixtures", "case.json"), {"ok": True, "n": 7})
        _write_json(os.path.join(td, "fixtures", "cases.json"), {
            "schema": CASES_SCHEMA,
            "lane": "selftest",
            "cases": [{"case_id": "c1", "root": ".", "proposal": "fixtures/case.json"}],
        })
        _write_json(os.path.join(td, REGISTRY_REL), _registry_doc())

        receipt_rel, receipt = record_lane(td, "selftest")
        expect("record writes receipt", os.path.isfile(os.path.join(td, receipt_rel)))
        expect("receipt has both hashes",
               receipt["cases"][0]["primary_stdout_sha256"] == receipt["cases"][0]["second_stdout_sha256"])
        summary = check_all(td)
        expect("positive check passes", summary[0]["state"] == "CERTIFIED")

        # terminal rights without dual path
        bad = _registry_doc(status="SINGLE_PATH", terminal_rights="CLOSURE", receipt=None)
        _write_json(os.path.join(td, REGISTRY_REL), bad)
        try:
            check_all(td)
            expect("terminal rights requires certificate", False)
        except GateError as exc:
            expect("terminal rights requires certificate", exc.code == "DP2", exc.code)

        # same file
        bad = _registry_doc(second_path="scripts/primary.py")
        _write_json(os.path.join(td, REGISTRY_REL), bad)
        try:
            check_all(td)
            expect("same file refused", False)
        except GateError as exc:
            expect("same file refused", exc.code == "DP3", exc.code)

        # second imports primary
        _write(os.path.join(td, "scripts", "second_import.py"), "import primary\n" + second)
        bad = _registry_doc(second_path="scripts/second_import.py")
        _write_json(os.path.join(td, REGISTRY_REL), bad)
        try:
            check_all(td)
            expect("import wiring refused", False)
        except GateError as exc:
            expect("import wiring refused", exc.code == "DP3", exc.code)

        # restore registry, poison output
        _write_json(os.path.join(td, REGISTRY_REL), _registry_doc())
        _write(os.path.join(td, "scripts", "second.py"),
               "import sys\nprint('{\"decision\":\"FAIL\",\"n\":7}')\n")
        try:
            record_lane(td, "selftest")
            expect("stdout disagreement refused", False)
        except GateError as exc:
            expect("stdout disagreement refused", exc.code == "DP5", exc.code)

        # restore second, re-record, then stale receipt after primary drift
        _write(os.path.join(td, "scripts", "second.py"), second)
        record_lane(td, "selftest")
        _write(os.path.join(td, "scripts", "primary.py"), primary + "\n# drift\n")
        try:
            check_all(td)
            expect("stale receipt refused", False)
        except GateError as exc:
            expect("stale receipt refused", exc.code in ("DP4", "DP6"), exc.code)

        # missing receipt
        os.remove(os.path.join(td, receipt_rel))
        try:
            check_all(td)
            expect("missing receipt refused", False)
        except GateError as exc:
            expect("missing receipt refused", exc.code == "DP4", exc.code)

    finally:
        shutil.rmtree(td, ignore_errors=True)
    print("DUAL_PATH_CHECK_SELFTEST_PASS cases=%d" % passed)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Dual-path promotion gate")
    parser.add_argument("--root", default=".")
    parser.add_argument("--lane")
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--selftest", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if args.selftest:
        try:
            return selftest()
        except GateError as exc:
            print("DUAL_PATH_CHECK_SELFTEST_FAIL %s" % exc, file=sys.stderr)
            return 1
    root = os.path.abspath(args.root)
    try:
        if args.record:
            if not args.lane:
                parser.error("--lane is required with --record")
            rel, receipt = record_lane(root, args.lane)
            if args.json:
                print(json.dumps({"state": "RECORDED", "lane": args.lane,
                                  "receipt": rel, "cases": len(receipt["cases"])},
                                 ensure_ascii=False))
            else:
                print("DUAL_PATH_RECORDED lane=%s receipt=%s cases=%d"
                      % (args.lane, rel, len(receipt["cases"])))
            return 0
        summary = check_all(root)
        if args.json:
            print(json.dumps({"state": "PASS", "lanes": summary},
                             ensure_ascii=False, indent=2))
        else:
            print("DUAL_PATH_CHECK PASS lanes=%d" % len(summary))
            for item in summary:
                print("  %-16s state=%-11s terminal_rights=%-6s cases=%d"
                      % (item["lane"], item["state"], item["terminal_rights"], item["cases"]))
        return 0
    except GateError as exc:
        print("DUAL_PATH_CHECK REFUSED %s: %s" % (exc.code, exc.message), file=sys.stderr)
        return 2 if exc.code == "DP0" else 1


if __name__ == "__main__":
    sys.exit(main())