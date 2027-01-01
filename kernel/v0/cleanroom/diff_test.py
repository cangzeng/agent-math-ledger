#!/usr/bin/env python3
"""Differential harness for the two internal clean-room kernel v0 validators.

It compares the Python and Node implementations against each other and against
the frozen vectors, then runs deterministic synthetic cases, including prefixes
of golden vectors and freshly signed internal ledgers/mutations.

This is internal cross-validation, not an external audit or external task trial.
"""
import argparse
import copy
import datetime
import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
SPEC = REPO / "kernel" / "v0" / "SPEC.md"
VECTORS = REPO / "kernel" / "v0" / "vectors.json"
PY_IMPL = HERE / "py_impl" / "validate.py"
JS_IMPL = HERE / "js_impl" / "validate.mjs"


def load_py_impl():
    spec = importlib.util.spec_from_file_location("cleanroom_py_impl", PY_IMPL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def sha256_file(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(obj):
    return json.dumps(
        obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def run_cmd(args):
    proc = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if proc.returncode != 0:
        raise RuntimeError(
            "command failed (%s): %s\n%s" % (proc.returncode, " ".join(args), proc.stderr.decode("utf-8", "replace"))
        )
    return proc.stdout.decode("utf-8")


def run_selftests():
    py_out = run_cmd([sys.executable, str(PY_IMPL), "--selftest"]).strip()
    js_out = run_cmd(["node", str(JS_IMPL), "--selftest"]).strip()
    return py_out, js_out


def run_validator(which, vectors_path):
    if which == "py":
        out = run_cmd([sys.executable, str(PY_IMPL), "--vectors", str(vectors_path)])
    elif which == "js":
        out = run_cmd(["node", str(JS_IMPL), "--vectors", str(vectors_path)])
    else:
        raise ValueError(which)
    return json.loads(out)


def compare_frozen():
    doc = json.loads(VECTORS.read_text(encoding="utf-8"))
    py = run_validator("py", VECTORS)
    js = run_validator("js", VECTORS)
    py_by = {r["id"]: r for r in py["results"]}
    js_by = {r["id"]: r for r in js["results"]}
    mismatches = []
    py_ok = 0
    js_ok = 0
    equal_ok = 0
    for vec in doc["vectors"]:
        vid = vec["id"]
        exp = vec["expect"]
        a = py_by.get(vid)
        b = js_by.get(vid)
        for name, got in (("py", a), ("js", b)):
            if got is None:
                mismatches.append("%s missing from %s" % (vid, name))
                continue
            if exp["valid"]:
                matched = bool(got.get("valid")) and got.get("summary") == exp["summary"]
                if not matched:
                    mismatches.append("%s %s expected golden summary, got %r" % (vid, name, got))
            else:
                matched = (not got.get("valid")) and got.get("error_code") == exp["error_code"]
                if not matched:
                    mismatches.append("%s %s expected %s, got %r" % (vid, name, exp["error_code"], got))
            if matched and name == "py":
                py_ok += 1
            if matched and name == "js":
                js_ok += 1
        if a == b and a is not None:
            equal_ok += 1
        else:
            mismatches.append("%s py != js: %r != %r" % (vid, a, b))
    total = len(doc["vectors"])
    return {
        "total": total,
        "py_matches_expect": py_ok,
        "js_matches_expect": js_ok,
        "py_vs_js_equal": equal_ok,
        "mismatches": mismatches,
        "py_results": py["results"],
        "js_results": js["results"],
    }


# ---------------------------------------------------------------------------
# Synthetic cases (deterministic fresh keys signed by the Python pure signer).
# ---------------------------------------------------------------------------
def make_key(mod, seed, key_id):
    pub = mod.ed25519_public_from_seed(seed)
    return {
        "key_id": key_id,
        "alg": "ed25519",
        "public_key": pub.hex(),
        "fingerprint": hashlib.sha256(b"ed25519\x00" + pub).hexdigest(),
    }


def seal(mod, seed, event):
    unsigned = {k: v for k, v in event.items() if k not in ("signature", "event_hash")}
    event_hash = hashlib.sha256(canonical(unsigned)).hexdigest()
    event["event_hash"] = event_hash
    event["signature"] = mod.ed25519_sign(seed, bytes.fromhex(event_hash)).hex()
    return event


def artifact(label):
    return {
        "sha256": hashlib.sha256(label.encode("utf-8")).hexdigest(),
        "media_type": "application/octet-stream",
        "locator": "fixtures/" + label,
    }


def event_ref(ev):
    return {"event_id": "evt:" + ev["event_hash"], "event_hash": ev["event_hash"]}


def build_base_ledger(mod, seed, seed_next=None):
    ledger = "cleanroom-internal-demo"
    key = make_key(mod, seed, "key:delta")
    key2 = make_key(mod, seed_next, "key:epsilon") if seed_next is not None else None

    genesis = {
        "schema": "cangzeng.kernel.event/v0",
        "ledger_id": ledger,
        "seq": 1,
        "prev_hash": "0" * 64,
        "namespace": "evidence",
        "kind": "key_rotated",
        "actor_key_id": key["key_id"],
        "timestamp": "2027-01-01T01:00:01Z",
        "payload": {
            "new_key": key,
            "previous_key_id": None,
            "reason_code": "GENESIS",
            "new_key_proof": mod.ed25519_sign(
                seed,
                canonical({"ledger_id": ledger, "previous_key_id": None, "new_key": key}),
            ).hex(),
        },
    }
    seal(mod, seed, genesis)

    task = {
        "schema": "cangzeng.kernel.event/v0",
        "ledger_id": ledger,
        "seq": 2,
        "prev_hash": genesis["event_hash"],
        "namespace": "verdict",
        "kind": "task_defined",
        "actor_key_id": key["key_id"],
        "timestamp": "2027-01-01T01:00:02Z",
        "payload": {
            "task_id": "task-fuzz-001",
            "statement": artifact("statement"),
            "inputs": [artifact("input-1")],
            "predicate": artifact("predicate"),
            "evaluator_id": "eval://internal-demo",
            "evaluator_version": "1.0.0",
            "resource_bounds": {"max_wall_seconds": 60, "max_bytes": 1000000},
        },
    }
    seal(mod, seed, task)

    submission = {
        "schema": "cangzeng.kernel.event/v0",
        "ledger_id": ledger,
        "seq": 3,
        "prev_hash": task["event_hash"],
        "namespace": "verdict",
        "kind": "submission_registered",
        "actor_key_id": key["key_id"],
        "timestamp": "2027-01-01T01:00:03Z",
        "payload": {
            "submission_id": "sub-fuzz-001",
            "task_ref": event_ref(task),
            "artifacts": [artifact("submission-artifact")],
        },
    }
    seal(mod, seed, submission)

    receipt = {
        "schema": "cangzeng.kernel.event/v0",
        "ledger_id": ledger,
        "seq": 4,
        "prev_hash": submission["event_hash"],
        "namespace": "verdict",
        "kind": "receipt_recorded",
        "actor_key_id": key["key_id"],
        "timestamp": "2027-01-01T01:00:04Z",
        "payload": {
            "receipt_id": "receipt-fuzz-001",
            "task_ref": event_ref(task),
            "submission_ref": event_ref(submission),
            "artifacts": [artifact("submission-artifact")],
            "exit_code": 0,
            "raw_output": artifact("raw-output"),
            "environment_digest": "sha256:" + hashlib.sha256(b"env").hexdigest(),
            "evaluator_id": "eval://internal-demo",
            "evaluator_version": "1.0.0",
        },
    }
    seal(mod, seed, receipt)

    verdict = {
        "schema": "cangzeng.kernel.event/v0",
        "ledger_id": ledger,
        "seq": 5,
        "prev_hash": receipt["event_hash"],
        "namespace": "verdict",
        "kind": "verdict_issued",
        "actor_key_id": key["key_id"],
        "timestamp": "2027-01-01T01:00:05Z",
        "payload": {
            "verdict_id": "verdict-fuzz-001",
            "task_ref": event_ref(task),
            "submission_ref": event_ref(submission),
            "receipt_ref": event_ref(receipt),
            "result": "PASS",
            "evidence_refs": [artifact("evidence")],
            "reason_code": "ACCEPTED",
        },
    }
    seal(mod, seed, verdict)
    return {
        "ledger": ledger, "seed": seed, "key": key, "key2": key2,
        "events": [genesis, task, submission, receipt, verdict],
    }


def append_event(mod, seed, base_events, kind, payload, seq=None):
    last = base_events[-1]
    ev = {
        "schema": "cangzeng.kernel.event/v0",
        "ledger_id": last["ledger_id"],
        "seq": len(base_events) + 1 if seq is None else seq,
        "prev_hash": last["event_hash"],
        "namespace": "evidence" if kind in ("key_rotated", "revoked", "migration_declared") else "verdict",
        "kind": kind,
        "actor_key_id": last["actor_key_id"],
        "timestamp": "2027-01-01T01:00:%02dZ" % (len(base_events) + 1),
        "payload": payload,
    }
    return seal(mod, seed, ev)


def make_synthetic_cases():
    mod = load_py_impl()
    seed = hashlib.sha256(b"cangzeng-cleanroom-internal-demo-seed").digest()
    seed2 = hashlib.sha256(b"cangzeng-cleanroom-internal-demo-seed-2").digest()
    base = build_base_ledger(mod, seed, seed2)["events"]
    evs = base
    task, submission, receipt, verdict = evs[1], evs[2], evs[3], evs[4]

    cases = []

    def add(case_id, events, expect=None):
        cases.append({"id": case_id, "kind": "synthetic", "title": case_id, "events": events, "expect": expect})

    # Golden-prefix valid sequences (25 prefixes across 6 golden vectors).
    golden = json.loads(VECTORS.read_text(encoding="utf-8"))
    for vec in golden["vectors"][:6]:
        for cut in range(1, len(vec["events"]) + 1):
            add("pref-%s-%d" % (vec["id"], cut), copy.deepcopy(vec["events"][:cut]), None)

    # Freshly signed valid base ledger and two state variants.
    add("syn-base-pass", copy.deepcopy(evs), {
        "valid": True,
        "summary": {
            "ledger_id": "cleanroom-internal-demo", "events": 5, "active_key_id": "key:delta",
            "task_ids": ["task-fuzz-001"], "submission_ids": ["sub-fuzz-001"],
            "receipt_ids": ["receipt-fuzz-001"], "verdict_ids": ["verdict-fuzz-001"],
            "active_verdicts": {"sub-fuzz-001": {"verdict_id": "verdict-fuzz-001", "result": "PASS"}},
            "revoked_event_hashes": [], "migrations": [],
        },
    })

    revoke = copy.deepcopy(evs)
    revoke.append(append_event(mod, seed, evs, "revoked", {
        "target_ref": event_ref(verdict), "reason_code": "REVOKED",
    }))
    add("syn-revoke-verdict", revoke, {
        "valid": True,
        "summary": {
            "ledger_id": "cleanroom-internal-demo", "events": 6, "active_key_id": "key:delta",
            "task_ids": ["task-fuzz-001"], "submission_ids": ["sub-fuzz-001"],
            "receipt_ids": ["receipt-fuzz-001"], "verdict_ids": ["verdict-fuzz-001"],
            "active_verdicts": {}, "revoked_event_hashes": [verdict["event_hash"]],
            "migrations": [],
        },
    })

    supersedes = copy.deepcopy(evs)
    supersedes.append(append_event(mod, seed, evs, "verdict_issued", {
        "verdict_id": "verdict-fuzz-002",
        "task_ref": event_ref(task), "submission_ref": event_ref(submission),
        "receipt_ref": event_ref(receipt), "result": "FAIL",
        "evidence_refs": [artifact("evidence-2")], "reason_code": "CHECKED",
        "supersedes": event_ref(verdict),
    }))
    add("syn-verdict-supersedes", supersedes, {
        "valid": True,
        "summary": {
            "ledger_id": "cleanroom-internal-demo", "events": 6, "active_key_id": "key:delta",
            "task_ids": ["task-fuzz-001"], "submission_ids": ["sub-fuzz-001"],
            "receipt_ids": ["receipt-fuzz-001"], "verdict_ids": ["verdict-fuzz-001", "verdict-fuzz-002"],
            "active_verdicts": {"sub-fuzz-001": {"verdict_id": "verdict-fuzz-002", "result": "FAIL"}},
            "revoked_event_hashes": [], "migrations": [],
        },
    })

    rotation = copy.deepcopy(evs)
    new_key2 = make_key(mod, seed2, "key:epsilon")
    rot_payload = {
        "new_key": new_key2,
        "previous_key_id": "key:delta",
        "reason_code": "ROTATE",
        "new_key_proof": mod.ed25519_sign(
            seed2,
            canonical({"ledger_id": "cleanroom-internal-demo", "previous_key_id": "key:delta", "new_key": new_key2}),
        ).hex(),
    }
    rotation.append(append_event(mod, seed, evs, "key_rotated", rot_payload))
    add("syn-key-rotation", rotation, {
        "valid": True,
        "summary": {
            "ledger_id": "cleanroom-internal-demo", "events": 6, "active_key_id": "key:epsilon",
            "task_ids": ["task-fuzz-001"], "submission_ids": ["sub-fuzz-001"],
            "receipt_ids": ["receipt-fuzz-001"], "verdict_ids": ["verdict-fuzz-001"],
            "active_verdicts": {"sub-fuzz-001": {"verdict_id": "verdict-fuzz-001", "result": "PASS"}},
            "revoked_event_hashes": [], "migrations": [],
        },
    })

    # Mutations with explicit expected error classes.
    def mut(cid, fn, expected, modify=None):
        data = copy.deepcopy(evs)
        if modify:
            modify(data)
        fn(data)
        add(cid, data, {"valid": False, "error_code": expected})

    mut("mut-float", lambda d: d[1]["payload"]["resource_bounds"].__setitem__("ratio", 1.5), "E_CANONICAL")
    mut("mut-payload-no-rehash", lambda d: d[4]["payload"].__setitem__("reason_code", "TAMPERED"), "E_HASH")
    def chain_break(d):
        d[3]["prev_hash"] = ("f" if d[3]["prev_hash"][0] != "f" else "0") + d[3]["prev_hash"][1:]
    mut("mut-prev-chain", chain_break, "E_CHAIN")
    mut("mut-seq-gap", lambda d: d[4].__setitem__("seq", 7), "E_SEQUENCE")
    mut("mut-namespace", lambda d: d[1].__setitem__("namespace", "evidence"), "E_SCHEMA")
    mut("mut-unknown-kind", lambda d: d[4].__setitem__("kind", "task_registered"), "E_SCHEMA")

    def wrong_actor(d):
        d[4]["actor_key_id"] = "key:ghost"
        seal(mod, seed, d[4])
    mut("mut-wrong-actor", wrong_actor, "E_KEY")

    def bad_sig(d):
        s = d[4]["signature"]
        d[4]["signature"] = s[:-1] + ("0" if s[-1] != "0" else "1")
    mut("mut-bad-signature", bad_sig, "E_SIGNATURE")

    def dep_latest(d):
        d[1]["depends_on"] = [{"ledger_id": "peer-ledger", "event_id": "latest", "event_hash": "0" * 64}]
        seal(mod, seed, d[1])
    mut("mut-depends-latest", dep_latest, "E_SCHEMA")

    def dep_mismatch(d):
        d[1]["depends_on"] = [{
            "ledger_id": "peer-ledger", "event_id": "evt:" + "a" * 64, "event_hash": "b" * 64,
        }]
        seal(mod, seed, d[1])
    mut("mut-depends-mismatch", dep_mismatch, "E_REF")

    def pass_no_evidence(d):
        d[4]["payload"]["evidence_refs"] = []
        seal(mod, seed, d[4])
    mut("mut-pass-no-evidence", pass_no_evidence, "E_PAYLOAD")

    def receipt_eval(d):
        d[3]["payload"]["evaluator_version"] = "9.9.9"
        seal(mod, seed, d[3])
    mut("mut-receipt-evaluator", receipt_eval, "E_PAYLOAD")

    def duplicate_task(d):
        d.append(append_event(mod, seed, d, "task_defined", copy.deepcopy(d[1]["payload"])))
    mut("mut-duplicate-task", duplicate_task, "E_DUPLICATE")

    def revoke_key(d):
        d.append(append_event(mod, seed, d, "revoked", {
            "target_ref": event_ref(d[0]), "reason_code": "REVOKED",
        }))
    mut("mut-revoke-key-rotated", revoke_key, "E_REVOKE")

    def revoke_missing(d):
        d.append(append_event(mod, seed, d, "revoked", {
            "target_ref": {"event_id": "evt:" + "c" * 64, "event_hash": "c" * 64},
            "reason_code": "REVOKED",
        }))
    mut("mut-revoke-missing", revoke_missing, "E_REF")

    def migration_same(d):
        d.append(append_event(mod, seed, d, "migration_declared", {
            "from_schema": "cangzeng.kernel.event/v0",
            "to_schema": "cangzeng.kernel.event/v0",
        }))
    mut("mut-migration-same", migration_same, "E_PAYLOAD")

    def supersedes_wrong(d):
        d.append(append_event(mod, seed, d, "verdict_issued", {
            "verdict_id": "verdict-fuzz-bad",
            "task_ref": event_ref(d[1]), "submission_ref": event_ref(d[2]),
            "receipt_ref": event_ref(d[3]), "result": "FAIL",
            "evidence_refs": [artifact("evidence-2")], "reason_code": "CHECKED",
            "supersedes": event_ref(d[1]),
        }))
    mut("mut-supersedes-wrong", supersedes_wrong, "E_VERDICT")

    def missing_receipt(d):
        d.append(append_event(mod, seed, d, "verdict_issued", {
            "verdict_id": "verdict-fuzz-noreceipt",
            "task_ref": event_ref(d[1]), "submission_ref": event_ref(d[2]),
            "receipt_ref": {"event_id": "evt:" + "d" * 64, "event_hash": "d" * 64},
            "result": "PASS", "evidence_refs": [artifact("evidence-2")],
            "reason_code": "ACCEPTED",
        }))
    mut("mut-missing-receipt", missing_receipt, "E_REF")

    def chain_mismatch(d):
        # Append a second task, then a verdict pointing at task-2 while the
        # submission and receipt belong to task-1.
        d.append(append_event(mod, seed, d, "task_defined", {
            "task_id": "task-fuzz-002",
            "statement": artifact("statement-2"), "inputs": [],
            "predicate": artifact("predicate-2"),
            "evaluator_id": "eval://internal-demo", "evaluator_version": "1.0.0",
            "resource_bounds": {"max_wall_seconds": 60},
        }))
        d.append(append_event(mod, seed, d, "verdict_issued", {
            "verdict_id": "verdict-fuzz-chain",
            "task_ref": event_ref(d[5]), "submission_ref": event_ref(d[2]),
            "receipt_ref": event_ref(d[3]), "result": "PASS",
            "evidence_refs": [artifact("evidence-2")], "reason_code": "ACCEPTED",
        }))
    mut("mut-verdict-chain", chain_mismatch, "E_VERDICT")

    return cases


def compare_synthetic():
    cases = make_synthetic_cases()
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "synthetic.json"
        path.write_text(json.dumps({"spec": "cangzeng.kernel.conformance/v0", "vectors": cases}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        py = run_validator("py", path)
        js = run_validator("js", path)
    py_by = {r["id"]: r for r in py["results"]}
    js_by = {r["id"]: r for r in js["results"]}
    mismatches = []
    expected_checked = 0
    valid_count = 0
    for case in cases:
        cid = case["id"]
        a, b = py_by.get(cid), js_by.get(cid)
        if a != b:
            mismatches.append("%s py != js: %r != %r" % (cid, a, b))
        if a is not None and a.get("valid"):
            valid_count += 1
        if case["expect"] is not None:
            expected_checked += 1
            exp = case["expect"]
            for name, got in (("py", a), ("js", b)):
                if exp["valid"]:
                    if not got.get("valid") or got.get("summary") != exp["summary"]:
                        mismatches.append("%s %s expected valid summary, got %r" % (cid, name, got))
                else:
                    if got.get("valid") or got.get("error_code") != exp["error_code"]:
                        mismatches.append("%s %s expected %s, got %r" % (cid, name, exp["error_code"], got))
    return {
        "total": len(cases),
        "valid_cases": valid_count,
        "invalid_cases": len(cases) - valid_count,
        "expected_checked": expected_checked,
        "py_vs_js_equal": len(cases) - len([m for m in mismatches if "py != js" in m]),
        "mismatches": mismatches,
        "results": py["results"],
    }


def write_internal_demo(path):
    mod = load_py_impl()
    seed = hashlib.sha256(b"cangzeng-cleanroom-internal-demo-seed").digest()
    seed2 = hashlib.sha256(b"cangzeng-cleanroom-internal-demo-seed-2").digest()
    events = build_base_ledger(mod, seed, seed2)["events"]
    task, submission, receipt, verdict = events[1], events[2], events[3], events[4]
    cases = [
        {
            "id": "D01-internal-pass",
            "kind": "internal-demo",
            "title": "Internal self-run full lifecycle (fresh key, not external acceptance)",
            "events": events,
            "expect": {
                "valid": True,
                "summary": {
                    "ledger_id": "cleanroom-internal-demo", "events": 5, "active_key_id": "key:delta",
                    "task_ids": ["task-fuzz-001"], "submission_ids": ["sub-fuzz-001"],
                    "receipt_ids": ["receipt-fuzz-001"], "verdict_ids": ["verdict-fuzz-001"],
                    "active_verdicts": {"sub-fuzz-001": {"verdict_id": "verdict-fuzz-001", "result": "PASS"}},
                    "revoked_event_hashes": [], "migrations": [],
                },
            },
        },
    ]
    doc = {
        "spec": "cangzeng.kernel.conformance/v0",
        "note": "Internal self-generated lifecycle demo only; not an external task trial.",
        "vectors": cases,
    }
    Path(path).write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--report")
    parser.add_argument("--write-demo")
    args = parser.parse_args(argv)

    py_self, js_self = run_selftests()
    frozen = compare_frozen()
    synthetic = compare_synthetic()
    all_mismatches = list(frozen["mismatches"]) + list(synthetic["mismatches"])
    ok = (
        py_self.endswith("PASS")
        and js_self.endswith("PASS")
        and not frozen["mismatches"]
        and not synthetic["mismatches"]
    )
    print("PY_SELFTEST %s" % ("PASS" if py_self.endswith("PASS") else "FAIL"))
    print("JS_SELFTEST %s" % ("PASS" if js_self.endswith("PASS") else "FAIL"))
    print("FROZEN_VECTORS total=%d py_vs_expect=%d/%d js_vs_expect=%d/%d py_vs_js=%d/%d" % (
        frozen["total"], frozen["py_matches_expect"], frozen["total"],
        frozen["js_matches_expect"], frozen["total"], frozen["py_vs_js_equal"], frozen["total"],
    ))
    print("SYNTHETIC total=%d valid=%d invalid=%d expected_checked=%d py_vs_js=%d/%d" % (
        synthetic["total"], synthetic["valid_cases"], synthetic["invalid_cases"],
        synthetic["expected_checked"], synthetic["py_vs_js_equal"], synthetic["total"],
    ))
    if all_mismatches:
        for m in all_mismatches[:20]:
            print("MISMATCH %s" % m)
    print("DIFF_TEST %s" % ("PASS" if ok else "FAIL"))

    if args.write_demo:
        write_internal_demo(args.write_demo)
        print("WROTE_DEMO %s" % args.write_demo)

    if args.report:
        report = {
            "schema": "cangzeng.kernel.cleanroom-report/v0",
            "label": "internal cross-implementation validation; not external clean-room audit or external task trial",
            "generated_at_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "sha256": {
                "spec": sha256_file(SPEC),
                "vectors": sha256_file(VECTORS),
                "py_impl": sha256_file(PY_IMPL),
                "js_impl": sha256_file(JS_IMPL),
                "harness": sha256_file(Path(__file__).resolve()),
            },
            "selftests": {
                "py": "PASS" if py_self.endswith("PASS") else "FAIL",
                "js": "PASS" if js_self.endswith("PASS") else "FAIL",
            },
            "frozen_vectors": {
                "total": frozen["total"],
                "py_matches_expect": frozen["py_matches_expect"],
                "js_matches_expect": frozen["js_matches_expect"],
                "py_vs_js_equal": frozen["py_vs_js_equal"],
                "mismatches": frozen["mismatches"],
            },
            "synthetic": {
                "total": synthetic["total"],
                "valid_cases": synthetic["valid_cases"],
                "invalid_cases": synthetic["invalid_cases"],
                "expected_checked": synthetic["expected_checked"],
                "py_vs_js_equal": synthetic["py_vs_js_equal"],
                "mismatches": synthetic["mismatches"],
            },
            "ok": ok,
        }
        Path(args.report).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("WROTE_REPORT %s" % args.report)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
