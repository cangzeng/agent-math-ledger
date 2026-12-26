#!/usr/bin/env python3
"""custody_check.py — map submissions to key custody and enforce the 2027-01-01 flag rule.

Read-only.  It never rewrites historical judge.json files.  For every submission it derives
custody_class / custody_flag from data/keys-registry.json, prints a compact summary, and
checks that a judge.json which already declares custody_flag agrees with the registry.
For submissions judged on or after 2027-01-01T00:00:00Z using a non-self_held key, a
missing custody_flag is an error.

Run: python3 tools/custody_check.py [--root .] [--selftest] [--json]
"""
import argparse
import copy
import datetime
import json
import os
import shutil
import sys
import tempfile

EFFECTIVE_FROM = "2027-01-01T00:00:00Z"
CLASSES = ("self_held", "registrar_custodial", "platform_account", "reserved", "unverified")


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def keys_for_actor(actor, doc):
    return [k for k in doc.get("keys", []) if str(k.get("key_id", "")).startswith(str(actor) + "-")]


def actor_class(actor, doc):
    ks = keys_for_actor(actor, doc)
    if not ks:
        return "unverified"
    if any(k.get("custody_class") == "registrar_custodial"
           or k.get("git_custody_registrar") is True
           or k.get("held_on_registrar_hardware") is True for k in ks):
        return "registrar_custodial"
    if any(k.get("sig_alg") == "ed25519" and k.get("custody_class") == "self_held"
           and k.get("held_on_registrar_hardware") is False for k in ks):
        return "self_held"
    if any(k.get("sig_alg") == "account:github" for k in ks):
        return "platform_account"
    return "unverified"


def classify_origin(origin, doc):
    fp = origin.get("ed25519_fingerprint")
    if fp:
        for k in doc.get("keys", []):
            if k.get("fingerprint_sha256") == fp:
                cc = k.get("custody_class") or "unverified"
                if k.get("held_on_registrar_hardware") is True:
                    return "registrar_custodial", True, k.get("key_id", "")
                return cc, cc != "self_held", k.get("key_id", "")
        return "unverified", True, ""
    actor = origin.get("submitter") or origin.get("agent")
    if actor:
        cc = actor_class(actor, doc)
        ks = [k.get("key_id", "") for k in keys_for_actor(actor, doc)]
        return cc, cc != "self_held", ",".join(ks)
    return "unverified", True, ""


def parse_ts(s):
    if not s:
        return None
    try:
        dt = datetime.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        return dt.astimezone(datetime.timezone.utc)
    except (ValueError, TypeError):
        return None


def collect(root):
    base = os.path.join(root, "submissions")
    out = []
    if not os.path.isdir(base):
        return out
    for cur, dirs, files in os.walk(base):
        if "origin.json" not in files:
            continue
        rel = os.path.relpath(cur, base).replace(os.sep, "/")
        origin = load_json(os.path.join(cur, "origin.json"))
        judge = None
        jp = os.path.join(cur, "judge.json")
        if os.path.isfile(jp):
            try:
                judge = load_json(jp)
            except Exception as e:  # noqa: BLE001
                out.append({"rel": rel, "error": "judge.json unreadable: %s" % e})
                continue
        out.append({"rel": rel, "origin": origin, "judge": judge})
    out.sort(key=lambda x: x["rel"])
    return out


def validate(root):
    reg_path = os.path.join(root, "data", "keys-registry.json")
    try:
        reg = load_json(reg_path)
    except Exception as e:  # noqa: BLE001
        return {"errors": ["cannot read data/keys-registry.json: %s" % e], "entries": []}
    errors, entries = [], []
    for item in collect(root):
        if item.get("error"):
            errors.append("%s: %s" % (item["rel"], item["error"]))
            continue
        origin, judge = item["origin"], item["judge"]
        cc, expected_flag, key_id = classify_origin(origin, reg)
        if cc not in CLASSES:
            cc, expected_flag = "unverified", True
        e = {"path": item["rel"], "custody_class": cc, "custody_flag": expected_flag,
             "key_id": key_id}
        if judge is not None:
            e["judge_custody_flag"] = judge.get("custody_flag")
            if "custody_flag" in judge:
                if judge.get("custody_flag") is not expected_flag:
                    errors.append("%s: judge.custody_flag=%r, expected %r from %s"
                                  % (item["rel"], judge.get("custody_flag"), expected_flag, cc))
            if "custody_class" in judge and judge.get("custody_class") != cc:
                errors.append("%s: judge.custody_class=%r, expected %r"
                              % (item["rel"], judge.get("custody_class"), cc))
            if "custody_flag" not in judge and expected_flag:
                jt = parse_ts(judge.get("judged_at") or judge.get("recorded_at"))
                eff = parse_ts(EFFECTIVE_FROM)
                if jt is not None and jt >= eff:
                    errors.append("%s: judged_at %s is on/after %s and custody_class=%s; "
                                  "judge.json must carry custody_flag: true"
                                  % (item["rel"], judge.get("judged_at"), EFFECTIVE_FROM, cc))
        entries.append(e)
    return {"errors": errors, "entries": entries}


def selftest():
    td = tempfile.mkdtemp(prefix="custody-check-")
    try:
        os.makedirs(os.path.join(td, "data"))
        reg = {"registry": "keys-registry/v1", "keys": [
            {"key_id": "self-1-2026", "sig_alg": "ed25519", "fingerprint_sha256": "a" * 64,
             "pubkey": None, "purpose": "test", "status": "active", "custody": "x",
             "custody_class": "self_held", "held_on_registrar_hardware": False,
             "registered_at": "2026-12-26", "filings": ["x"]},
            {"key_id": "cust-1-2026", "sig_alg": "ed25519", "fingerprint_sha256": "b" * 64,
             "pubkey": None, "purpose": "test", "status": "active", "custody": "x",
             "custody_class": "registrar_custodial", "held_on_registrar_hardware": True,
             "registered_at": "2026-12-26", "filings": ["x"]},
        ]}
        with open(os.path.join(td, "data", "keys-registry.json"), "w", encoding="utf-8") as f:
            json.dump(reg, f)
        cases = []
        def add_case(name, origin, judge, want_error):
            d = os.path.join(td, "submissions", name)
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, "origin.json"), "w", encoding="utf-8") as f:
                json.dump(origin, f)
            if judge is not None:
                with open(os.path.join(d, "judge.json"), "w", encoding="utf-8") as f:
                    json.dump(judge, f)
            cases.append((name, want_error))
        add_case("self-pre", {"submitter": "self-1"}, {"judged_at": "2026-12-26T00:00:00Z"},
                 False)
        add_case("cust-pre", {"submitter": "cust-1"}, {"judged_at": "2026-12-26T00:00:00Z"},
                 False)
        add_case("cust-post-missing", {"submitter": "cust-1"},
                 {"judged_at": "2027-01-02T00:00:00Z"}, True)
        add_case("cust-post-flagged", {"submitter": "cust-1"},
                 {"judged_at": "2027-01-02T00:00:00Z", "custody_flag": True}, False)
        add_case("self-wrong-flag", {"submitter": "self-1"},
                 {"judged_at": "2026-12-26T00:00:00Z", "custody_flag": True}, True)
        add_case("unknown-post", {"submitter": "nobody"},
                 {"judged_at": "2027-01-02T00:00:00Z"}, True)
        ok = True
        passed = 0
        for name, want_error in cases:
            one = tempfile.mkdtemp(prefix="custody-one-")
            try:
                shutil.copytree(os.path.join(td, "data"), os.path.join(one, "data"))
                shutil.copytree(os.path.join(td, "submissions", name),
                                os.path.join(one, "submissions", name))
                got = bool(validate(one)["errors"])
                good = got == want_error
                ok = ok and good
                passed += int(good)
                print("  %s %s" % ("PASS" if good else "FAIL", name))
            finally:
                shutil.rmtree(one, ignore_errors=True)
        print("SELFTEST %s %d/%d" % ("OK" if ok else "FAIL", passed, len(cases)))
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
        counts = {}
        for e in res["entries"]:
            counts[e["custody_class"]] = counts.get(e["custody_class"], 0) + 1
        print("custody entries=%d classes=%s" % (len(res["entries"]),
                                                 ",".join("%s:%d" % (k, counts[k]) for k in sorted(counts))))
        for e in res["errors"]:
            print("::error::" + e)
    if res["errors"]:
        print("RESULT: FAIL (%d)" % len(res["errors"]))
        return 1
    print("RESULT: custody annotations PASS (%d submissions)" % len(res["entries"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())