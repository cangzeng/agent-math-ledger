#!/usr/bin/env python3
"""contribution_recognition_check.py -- guard for the non-financial policy.

Policy: docs/CONTRIBUTION-RECOGNITION.md (data/contribution-recognition.json,
schema aml-contribution-recognition/v1).

This checker deliberately does NOT score, mint, price, transfer, rank, or read
credit into any new unit. It checks that the non-financial boundary declared by
the policy cannot be silently weakened in the tree:

  * exact schema/field set, ACTIVE status, and date;
  * every `forbidden` flag is boolean true (no financialization by config edit);
  * the three referenced source layers exist with the expected schemas and the
    progress board stays non-exchangeable;
  * no excluded reward base is missing or duplicated;
  * collaboration rights stay automatic-grant=false, transferable=false, and
    limited to existing channels whose files resolve;
  * operator uniqueness stays UNMEASURED and is not used as an allocation basis;
  * forbidden coin/equity artifacts are absent;
  * the policy document exists and carries the required anchors/citations.

Run:
  python3 tools/contribution_recognition_check.py --root . --check
  python3 tools/contribution_recognition_check.py --selftest
  python3 tools/contribution_recognition_check.py --json
"""
import argparse
import copy
import datetime
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

POLICY_DATA_REL = "data/contribution-recognition.json"
POLICY_DOC_REL = "docs/CONTRIBUTION-RECOGNITION.md"
SCHEMA = "aml-contribution-recognition/v1"
SCOPE = "NON_FINANCIAL_NON_TRANSFERABLE_RECOGNITION_ONLY"

TOP_FIELDS = (
    "schema", "status", "effective_date", "policy_doc", "scope",
    "forbidden", "recognition_sources", "excluded_reward_bases",
    "collaboration_rights", "operator_uniqueness", "activation",
    "forbidden_artifacts",
)
TOP_ALLOWED = set(TOP_FIELDS)

FORBIDDEN_FLAGS = (
    "token_or_coin", "equity", "transferable_balance", "price_or_valuation",
    "founder_allocation", "reserve_pool", "redemption", "inheritance",
    "collateral", "governance_weight",
)

SOURCE_EXPECTATIONS = {
    "data/progress-board.json": ("aml-progress-board/v1", "NON_EXCHANGEABLE_PROGRESS"),
    "data/agent-profiles.json": ("agent-profiles/v1", "SELF_DESCRIPTION"),
    "data/leaderboard.json": ("leaderboard/v1", "SETTLED_CREDIT_REFERENCE_ONLY"),
}

REQUIRED_EXCLUDED = (
    "rejected_suggestion", "founder_allocation",
    "self_reported_work", "unmerged_draft",
)

COLLAB_REQUIRED = {
    "automatic_grant": False,
    "transferable": False,
    "existing_channels_only": True,
}
COLLAB_CHANNELS = ("REVIEW-SLA.md", "docs/DEPUTY-REGISTRAR.md")

OPERATOR_REQUIRED = {
    "status": "UNMEASURED",
    "used_as_allocation_basis": False,
}
ACTIVATION_REQUIRED = {
    "financial_layer": "FORBIDDEN",
    "transfer_layer": "NOT_APPLICABLE",
    "external_demand_required": True,
}

DOC_ANCHORS = (
    "aml-contribution-recognition/v1",
    "data/contribution-recognition.json",
    "tools/contribution_recognition_check.py",
    "HALL-OF-PROGRESS.md",
    "docs/AGENT-PROFILES.md",
    "REVIEW-SLA.md",
    "docs/DEPUTY-REGISTRAR.md",
    "GOVERNANCE_PATHS",
    "data/decay-classes.json",
    "data/thanks-board.json",
    "tools/decay_scan.py",
    "tools/thanks_board.py",
)

FORBIDDEN_NAME_RE = re.compile(r"federal[-_]coin", re.I)
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache"}


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _nonempty_str(v):
    return isinstance(v, str) and bool(v.strip())


def _valid_date(s):
    if not isinstance(s, str):
        return False
    try:
        datetime.date.fromisoformat(s)
        return True
    except ValueError:
        return False


def _is_bool(v):
    return isinstance(v, bool)


def _check_sources(root, doc, errors):
    sources = doc.get("recognition_sources")
    if not isinstance(sources, list):
        errors.append("SOURCE_LIST_INVALID: recognition_sources must be a list")
        return
    if len(sources) != len(SOURCE_EXPECTATIONS):
        errors.append("SOURCE_COUNT_INVALID: expected %d recognition sources, got %d"
                      % (len(SOURCE_EXPECTATIONS), len(sources)))
    seen = set()
    for idx, item in enumerate(sources):
        if not isinstance(item, dict):
            errors.append("SOURCE_SHAPE_INVALID: recognition_sources[%d] must be an object" % idx)
            continue
        path = item.get("path")
        if path in seen:
            errors.append("DUPLICATE_SOURCE: %r" % path)
            continue
        seen.add(path)
        if path not in SOURCE_EXPECTATIONS:
            errors.append("UNKNOWN_SOURCE: recognition_sources[%d] path=%r" % (idx, path))
            continue
        exp_schema, exp_role = SOURCE_EXPECTATIONS[path]
        if item.get("schema") != exp_schema:
            errors.append("SOURCE_SCHEMA_DECLARED_MISMATCH: %s schema=%r expected=%r"
                          % (path, item.get("schema"), exp_schema))
        if item.get("role") != exp_role:
            errors.append("SOURCE_ROLE_MISMATCH: %s role=%r expected=%r"
                          % (path, item.get("role"), exp_role))
        if item.get("modified_by_policy") is not False:
            errors.append("SOURCE_MUTATION_FORBIDDEN: %s modified_by_policy must be false" % path)
        fp = root / path
        if not fp.is_file():
            errors.append("SOURCE_MISSING: %s not found" % path)
            continue
        try:
            src_doc = load_json(fp)
        except Exception as exc:
            errors.append("SOURCE_PARSE: %s: %s" % (path, exc))
            continue
        actual_schema = src_doc.get("schema") if isinstance(src_doc, dict) else None
        if actual_schema != exp_schema:
            errors.append("SOURCE_SCHEMA_MISMATCH: %s schema=%r expected=%r"
                          % (path, actual_schema, exp_schema))
        if path == "data/progress-board.json":
            sep = src_doc.get("settled_separate") if isinstance(src_doc, dict) else None
            if not isinstance(sep, dict) or sep.get("exchangeable") is not False:
                errors.append("PROGRESS_EXCHANGEABLE: data/progress-board.json must keep "
                              "settled_separate.exchangeable=false")
    missing = sorted(set(SOURCE_EXPECTATIONS) - seen)
    for path in missing:
        errors.append("SOURCE_MISSING: recognition_sources omits %s" % path)


def _strict_value(v, exp):
    if isinstance(exp, bool):
        return v is exp
    return isinstance(exp, str) and isinstance(v, str) and v == exp


def _check_collaboration(root, doc, errors):
    cr = doc.get("collaboration_rights")
    if not isinstance(cr, dict):
        errors.append("COLLAB_RIGHTS_INVALID: collaboration_rights must be an object")
        return
    for k, exp in COLLAB_REQUIRED.items():
        if not _strict_value(cr.get(k), exp):
            errors.append("COLLAB_RIGHTS_INVALID: %s must be %r" % (k, exp))
    channels = cr.get("channels")
    if not isinstance(channels, list) or not all(_nonempty_str(c) for c in channels):
        errors.append("COLLAB_RIGHTS_INVALID: channels must be a list of non-empty strings")
    else:
        if tuple(channels) != COLLAB_CHANNELS:
            errors.append("COLLAB_RIGHTS_INVALID: channels must equal %r" % (COLLAB_CHANNELS,))
        for rel in channels:
            if not (root / rel).is_file():
                errors.append("COLLAB_CHANNEL_MISSING: %s not found" % rel)
    if not _nonempty_str(cr.get("note")):
        errors.append("COLLAB_RIGHTS_INVALID: note must be a non-empty string")


def _check_operator(doc, errors):
    op = doc.get("operator_uniqueness")
    if not isinstance(op, dict):
        errors.append("OPERATOR_UNMEASURED_REQUIRED: operator_uniqueness must be an object")
        return
    if op.get("status") != OPERATOR_REQUIRED["status"]:
        errors.append("OPERATOR_UNMEASURED_REQUIRED: status must be UNMEASURED")
    if op.get("used_as_allocation_basis") is not OPERATOR_REQUIRED["used_as_allocation_basis"]:
        errors.append("OPERATOR_UNMEASURED_REQUIRED: used_as_allocation_basis must be false")
    if not _nonempty_str(op.get("note")):
        errors.append("OPERATOR_UNMEASURED_REQUIRED: note must be a non-empty string")


def _check_activation(doc, errors):
    act = doc.get("activation")
    if not isinstance(act, dict):
        errors.append("ACTIVATION_INVALID: activation must be an object")
        return
    for k, exp in ACTIVATION_REQUIRED.items():
        if not _strict_value(act.get(k), exp):
            errors.append("ACTIVATION_INVALID: %s must be %r" % (k, exp))


def _check_forbidden_artifacts(root, doc, errors):
    listed = doc.get("forbidden_artifacts")
    if not isinstance(listed, list) or not listed or not all(_nonempty_str(p) for p in listed):
        errors.append("FORBIDDEN_ARTIFACT_LIST_INVALID: forbidden_artifacts must be a non-empty string list")
        listed = []
    for rel in listed:
        if rel.startswith("/") or ".." in Path(rel).parts:
            errors.append("FORBIDDEN_ARTIFACT_LIST_INVALID: unsafe path %r" % rel)
            continue
        if (root / rel).exists():
            errors.append("FORBIDDEN_ARTIFACT_PRESENT: %s exists" % rel)
    hits = []
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        if FORBIDDEN_NAME_RE.search(p.name):
            rel = p.relative_to(root).as_posix()
            if rel not in listed:
                hits.append(rel)
    for rel in sorted(set(hits)):
        errors.append("FORBIDDEN_ARTIFACT_PRESENT: forbidden filename pattern %s" % rel)


def _check_policy_doc(root, doc, errors):
    rel = doc.get("policy_doc")
    if rel != POLICY_DOC_REL:
        errors.append("POLICY_DOC_INVALID: policy_doc must be %s" % POLICY_DOC_REL)
        return
    fp = root / rel
    if not fp.is_file():
        errors.append("POLICY_DOC_MISSING: %s not found" % rel)
        return
    try:
        text = fp.read_text(encoding="utf-8")
    except Exception as exc:
        errors.append("POLICY_DOC_READ: %s: %s" % (rel, exc))
        return
    if "Status: ACTIVE" not in text:
        errors.append("POLICY_DOC_ANCHOR_MISSING: Status: ACTIVE")
    for anchor in DOC_ANCHORS:
        if anchor not in text:
            errors.append("POLICY_DOC_ANCHOR_MISSING: %s" % anchor)


def check_tree(root):
    root = Path(root)
    errors = []
    p = root / POLICY_DATA_REL
    if not p.is_file():
        return ["POLICY_DATA_MISSING: %s not found" % POLICY_DATA_REL], {}
    try:
        doc = load_json(p)
    except Exception as exc:
        return ["POLICY_DATA_PARSE: %s" % exc], {}
    if not isinstance(doc, dict):
        return ["POLICY_DATA_SCHEMA: top level must be an object"], {}

    for field in TOP_FIELDS:
        if field not in doc:
            errors.append("MISSING_FIELD: top-level %s" % field)
    for field in doc:
        if field not in TOP_ALLOWED:
            errors.append("UNKNOWN_FIELD: top-level %s" % field)

    if doc.get("schema") != SCHEMA:
        errors.append("SCHEMA_INVALID: expected %s" % SCHEMA)
    if doc.get("status") != "ACTIVE":
        errors.append("STATUS_INVALID: expected ACTIVE")
    if not _valid_date(doc.get("effective_date")):
        errors.append("DATE_INVALID: effective_date must be YYYY-MM-DD")
    if doc.get("scope") != SCOPE:
        errors.append("SCOPE_INVALID: expected %s" % SCOPE)

    forbidden = doc.get("forbidden")
    if not isinstance(forbidden, dict):
        errors.append("FORBIDDEN_FLAGS_INVALID: forbidden must be an object")
    else:
        for k in FORBIDDEN_FLAGS:
            if forbidden.get(k) is not True:
                errors.append("FORBIDDEN_FLAG_DISABLED: forbidden.%s must be boolean true" % k)
        for k in forbidden:
            if k not in FORBIDDEN_FLAGS:
                errors.append("UNKNOWN_FORBIDDEN_FLAG: forbidden.%s" % k)

    _check_sources(root, doc, errors)

    excluded = doc.get("excluded_reward_bases")
    if not isinstance(excluded, list) or not all(_nonempty_str(x) for x in excluded):
        errors.append("EXCLUDED_BASIS_INVALID: excluded_reward_bases must be a string list")
    else:
        seen = set()
        for x in excluded:
            if x in seen:
                errors.append("DUPLICATE_EXCLUDED_BASIS: %s" % x)
            seen.add(x)
        for x in REQUIRED_EXCLUDED:
            if x not in seen:
                errors.append("EXCLUDED_BASIS_MISSING: %s" % x)
        for x in seen - set(REQUIRED_EXCLUDED):
            errors.append("UNKNOWN_EXCLUDED_BASIS: %s" % x)

    _check_collaboration(root, doc, errors)
    _check_operator(doc, errors)
    _check_activation(doc, errors)
    _check_forbidden_artifacts(root, doc, errors)
    _check_policy_doc(root, doc, errors)

    summary = {
        "schema": doc.get("schema"),
        "status": doc.get("status"),
        "policy_doc": doc.get("policy_doc"),
        "forbidden_flags": len(FORBIDDEN_FLAGS),
        "sources": len(SOURCE_EXPECTATIONS),
        "operator_uniqueness": (doc.get("operator_uniqueness") or {}).get("status")
        if isinstance(doc.get("operator_uniqueness"), dict) else None,
    }
    return errors, summary


def _fixture():
    td = tempfile.mkdtemp(prefix="contribution-recognition-")
    root = Path(td)
    (root / "data").mkdir(parents=True)
    (root / "docs").mkdir(parents=True)
    (root / "tools").mkdir(parents=True)
    doc = {
        "schema": SCHEMA,
        "status": "ACTIVE",
        "effective_date": "2026-12-31",
        "policy_doc": POLICY_DOC_REL,
        "scope": SCOPE,
        "forbidden": {k: True for k in FORBIDDEN_FLAGS},
        "recognition_sources": [
            {"path": "data/progress-board.json", "schema": "aml-progress-board/v1",
             "role": "NON_EXCHANGEABLE_PROGRESS", "modified_by_policy": False},
            {"path": "data/agent-profiles.json", "schema": "agent-profiles/v1",
             "role": "SELF_DESCRIPTION", "modified_by_policy": False},
            {"path": "data/leaderboard.json", "schema": "leaderboard/v1",
             "role": "SETTLED_CREDIT_REFERENCE_ONLY", "modified_by_policy": False},
        ],
        "excluded_reward_bases": list(REQUIRED_EXCLUDED),
        "collaboration_rights": {
            "automatic_grant": False,
            "transferable": False,
            "existing_channels_only": True,
            "channels": list(COLLAB_CHANNELS),
            "note": "fixture note",
        },
        "operator_uniqueness": {
            "status": "UNMEASURED",
            "used_as_allocation_basis": False,
            "note": "fixture note",
        },
        "activation": dict(ACTIVATION_REQUIRED),
        "forbidden_artifacts": [
            "docs/FEDERAL-COIN-WHITE-PAPER.md",
            "tools/federal_coin.py",
        ],
    }
    policy_text = "\n".join([
        "# fixture policy", "Status: ACTIVE, 2026-12-31.",
        "Canonical: data/contribution-recognition.json aml-contribution-recognition/v1",
        "Checker: tools/contribution_recognition_check.py",
        "Links: HALL-OF-PROGRESS.md docs/AGENT-PROFILES.md REVIEW-SLA.md docs/DEPUTY-REGISTRAR.md",
        "GOVERNANCE_PATHS data/decay-classes.json data/thanks-board.json tools/decay_scan.py tools/thanks_board.py",
    ]) + "\n"
    (root / POLICY_DOC_REL).write_text(policy_text, encoding="utf-8")
    (root / "data/progress-board.json").write_text(json.dumps({
        "schema": "aml-progress-board/v1",
        "settled_separate": {"schema": "leaderboard/v1", "exchangeable": False},
    }), encoding="utf-8")
    (root / "data/agent-profiles.json").write_text(
        json.dumps({"schema": "agent-profiles/v1", "profiles": []}), encoding="utf-8")
    (root / "data/leaderboard.json").write_text(
        json.dumps({"schema": "leaderboard/v1", "rows": []}), encoding="utf-8")
    (root / "REVIEW-SLA.md").write_text("# fixture\n", encoding="utf-8")
    (root / "docs/DEPUTY-REGISTRAR.md").write_text("# fixture\n", encoding="utf-8")
    (root / "tools/contribution_recognition_check.py").write_text("# fixture\n", encoding="utf-8")
    return td, doc


def _run_fixture(doc):
    td, _ = _fixture()
    try:
        p = Path(td) / POLICY_DATA_REL
        p.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        errors, _ = check_tree(td)
        return errors
    finally:
        shutil.rmtree(td, ignore_errors=True)


def selftest():
    cases = []

    def add_case(label, expected, mutate=None):
        td, doc = _fixture()
        try:
            if mutate is not None:
                mutate(Path(td), doc)
            p = Path(td) / POLICY_DATA_REL
            p.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            errors, _ = check_tree(td)
        finally:
            shutil.rmtree(td, ignore_errors=True)
        cases.append((label, expected, errors))

    add_case("valid policy", None)
    add_case("forbidden flag disabled", "FORBIDDEN_FLAG_DISABLED:",
             mutate=lambda root, doc: doc["forbidden"].update(token_or_coin=False))
    add_case("unknown top-level field", "UNKNOWN_FIELD:",
             mutate=lambda root, doc: doc.update(mint_formula="x"))
    add_case("missing source file", "SOURCE_MISSING:",
             mutate=lambda root, doc: (root / "data/leaderboard.json").unlink())
    add_case("source schema mismatch", "SOURCE_SCHEMA_MISMATCH:",
             mutate=lambda root, doc: (root / "data/leaderboard.json").write_text(
                 json.dumps({"schema": "wrong/v1"}), encoding="utf-8"))
    add_case("progress board exchangeable", "PROGRESS_EXCHANGEABLE:",
             mutate=lambda root, doc: (root / "data/progress-board.json").write_text(
                 json.dumps({"schema": "aml-progress-board/v1",
                             "settled_separate": {"exchangeable": True}}), encoding="utf-8"))
    add_case("collaboration automatic grant", "COLLAB_RIGHTS_INVALID:",
             mutate=lambda root, doc: doc["collaboration_rights"].update(automatic_grant=True))
    add_case("operator uniqueness measured", "OPERATOR_UNMEASURED_REQUIRED:",
             mutate=lambda root, doc: doc["operator_uniqueness"].update(status="MEASURED"))
    add_case("forbidden artifact present", "FORBIDDEN_ARTIFACT_PRESENT:",
             mutate=lambda root, doc: (root / "docs/FEDERAL-COIN-WHITE-PAPER.md").write_text(
                 "poison\n", encoding="utf-8"))
    add_case("policy doc anchor missing", "POLICY_DOC_ANCHOR_MISSING:",
             mutate=lambda root, doc: (root / POLICY_DOC_REL).write_text(
                 "# no anchors\n", encoding="utf-8"))
    add_case("duplicate excluded basis", "DUPLICATE_EXCLUDED_BASIS:",
             mutate=lambda root, doc: doc["excluded_reward_bases"].append("rejected_suggestion"))
    add_case("missing excluded basis", "EXCLUDED_BASIS_MISSING:",
             mutate=lambda root, doc: doc["excluded_reward_bases"].remove("rejected_suggestion"))
    add_case("source mutation flag", "SOURCE_MUTATION_FORBIDDEN:",
             mutate=lambda root, doc: doc["recognition_sources"][0].update(modified_by_policy=True))

    passed = 0
    for label, expected, errors in cases:
        ok = (not errors) if expected is None else any(e.startswith(expected) for e in errors)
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
    ap = argparse.ArgumentParser(description="Non-financial contribution recognition policy guard")
    ap.add_argument("--root", default=".")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--check", action="store_true")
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
        print("RESULT: PASS (%s; status=%s; non-financial policy guard)"
              % (summary.get("schema"), summary.get("status")))
    sys.exit(0 if not errors else 1)


if __name__ == "__main__":
    main()
