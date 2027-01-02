#!/usr/bin/env python3
"""Governance-diff shape gate (GOV-1).

A diff touching an explicit governance path must carry three pieces in the same
diff: an amendment receipt, an affected-rows rehash manifest, and a rollback
pointer (parent commit + inverse-patch reference).  Missing any one makes the
governance merge prose and CI rejects it.  Non-governance doc-only commits pass.

Run:
  python tools/governance_diff_check.py --root . --base origin/main
  python tools/governance_diff_check.py --selftest
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import split_merge_audit
import constraint_graph_audit as cga

CONSTRAINT_GRAPH_PATH = "data/constraint-graph.json"
CONSTRAINT_AUDIT_PATH = "data/constraint-graph-audit.json"


def valid_receipt_constraints():
    """Canonical machine readings for a receipt whose change preserves all dimensions."""
    dims = cga.default_graph_doc()["constitutional"]["priority_order"]
    return {
        "compliance_vector": {d: {"before": 1, "after": 1} for d in dims},
        "potential_drop": {"phi_before": 2, "phi_after": 1, "delta": 1},
        "merge_split_budget": {"f0": 2, "delta_energy": 1,
                               "accepted_merges": 0, "accepted_splits": 0},
    }

GOVERNANCE_PATHS = (
    "docs/CHANNEL-CONSTITUTION.md",
    "docs/CONSTITUTION.md",
    "docs/GOVERNANCE-DIFF-POLICY.md",
    "docs/RULEBOOK-v0.3.md",
    "docs/CONTRIBUTION-RECOGNITION.md",
    "docs/WAR-GAME-PROGRAM.md",
    "FIVE-BOARD-RECOGNITION.md",
    "data/five-board-recognition.json",
    "data/capability-decay.json",
    "data/capability-probes.json",
    "data/decay-classes.json",
    "data/decay-events.json",
    "data/probe-receipts.json",
    "data/thanks-board.json",
    "data/service-ledger.json",
    "data/thanks-ledger.json",
    "tools/five_board_recognition.py",
    "tools/decay_scan.py",
    "tools/thanks_board.py",
    "data/constitution-text.json",
    "data/refutation-policy.json",
    "data/lean-axiom-policy.json",
    "data/contribution-recognition.json",
    "checker/check_register_v03.py",
    "tools/governance_diff_check.py",
    "tools/constitution_text_check.py",
    "tools/refutation_check.py",
    "tools/lean_stage_check.py",
    "tools/lean_verify_ci.py",
    "tools/lean_axiom_pin_check.py",
    "tools/contribution_recognition_check.py",
    "tools/keys_registry_check.py",
    "tools/build_leaderboard.py",
    "tools/registrar_constellation_check.py",
    "tools/wargame_check.py",
    "data/registrar-constellation.json",
    "data/registrar-actions.jsonl",
    "data/registrar-actions.head.json",
    "data/registrar-actions.anchor-set.json",
    "data/constraint-graph.json",
    "data/constraint-graph-audit.json",
    "tools/constraint_graph_audit.py",
    "registry/backend-scope.json",
    "registry/gate-baseline.json",
)
# Diffs touching these governance paths must carry an explicit split/merge/
# permission-boundary declaration in the same receipt (F3).  Existing receipts
# in history are not rescanned; only the diff being checked is evaluated.
SPLIT_MERGE_SENSITIVE_PATHS = (
    "data/decay-classes.json",
    "data/capability-decay.json",
    "data/thanks-board.json",
    "data/five-board-recognition.json",
    "FIVE-BOARD-RECOGNITION.md",
    "docs/CONTRIBUTION-RECOGNITION.md",
    "tools/decay_scan.py",
    "tools/thanks_board.py",
    "tools/governance_diff_check.py",
    "tools/five_board_recognition.py",
)
RECEIPT_BEGIN = "<!-- GOVERNANCE-RECEIPT-BEGIN -->"
RECEIPT_END = "<!-- GOVERNANCE-RECEIPT-END -->"
ROWS_SCHEMA = "aml-governance-affected-rows/v1"
HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
CHANGE_LANES = ("PARAMETER_ONLY", "STRUCTURAL", "HYBRID")
PLACEHOLDER_RX = re.compile(r"\b(?:TBD|TODO|FIXME)\b|placeholder|占位符|date\s+per\s+the\s+rulebook|待补", re.I)


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def git(root, *args):
    proc = subprocess.run(["git", "-C", str(root)] + list(args),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if proc.returncode != 0:
        raise RuntimeError("git %s failed: %s" % (" ".join(args), proc.stderr.decode("utf-8", "replace").strip()))
    return proc.stdout.decode("utf-8", "replace")


def is_ancestor(root, ancestor, descendant):
    proc = subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", ancestor, descendant],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    return proc.returncode == 0


def changed_files(root, base):
    out = git(root, "diff", "--name-only", "%s...HEAD" % base)
    return [line.strip() for line in out.splitlines() if line.strip()]


def parse_receipt(text):
    pattern = re.compile(
        re.escape(RECEIPT_BEGIN) + r"\s*```(?:json)?\s*(.*?)\s*```\s*" + re.escape(RECEIPT_END),
        re.S,
    )
    m = pattern.search(text)
    if not m:
        raise ValueError("missing fenced JSON receipt block")
    return json.loads(m.group(1))


def validate_lane(doc, root, changed, receipt_text):
    """Validate the parameter/structural lane declaration and exception scan."""
    errs = []
    lane = doc.get("change_lane")
    if lane not in CHANGE_LANES:
        errs.append("receipt: change_lane must be one of " + "/".join(CHANGE_LANES))
        lane = None
    ev = doc.get("lane_evidence")
    if not isinstance(ev, dict):
        errs.append("receipt: lane_evidence object required")
        ev = {}
    if lane in ("PARAMETER_ONLY", "HYBRID"):
        pcs = ev.get("parameter_changes")
        if not isinstance(pcs, list) or not pcs:
            errs.append("receipt: %s requires non-empty lane_evidence.parameter_changes" % lane)
        else:
            for i, pc in enumerate(pcs):
                if not isinstance(pc, dict):
                    errs.append("receipt: parameter_changes[%d] must be an object" % i)
                    continue
                for k in ("path", "parameter", "before", "after"):
                    v = pc.get(k)
                    if not isinstance(v, str) or not v.strip():
                        errs.append("receipt: parameter_changes[%d].%s must be non-empty" % (i, k))
                path = pc.get("path")
                if isinstance(path, str) and path and path not in changed:
                    errs.append("receipt: parameter_changes[%d].path %s not in this diff" % (i, path))
    if lane in ("STRUCTURAL", "HYBRID"):
        trig = ev.get("structural_trigger")
        op = ev.get("structural_operator")
        if not isinstance(trig, str) or not trig.strip():
            errs.append("receipt: %s requires non-empty lane_evidence.structural_trigger" % lane)
        elif "warning_only" in trig.lower() or "warning-only" in trig.lower():
            errs.append("receipt: warning-only track cannot be the sole structural trigger")
        if not isinstance(op, str) or not op.strip():
            errs.append("receipt: %s requires non-empty lane_evidence.structural_operator" % lane)
    exceptions = doc.get("known_exceptions", [])
    if not isinstance(exceptions, list):
        errs.append("receipt: known_exceptions must be a list")
        exceptions = []
    covered_markers = set()
    for i, ex in enumerate(exceptions):
        if not isinstance(ex, dict):
            errs.append("receipt: known_exceptions[%d] must be an object" % i)
            continue
        for k in ("path", "locator", "reason"):
            v = ex.get(k)
            if not isinstance(v, str) or not v.strip():
                errs.append("receipt: known_exceptions[%d].%s must be non-empty" % (i, k))
        ep = ex.get("path")
        if isinstance(ep, str) and ep.strip():
            if ep in ("*", "**", "all", "./*"):
                errs.append("receipt: known_exceptions[%d].path cannot be a blanket wildcard" % i)
            elif not (Path(root) / ep).exists() and ep not in changed:
                errs.append("receipt: known_exceptions[%d].path %s does not exist" % (i, ep))
        desc = " ".join(str(ex.get(k, "")) for k in ("locator", "reason")).lower()
        for marker in ("tbd", "todo", "fixme", "placeholder", "占位符", "date per the rulebook", "待补"):
            if marker in desc:
                covered_markers.add(marker)
    hits = sorted({m.group(0).lower() for m in PLACEHOLDER_RX.finditer(receipt_text or "")})
    if hits:
        uncovered = [h for h in hits if not any(h in cm or cm in h for cm in covered_markers)]
        if uncovered:
            errs.append("receipt: placeholder markers in amendment text without known_exceptions coverage: " +
                        ", ".join(uncovered))
    return errs


def validate_bundle(root, receipt_path, doc, changed, base, receipt_text=""):
    root = Path(root)
    errs = []
    notes = []
    if not isinstance(doc, dict):
        return ["receipt %s: block must be a JSON object" % receipt_path], notes
    parent = doc.get("parent_commit")
    if not isinstance(parent, str) or not HEX40.match(parent):
        errs.append("receipt: parent_commit must be full 40-hex")
    else:
        if parent == git(root, "rev-parse", "HEAD").strip():
            errs.append("receipt: parent_commit must not be the checked commit")
        if not is_ancestor(root, parent, base):
            errs.append("receipt: parent_commit %s is not an ancestor of base %s" % (parent, base))
    cover = doc.get("changed_governance_paths")
    if not isinstance(cover, list) or not cover or not all(isinstance(p, str) for p in cover):
        errs.append("receipt: changed_governance_paths must be a non-empty list of paths")
        cover = []

    rows_rel = doc.get("affected_rows_manifest")
    if not isinstance(rows_rel, str) or not rows_rel.strip():
        errs.append("receipt: missing affected_rows_manifest")
    elif rows_rel not in changed:
        errs.append("receipt: affected_rows_manifest %s is not in the same diff" % rows_rel)
    else:
        p = root / rows_rel
        if not p.exists():
            errs.append("receipt: affected_rows_manifest file missing: %s" % rows_rel)
        else:
            try:
                rows_doc = json.loads(p.read_text(encoding="utf-8"))
            except Exception as exc:
                errs.append("affected_rows_manifest: parse error: %s" % exc)
                rows_doc = None
            if isinstance(rows_doc, dict):
                if rows_doc.get("schema") != ROWS_SCHEMA:
                    errs.append("affected_rows_manifest: schema must be %s" % ROWS_SCHEMA)
                rows = rows_doc.get("rows")
                if not isinstance(rows, list) or not rows:
                    errs.append("affected_rows_manifest: rows must be a non-empty list")
                else:
                    for i, row in enumerate(rows):
                        if not isinstance(row, dict):
                            errs.append("affected_rows_manifest rows[%d]: object required" % i)
                            continue
                        rp = row.get("path")
                        rs = row.get("sha256")
                        if not isinstance(rp, str) or not rp.startswith("rows/"):
                            errs.append("affected_rows_manifest rows[%d]: path must be under rows/" % i)
                            continue
                        if not isinstance(rs, str) or not HEX64.match(rs):
                            errs.append("affected_rows_manifest %s: sha256 not 64 lowercase hex" % rp)
                            continue
                        fp = root / rp
                        if not fp.exists():
                            errs.append("affected_rows_manifest %s: row missing" % rp)
                        elif sha256_file(fp) != rs:
                            errs.append("affected_rows_manifest %s: sha256 mismatch" % rp)
                    notes.append("affected rows rehashed: %d" % len(rows))
            elif rows_doc is not None:
                errs.append("affected_rows_manifest: top-level JSON must be an object")

    patch_rel = doc.get("rollback_patch")
    cmd = doc.get("rollback_command")
    if not isinstance(patch_rel, str) or not patch_rel.strip():
        errs.append("receipt: missing rollback_patch")
    elif patch_rel not in changed:
        errs.append("receipt: rollback_patch %s is not in the same diff" % patch_rel)
    elif not (root / patch_rel).exists():
        errs.append("receipt: rollback_patch file missing: %s" % patch_rel)
    elif (root / patch_rel).stat().st_size == 0:
        errs.append("receipt: rollback_patch is empty: %s" % patch_rel)
    if not isinstance(cmd, str) or not cmd.strip():
        errs.append("receipt: missing rollback_command")
    elif isinstance(patch_rel, str) and patch_rel not in cmd:
        errs.append("receipt: rollback_command must name rollback_patch")
    sensitive = [p for p in changed if p in SPLIT_MERGE_SENSITIVE_PATHS]
    if sensitive:
        decl = doc.get("split_merge_declaration")
        if decl is None:
            errs.append("receipt: split_merge_declaration required for sensitive governance paths: %s"
                        % ", ".join(sensitive))
        else:
            try:
                split_merge_audit.validate_lossless_declaration(decl)
            except Exception as exc:  # noqa: BLE001
                errs.append("receipt: split_merge_declaration invalid: %s" % exc)
    errs.extend(validate_lane(doc, root, changed, receipt_text))
    errs.extend(cga.validate_receipt_constraints(root, doc))
    return errs, notes


def check_repo(root, base):
    root = Path(root)
    notes = []
    errs = []
    try:
        changed = changed_files(root, base)
    except Exception as exc:
        return ["governance-diff: cannot diff %s...HEAD: %s" % (base, exc)], notes
    gov_changed = [p for p in changed if p in GOVERNANCE_PATHS]
    if not gov_changed:
        notes.append("no governance path touched; gate not triggered")
        return errs, notes
    receipt_files = [p for p in changed if p.startswith("docs/RULEBOOK-AMENDMENT-") and p.endswith(".md")]
    if not receipt_files:
        return ["governance diff touches %s but adds no docs/RULEBOOK-AMENDMENT-*.md receipt"
                % ", ".join(gov_changed)], notes
    candidate_errors = []
    accepted = False
    for rel in sorted(receipt_files):
        p = root / rel
        if not p.exists():
            candidate_errors.append("%s: missing" % rel)
            continue
        try:
            receipt_text = p.read_text(encoding="utf-8")
            doc = parse_receipt(receipt_text)
        except Exception as exc:
            candidate_errors.append("%s: %s" % (rel, exc))
            continue
        b_errs, b_notes = validate_bundle(root, rel, doc, changed, base, receipt_text=receipt_text)
        cover = doc.get("changed_governance_paths") if isinstance(doc, dict) else []
        if isinstance(cover, list):
            for gp in gov_changed:
                if gp not in cover:
                    b_errs.append("%s: changed governance path %s not covered by receipt" % (rel, gp))
        if not b_errs:
            accepted = True
            notes.extend(b_notes)
            notes.append("governance receipt accepted: %s" % rel)
            break
        candidate_errors.extend(b_errs)
    if not accepted:
        errs.append("governance diff rejected (three-piece bundle incomplete)")
        errs.extend(candidate_errors)
    return errs, notes


def selftest():
    import keys_registry_check as krc
    cases = []

    def check_case(name, cond):
        cases.append((name, bool(cond)))

    def init_repo(td):
        subprocess.run(["git", "-C", td, "init", "-q"], check=True)
        subprocess.run(["git", "-C", td, "config", "user.email", "t@example.org"], check=True)
        subprocess.run(["git", "-C", td, "config", "user.name", "t"], check=True)

    def commit_all(td, msg):
        subprocess.run(["git", "-C", td, "add", "-A"], check=True)
        subprocess.run(["git", "-C", td, "commit", "-q", "-m", msg], check=True)
        return subprocess.check_output(["git", "-C", td, "rev-parse", "HEAD"], text=True).strip()

    def build_governance_change(td, *, add_receipt=True, add_manifest=True, add_patch=True,
                                bad_hash=False, bad_parent=False, omit_cover=False,
                                target_path="docs/GOVERNANCE-DIFF-POLICY.md", declaration=None,
                                omit_lane=False, lane="STRUCTURAL", lane_evidence=None,
                                known_exceptions=None, extra_text="", constraint_mode="valid"):
        root = Path(td)
        base = git(td, "rev-parse", "HEAD").strip()
        target = root / target_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("policy v2\n", encoding="utf-8")
        (root / "rows").mkdir(exist_ok=True)
        row_path = root / "rows" / "ROW-X.json"
        row_sha = sha256_file(row_path)
        if bad_hash:
            row_sha = "0" * 64
        if add_manifest:
            man = {"schema": ROWS_SCHEMA, "rows": [{"path": "rows/ROW-X.json", "sha256": row_sha}]}
            (root / "docs" / "RULEBOOK-AMENDMENT-TEST-affected-rows.json").write_text(
                json.dumps(man, indent=2) + "\n", encoding="utf-8")
        if add_patch:
            (root / "docs" / "RULEBOOK-AMENDMENT-TEST-rollback.patch").write_text(
                "--- a/%s\n+++ b/%s\n-policy v1\n+policy v2\n" % (target_path, target_path),
                encoding="utf-8")
        if add_receipt:
            receipt = {
                "receipt_id": "TEST",
                "parent_commit": ("f" * 40) if bad_parent else base,
                "changed_governance_paths": ([] if omit_cover else [target_path]),
                "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-TEST-affected-rows.json",
                "rollback_patch": "docs/RULEBOOK-AMENDMENT-TEST-rollback.patch",
                "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-TEST-rollback.patch",
            }
            if not omit_lane:
                receipt["change_lane"] = lane
                if lane_evidence is None:
                    if lane == "PARAMETER_ONLY":
                        lane_evidence = {"parameter_changes": [
                            {"path": target_path, "parameter": "fixture", "before": "v1", "after": "v2"}]}
                    elif lane == "HYBRID":
                        lane_evidence = {
                            "parameter_changes": [
                                {"path": target_path, "parameter": "fixture", "before": "v1", "after": "v2"}],
                            "structural_trigger": "fixture structural rule change with parameter edit",
                            "structural_operator": "selftest fixture hybrid operator"}
                    else:
                        lane_evidence = {
                            "structural_trigger": "fixture structural rule change",
                            "structural_operator": "selftest fixture structural operator"}
                receipt["lane_evidence"] = lane_evidence
                receipt["known_exceptions"] = list(known_exceptions or [])
            c = valid_receipt_constraints()
            if constraint_mode == "missing":
                del c["compliance_vector"]
            elif constraint_mode == "vector":
                c["compliance_vector"]["ART19_1_ENCODING_NOT_AUDIT"]["after"] = 0
            elif constraint_mode == "budget":
                c["merge_split_budget"] = {"f0": 1, "delta_energy": 1,
                                           "accepted_merges": 2, "accepted_splits": 0}
            elif constraint_mode == "potential":
                c["potential_drop"] = {"phi_before": 1, "phi_after": 1, "delta": 0}
            receipt.update(c)
            if declaration is not None:
                receipt["split_merge_declaration"] = declaration
            text = ("# test amendment\n\n" + RECEIPT_BEGIN + "\n```json\n"
                    + json.dumps(receipt, indent=2) + "\n```\n" + RECEIPT_END + "\n" + extra_text)
            (root / "docs" / "RULEBOOK-AMENDMENT-TEST.md").write_text(text, encoding="utf-8")
        head = commit_all(td, "change")
        return base, head

    def setup_base(td):
        root = Path(td)
        init_repo(td)
        (root / "docs").mkdir(exist_ok=True)
        (root / "rows").mkdir(exist_ok=True)
        (root / "docs" / "GOVERNANCE-DIFF-POLICY.md").write_text("policy v1\n", encoding="utf-8")
        (root / "docs" / "OUTSIDER-GUIDE.md").write_text("guide v1\n", encoding="utf-8")
        (root / "rows" / "ROW-X.json").write_text('{"x": 1}\n', encoding="utf-8")
        (root / "data").mkdir(exist_ok=True)
        (root / "data" / "constraint-graph.json").write_text(
            json.dumps(cga.default_graph_doc(), indent=2) + "\n", encoding="utf-8")
        return commit_all(td, "base")

    # 1. valid three-piece bundle passes.
    with tempfile.TemporaryDirectory() as td:
        base = setup_base(td)
        # build_governance_change commits base again; create directly instead
        root = Path(td)
        (root / "docs" / "GOVERNANCE-DIFF-POLICY.md").write_text("policy v2\n", encoding="utf-8")
        row_sha = sha256_file(root / "rows" / "ROW-X.json")
        (root / "docs" / "RULEBOOK-AMENDMENT-TEST-affected-rows.json").write_text(
            json.dumps({"schema": ROWS_SCHEMA, "rows": [{"path": "rows/ROW-X.json", "sha256": row_sha}]}, indent=2) + "\n",
            encoding="utf-8")
        (root / "docs" / "RULEBOOK-AMENDMENT-TEST-rollback.patch").write_text("patch\n", encoding="utf-8")
        receipt = {
            "receipt_id": "TEST", "parent_commit": base,
            "changed_governance_paths": ["docs/GOVERNANCE-DIFF-POLICY.md"],
            "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-TEST-affected-rows.json",
            "rollback_patch": "docs/RULEBOOK-AMENDMENT-TEST-rollback.patch",
            "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-TEST-rollback.patch",
            "change_lane": "STRUCTURAL",
            "lane_evidence": {
                "structural_trigger": "fixture policy rule change",
                "structural_operator": "selftest fixture operator"},
            "known_exceptions": [],
        }
        receipt.update(valid_receipt_constraints())
        (root / "docs" / "RULEBOOK-AMENDMENT-TEST.md").write_text(
            RECEIPT_BEGIN + "\n```json\n" + json.dumps(receipt) + "\n```\n" + RECEIPT_END + "\n", encoding="utf-8")
        commit_all(td, "valid")
        errs, _ = check_repo(root, base)
        check_case("valid bundle passes", not errs)

    # 2. non-governance doc typo commit passes.
    with tempfile.TemporaryDirectory() as td:
        base = setup_base(td)
        (Path(td) / "docs" / "OUTSIDER-GUIDE.md").write_text("guide v2 typo fix\n", encoding="utf-8")
        commit_all(td, "typo")
        errs, _ = check_repo(td, base)
        check_case("non-governance doc typo passes", not errs)

    # 3. governance change without receipt rejected.
    with tempfile.TemporaryDirectory() as td:
        base = setup_base(td)
        (Path(td) / "docs" / "GOVERNANCE-DIFF-POLICY.md").write_text("policy v2\n", encoding="utf-8")
        commit_all(td, "no receipt")
        errs, _ = check_repo(td, base)
        check_case("governance change without receipt rejected", bool(errs))

    # 4. receipt missing affected rows manifest rejected.
    with tempfile.TemporaryDirectory() as td:
        setup_base(td)
        base, _ = build_governance_change(td, add_manifest=False)
        errs, _ = check_repo(td, base)
        check_case("missing affected-rows manifest rejected", bool(errs))

    # 5. receipt missing rollback patch rejected.
    with tempfile.TemporaryDirectory() as td:
        setup_base(td)
        base, _ = build_governance_change(td, add_patch=False)
        errs, _ = check_repo(td, base)
        check_case("missing rollback patch rejected", bool(errs))

    # 6. affected row hash mismatch rejected.
    with tempfile.TemporaryDirectory() as td:
        setup_base(td)
        base, _ = build_governance_change(td, bad_hash=True)
        errs, _ = check_repo(td, base)
        check_case("affected row hash mismatch rejected", bool(errs))

    # 7. parent commit not ancestor rejected.
    with tempfile.TemporaryDirectory() as td:
        setup_base(td)
        base, _ = build_governance_change(td, bad_parent=True)
        errs, _ = check_repo(td, base)
        check_case("non-ancestor parent commit rejected", bool(errs))

    # 8. changed governance path not covered rejected.
    with tempfile.TemporaryDirectory() as td:
        setup_base(td)
        base, _ = build_governance_change(td, omit_cover=True)
        errs, _ = check_repo(td, base)
        check_case("uncovered governance path rejected", bool(errs))

    # 9. Adding the general constitution path triggers the gate when no receipt is present.
    with tempfile.TemporaryDirectory() as td:
        setup_base(td)
        root = Path(td)
        (root / "docs" / "CONSTITUTION.md").write_text("old\n", encoding="utf-8")
        base = commit_all(td, "add constitution base")
        (root / "docs" / "CONSTITUTION.md").write_text("new\n", encoding="utf-8")
        commit_all(td, "constitution without receipt")
        errs, _ = check_repo(root, base)
        check_case("constitution path without receipt rejected", bool(errs))

    # 10. A constitutional change with the full three-piece bundle passes.
    with tempfile.TemporaryDirectory() as td:
        setup_base(td)
        root = Path(td)
        (root / "docs" / "CONSTITUTION.md").write_text("old\n", encoding="utf-8")
        commit_all(td, "add constitution base")
        base, _ = build_governance_change(td, target_path="docs/CONSTITUTION.md")
        errs, _ = check_repo(root, base)
        check_case("constitution path with three-piece bundle passes", not errs)

    # 11/12. custody registrar field enforcement (keys-registry checker).
    pub = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIEo3wR2MnwkI7wb4dzqO7Frak3+QXbV0hJBMP5zBAP13 test"
    base_key = {
        "key_id": "k-1", "sig_alg": "ed25519",
        "fingerprint_sha256": "fc3e82b1cba27699f8081f321291777c42875b489c7a15225a91018440b08fde",
        "pubkey": pub, "purpose": "test", "status": "active", "custody": "offline",
        "custody_class": "registrar_custodial", "held_on_registrar_hardware": True,
        "registered_at": "2026-12-18", "filings": ["cangzeng/agent-math-ledger#1"],
        "git_custody": "signing half withheld by external agent",
    }
    errs_no = krc.validate(".", {"note": "public halves only", "keys": [dict(base_key)]})
    check_case("git_custody without git_custody_registrar rejected", bool(errs_no))
    with_reg = dict(base_key)
    with_reg["git_custody_registrar"] = True
    errs_yes = krc.validate(".", {"note": "public halves only", "keys": [with_reg]})
    check_case("git_custody with git_custody_registrar passes", not errs_yes)

    # 13. F3: sensitive governance path requires a split/merge declaration.
    with tempfile.TemporaryDirectory() as td:
        setup_base(td)
        base, _ = build_governance_change(td, target_path="data/decay-classes.json")
        errs, _ = check_repo(td, base)
        check_case("sensitive path without split_merge_declaration rejected", bool(errs))

    # 14. F3: explicit declaration passes on sensitive path.
    with tempfile.TemporaryDirectory() as td:
        setup_base(td)
        base, _ = build_governance_change(
            td, target_path="data/decay-classes.json",
            declaration={"kind": "NO_SPLIT_OR_MERGE", "justification": "selftest no boundary change"})
        errs, _ = check_repo(td, base)
        check_case("sensitive path with no-change declaration passes", not errs)

    # 15. F3 poison: a known lossy witness declared lossless is rejected.
    with tempfile.TemporaryDirectory() as td:
        setup_base(td)
        base, _ = build_governance_change(
            td, target_path="data/decay-classes.json",
            declaration={"kind": "SPLIT", "lossless": True, "justification": "claimed lossless",
                         "fixture_ref": "P4_refinement"})
        errs, _ = check_repo(td, base)
        check_case("lossy fixture declared lossless rejected", bool(errs))

    # 16. change_lane / lane_evidence gates.
    with tempfile.TemporaryDirectory() as td:
        setup_base(td)
        base, _ = build_governance_change(td, omit_lane=True)
        errs, _ = check_repo(td, base)
        check_case("missing change_lane rejected", bool(errs))

    with tempfile.TemporaryDirectory() as td:
        setup_base(td)
        base, _ = build_governance_change(
            td, lane="STRUCTURAL",
            lane_evidence={"structural_trigger": "warning_only: drawdown track",
                           "structural_operator": "none"})
        errs, _ = check_repo(td, base)
        check_case("warning-only structural trigger rejected", bool(errs))

    with tempfile.TemporaryDirectory() as td:
        setup_base(td)
        base, _ = build_governance_change(td, lane="PARAMETER_ONLY", lane_evidence={})
        errs, _ = check_repo(td, base)
        check_case("PARAMETER_ONLY without parameter_changes rejected", bool(errs))

    with tempfile.TemporaryDirectory() as td:
        setup_base(td)
        base, _ = build_governance_change(td, lane="HYBRID")
        errs, _ = check_repo(td, base)
        check_case("HYBRID with both evidences passes", not errs)

    # 17. placeholder scan and known exceptions.
    with tempfile.TemporaryDirectory() as td:
        setup_base(td)
        base, _ = build_governance_change(td, extra_text="\nTBD\n")
        errs, _ = check_repo(td, base)
        check_case("placeholder marker in amendment without exception rejected", bool(errs))

    with tempfile.TemporaryDirectory() as td:
        setup_base(td)
        base, _ = build_governance_change(
            td, extra_text="\nTBD\n",
            known_exceptions=[{"path": "docs/GOVERNANCE-DIFF-POLICY.md",
                               "locator": "line 1", "reason": "TBD token is documented debt"}])
        errs, _ = check_repo(td, base)
        check_case("placeholder marker covered by known exception passes", not errs)

    with tempfile.TemporaryDirectory() as td:
        setup_base(td)
        base, _ = build_governance_change(
            td, known_exceptions=[{"path": "*", "locator": "all", "reason": "blanket"}])
        errs, _ = check_repo(td, base)
        check_case("blanket known exception rejected", bool(errs))

    # 18. constraint graph fields on receipts (Art. 15/19).
    for mode, name in (
        ("missing", "receipt missing compliance_vector rejected"),
        ("vector", "receipt compliance_vector coordinate decrease rejected"),
        ("budget", "receipt merge_split_budget exceed rejected"),
        ("potential", "receipt zero potential drop rejected"),
    ):
        with tempfile.TemporaryDirectory() as td:
            setup_base(td)
            base, _ = build_governance_change(td, constraint_mode=mode)
            errs, _ = check_repo(td, base)
            check_case(name, bool(errs))

    bad = [n for n, ok in cases if not ok]
    for n, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", n))
    print("SELFTEST %s %d/%d" % ("OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--base", default="origin/main")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    errs, notes = check_repo(args.root, args.base)
    for note in notes:
        print(note)
    if errs:
        for err in errs:
            print("GOVERNANCE-DIFF CHECK FAILED: %s" % err)
        return 1
    print("GOVERNANCE-DIFF CHECK OK base=%s" % args.base)
    return 0


if __name__ == "__main__":
    sys.exit(main())