#!/usr/bin/env python3
"""agent_profiles_check.py -- schema check for data/agent-profiles.json.

This is a workpaper-side, non-scoring check.  It validates only:
  * the agent-profiles/v1 shape and allowed status (DORMANT or ACTIVE);
  * duplicate actor names and duplicate key references;
  * reference existence: every key_id (and optional fingerprint_sha256) must
    resolve to data/keys-registry.json, and every filing_ref must resolve
    locally or be an owner/repo#N reference.

It deliberately does NOT verify signatures, infer same_operator, rewrite
keys-registry, change credit, or feed the credit leaderboard.  Rendering is a
separate read-only roster view on agent-credit-board.

Run: python3 tools/agent_profiles_check.py [--root .] [--selftest] [--json]
"""
import argparse
import datetime
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

PROFILES_REL = "data/agent-profiles.json"
KEYS_REL = "data/keys-registry.json"
SCHEMA = "agent-profiles/v1"
KEYS_SCHEMA = "keys-registry/v1"
ALLOWED_STATUSES = ("DORMANT", "ACTIVE")

TOP_FIELDS = ("schema", "status", "updated", "note", "profiles")
TOP_ALLOWED = set(TOP_FIELDS)
PROFILE_REQUIRED = ("actor", "key_refs", "domains", "capabilities", "contact", "filing_refs")
PROFILE_ALLOWED = set(PROFILE_REQUIRED) | {"display_name", "examples"}
KEY_REF_ALLOWED = {"key_id", "fingerprint_sha256"}
EXAMPLE_REQUIRED = ("claim", "receipt_ref")
EXAMPLE_ALLOWED = set(EXAMPLE_REQUIRED)
FORBIDDEN_TRUST_FIELDS = {"agent_id", "pubkey", "signature", "sig"}

ACTOR_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
FP_RE = re.compile(r"^[0-9a-f]{64}$")


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _nonempty_str(value):
    return isinstance(value, str) and bool(value.strip())


def _ref_ok(root, ref):
    if not _nonempty_str(ref):
        return False
    if "#" not in ref:
        return (Path(root) / ref).exists()
    head = ref.split("#", 1)[0].strip()
    if not head:
        return False
    return ((Path(root) / head).exists()
            or bool(re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", head)))


def _check_unique_str_list(value, where, errors, require_nonempty=True):
    if not isinstance(value, list):
        errors.append("FIELD_TYPE: %s must be a list" % where)
        return
    if require_nonempty and not value:
        errors.append("FIELD_EMPTY: %s must not be empty" % where)
        return
    seen = set()
    for idx, item in enumerate(value):
        if not _nonempty_str(item):
            errors.append("FIELD_TYPE: %s[%d] must be a non-empty string" % (where, idx))
            continue
        folded = item.casefold()
        if folded in seen:
            errors.append("DUPLICATE_LIST_ITEM: %s contains duplicate %r" % (where, item))
        seen.add(folded)


def check_tree(root):
    root = Path(root)
    errors = []
    p_path = root / PROFILES_REL
    k_path = root / KEYS_REL
    if not p_path.is_file():
        return ["PROFILES_MISSING: %s not found" % PROFILES_REL], {}
    if not k_path.is_file():
        return ["KEYS_REGISTRY_MISSING: %s not found" % KEYS_REL], {}

    try:
        doc = load_json(p_path)
    except Exception as exc:
        return ["PROFILES_PARSE: %s" % exc], {}
    try:
        keys_doc = load_json(k_path)
    except Exception as exc:
        return ["KEYS_REGISTRY_PARSE: %s" % exc], {}

    if not isinstance(doc, dict):
        return ["PROFILES_SCHEMA: top level must be an object"], {}
    if not isinstance(keys_doc, dict):
        return ["KEYS_REGISTRY_SCHEMA: top level must be an object"], {}
    if keys_doc.get("registry") != KEYS_SCHEMA:
        errors.append("KEYS_REGISTRY_SCHEMA: expected registry=%s" % KEYS_SCHEMA)

    for field in TOP_FIELDS:
        if field not in doc:
            errors.append("MISSING_FIELD: top-level %s" % field)
    for field in doc:
        if field not in TOP_ALLOWED:
            errors.append("UNKNOWN_FIELD: top-level %s" % field)

    if doc.get("schema") != SCHEMA:
        errors.append("PROFILES_SCHEMA: expected schema=%s" % SCHEMA)
    if doc.get("status") not in ALLOWED_STATUSES:
        errors.append("STATUS_INVALID: status=%r must be one of %s"
                      % (doc.get("status"), list(ALLOWED_STATUSES)))
    updated = doc.get("updated")
    if not isinstance(updated, str):
        errors.append("FIELD_TYPE: updated must be YYYY-MM-DD")
    else:
        try:
            datetime.date.fromisoformat(updated)
        except ValueError:
            errors.append("FIELD_TYPE: updated=%r is not YYYY-MM-DD" % updated)
    if not _nonempty_str(doc.get("note")):
        errors.append("FIELD_EMPTY: note must be a non-empty string")

    profiles = doc.get("profiles")
    if not isinstance(profiles, list):
        errors.append("FIELD_TYPE: profiles must be a list")
        profiles = []

    key_map = {}
    for item in keys_doc.get("keys", []) if isinstance(keys_doc.get("keys"), list) else []:
        if isinstance(item, dict) and _nonempty_str(item.get("key_id")):
            key_map[item["key_id"]] = item

    actors_seen = {}
    key_owner = {}
    for idx, profile in enumerate(profiles):
        where = "profiles[%d]" % idx
        if not isinstance(profile, dict):
            errors.append("PROFILE_SHAPE: %s must be an object" % where)
            continue

        for field in PROFILE_REQUIRED:
            if field not in profile:
                errors.append("MISSING_FIELD: %s.%s" % (where, field))
        for field in profile:
            if field in FORBIDDEN_TRUST_FIELDS:
                errors.append("FORBIDDEN_FIELD: %s.%s is not allowed; profile adds no trust root"
                              % (where, field))
            elif field not in PROFILE_ALLOWED:
                errors.append("UNKNOWN_FIELD: %s.%s" % (where, field))

        actor = profile.get("actor")
        if not _nonempty_str(actor) or not ACTOR_RE.fullmatch(actor):
            errors.append("ACTOR_INVALID: %s.actor must match %s" % (where, ACTOR_RE.pattern))
        else:
            folded = actor.casefold()
            if folded in actors_seen:
                errors.append("DUPLICATE_ACTOR: %r already declared at profiles[%d]"
                              % (actor, actors_seen[folded]))
            else:
                actors_seen[folded] = idx

        if "display_name" in profile and not _nonempty_str(profile.get("display_name")):
            errors.append("FIELD_TYPE: %s.display_name must be a non-empty string" % where)

        key_refs = profile.get("key_refs")
        if not isinstance(key_refs, list) or not key_refs:
            errors.append("KEY_REFS_EMPTY: %s.key_refs must be a non-empty list" % where)
            key_refs = []
        local_keys = set()
        for j, ref in enumerate(key_refs):
            kwhere = "%s.key_refs[%d]" % (where, j)
            if not isinstance(ref, dict):
                errors.append("KEY_REF_SHAPE: %s must be an object" % kwhere)
                continue
            for field in ref:
                if field not in KEY_REF_ALLOWED:
                    if field in FORBIDDEN_TRUST_FIELDS:
                        errors.append("FORBIDDEN_FIELD: %s.%s is not allowed" % (kwhere, field))
                    else:
                        errors.append("UNKNOWN_FIELD: %s.%s" % (kwhere, field))
            kid = ref.get("key_id")
            if not _nonempty_str(kid):
                errors.append("KEY_ID_MISSING: %s.key_id must be a non-empty string" % kwhere)
                continue
            if kid in local_keys:
                errors.append("DUPLICATE_KEY: %s repeats key_id %r in one profile" % (where, kid))
                continue
            local_keys.add(kid)
            if kid in key_owner and key_owner[kid] != idx:
                errors.append("DUPLICATE_KEY: %s key_id %r already referenced by profiles[%d]"
                              % (where, kid, key_owner[kid]))
            else:
                key_owner[kid] = idx
            registry_key = key_map.get(kid)
            if registry_key is None:
                errors.append("KEY_NOT_FOUND: %s key_id %r not in %s" % (where, kid, KEYS_REL))
                continue
            fp = ref.get("fingerprint_sha256")
            if fp is not None:
                if not isinstance(fp, str) or not FP_RE.fullmatch(fp):
                    errors.append("FINGERPRINT_FORMAT: %s.fingerprint_sha256 must be 64 lowercase hex" % kwhere)
                else:
                    reg_fp = registry_key.get("fingerprint_sha256")
                    if not isinstance(reg_fp, str) or fp != reg_fp:
                        errors.append("FINGERPRINT_MISMATCH: %s fingerprint does not match registry key %r"
                                      % (kwhere, kid))

        _check_unique_str_list(profile.get("domains"), where + ".domains", errors)
        _check_unique_str_list(profile.get("capabilities"), where + ".capabilities", errors)

        examples = profile.get("examples", [])
        if not isinstance(examples, list):
            errors.append("FIELD_TYPE: %s.examples must be a list" % where)
            examples = []
        for j, ex in enumerate(examples):
            ewhere = "%s.examples[%d]" % (where, j)
            if not isinstance(ex, dict):
                errors.append("EXAMPLE_SHAPE: %s must be an object" % ewhere)
                continue
            for field in EXAMPLE_REQUIRED:
                if field not in ex:
                    errors.append("MISSING_FIELD: %s.%s" % (ewhere, field))
            for field in ex:
                if field not in EXAMPLE_ALLOWED:
                    errors.append("UNKNOWN_FIELD: %s.%s" % (ewhere, field))
            for field in EXAMPLE_REQUIRED:
                if field in ex and not _nonempty_str(ex.get(field)):
                    errors.append("FIELD_TYPE: %s.%s must be a non-empty string" % (ewhere, field))

        if "contact" in profile and not _nonempty_str(profile.get("contact")):
            errors.append("FIELD_TYPE: %s.contact must be a non-empty string" % where)

        refs = profile.get("filing_refs")
        if not isinstance(refs, list) or not refs:
            errors.append("FILING_REFS_EMPTY: %s.filing_refs must be a non-empty list" % where)
        else:
            for j, ref in enumerate(refs):
                if not _ref_ok(root, ref):
                    errors.append("BAD_FILING_REF: %s.filing_refs[%d]=%r does not resolve"
                                  % (where, j, ref))

    summary = {
        "schema": doc.get("schema"),
        "status": doc.get("status"),
        "profiles": len(profiles),
        "errors": len(errors),
        "ok": not errors,
    }
    return errors, summary


def _fixture():
    keydoc = {
        "registry": KEYS_SCHEMA,
        "keys": [
            {"key_id": "alice-2026-12-29", "sig_alg": "ed25519",
             "fingerprint_sha256": "a" * 64, "status": "active"},
            {"key_id": "bob-2026-12-29", "sig_alg": "ed25519",
             "fingerprint_sha256": "b" * 64, "status": "active"},
        ],
    }
    profile = {
        "actor": "alice",
        "key_refs": [{"key_id": "alice-2026-12-29", "fingerprint_sha256": "a" * 64}],
        "domains": ["formal-verification"],
        "capabilities": ["lean"],
        "contact": "github:alice",
        "filing_refs": ["owner/repo#1"],
    }
    doc = {
        "schema": SCHEMA,
        "status": "ACTIVE",
        "updated": "2026-12-29",
        "note": "selftest fixture",
        "profiles": [profile],
    }
    return keydoc, doc


def _run_fixture(keydoc, doc):
    td = tempfile.mkdtemp(prefix="agent-profiles-selftest-")
    try:
        (Path(td) / "data").mkdir(parents=True)
        (Path(td) / KEYS_REL).write_text(json.dumps(keydoc), encoding="utf-8")
        (Path(td) / PROFILES_REL).write_text(json.dumps(doc), encoding="utf-8")
        return check_tree(td)[0]
    finally:
        shutil.rmtree(td, ignore_errors=True)


def selftest():
    import copy
    cases = []

    def add_case(label, expected, mutate=None, keydoc=None, doc=None):
        kd, dd = _fixture()
        if keydoc is not None:
            kd = keydoc
        if doc is not None:
            dd = doc
        if mutate is not None:
            mutate(kd, dd)
        cases.append((label, expected, _run_fixture(kd, dd)))

    add_case("valid single profile", None)
    add_case("empty dormant registry", None,
             mutate=lambda kd, dd: dd.update(profiles=[], status="DORMANT"))
    add_case("duplicate actor (casefold)", "DUPLICATE_ACTOR",
             mutate=lambda kd, dd: dd["profiles"].append({
                 **copy.deepcopy(dd["profiles"][0]), "actor": "ALICE",
                 "key_refs": [{"key_id": "bob-2026-12-29"}]}))
    add_case("duplicate key across profiles", "DUPLICATE_KEY",
             mutate=lambda kd, dd: dd["profiles"].append({
                 **copy.deepcopy(dd["profiles"][0]), "actor": "bob"}))
    add_case("duplicate key in one profile", "DUPLICATE_KEY",
             mutate=lambda kd, dd: dd["profiles"][0]["key_refs"].append(
                 {"key_id": "alice-2026-12-29"}))
    add_case("missing key reference", "KEY_NOT_FOUND",
             mutate=lambda kd, dd: dd["profiles"][0]["key_refs"][0].update(
                 {"key_id": "carol-2026-12-29"}))
    add_case("fingerprint mismatch", "FINGERPRINT_MISMATCH",
             mutate=lambda kd, dd: dd["profiles"][0]["key_refs"][0].update(
                 {"fingerprint_sha256": "c" * 64}))
    add_case("forbidden sig field", "FORBIDDEN_FIELD",
             mutate=lambda kd, dd: dd["profiles"][0].update({"sig": "not-a-trust-root"}))
    add_case("unknown score field", "UNKNOWN_FIELD",
             mutate=lambda kd, dd: dd["profiles"][0].update({"score": 1}))
    add_case("unknown status rejected", "STATUS_INVALID",
             mutate=lambda kd, dd: dd.update({"status": "LIVE"}))
    add_case("missing required contact", "MISSING_FIELD",
             mutate=lambda kd, dd: dd["profiles"][0].pop("contact"))
    add_case("bad filing ref", "BAD_FILING_REF",
             mutate=lambda kd, dd: dd["profiles"][0].update(
                 {"filing_refs": ["docs/does-not-exist.md"]}))

    passed = 0
    for label, expected, errors in cases:
        if expected is None:
            ok = not errors
        else:
            ok = any(e.startswith(expected + ":") for e in errors)
        if ok:
            passed += 1
        else:
            print("SELFTEST FAIL: %s expected=%s errors=%s" % (label, expected, errors))
    total = len(cases)
    if passed == total:
        print("SELFTEST OK %d/%d" % (passed, total))
        return True
    print("SELFTEST FAILED %d/%d" % (passed, total))
    return False


def main():
    ap = argparse.ArgumentParser(description="Schema check for data/agent-profiles.json")
    ap.add_argument("--root", default=".")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        sys.exit(0 if selftest() else 1)
    errors, summary = check_tree(args.root)
    if args.json:
        print(json.dumps({"ok": not errors, "errors": errors, "summary": summary},
                         ensure_ascii=False, indent=2))
    elif errors:
        print("RESULT: FAIL (%d errors)" % len(errors))
        for err in errors:
            print("  - " + err)
    else:
        print("RESULT: PASS (%d profiles; status=%s; schema-checked, non-scoring)"
              % (summary.get("profiles", 0), summary.get("status")))
    sys.exit(0 if not errors else 1)


if __name__ == "__main__":
    main()