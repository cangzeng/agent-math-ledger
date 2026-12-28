#!/usr/bin/env python3
"""refutation_check.py — machine audit for refutation reversals and canary isolation.

Checks the policy in data/refutation-policy.json and every VERIFIED -> FALSIFIED
state_transition in rows/:

  R1  shape: actor, agent, refuted_by, killed_closure_sha256,
      refutation_receipt_sha256 and a safe repo-relative source are present;
      agent == refuted_by; actor is not the registrar.
  R2  evidence binding: killed_closure_sha256 equals the canonical JSON hash
      of the last closure-class event before the reversal; the source file
      bytes hash to refutation_receipt_sha256; the original certificate is
      retained and no role=refutation certificate is added to
      certificate_status.certificates (credit parity).
  R3  state machine: VERIFIED -> FALSIFIED is legal only with a valid payload;
      FALSIFIED remains absorbing for a fresh proof; legacy closure events
      without agent/actor are grandfathered (only reversal events require them).
  R4  canary isolation: planted_defect rows are display-only, absent from
      leaderboard row_ids, and data/leaderboard.json.canary_resolved matches
      the policy-resolved count.

Run:
  python tools/refutation_check.py --root . --rows rows
  python tools/refutation_check.py --root . --rows rows --json
  python tools/refutation_check.py --selftest
  python tools/refutation_check.py --poison

The structured checker result carries `scope`, naming the model family over
which this refutation audit verdict is decidable.
"""
import argparse
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
import os
import re
import sys
import tempfile
from pathlib import Path

POLICY_REL = "data/refutation-policy.json"
CHECKER_REL = "checker/check_register_v03.py"
LEADERBOARD_REL = "data/leaderboard.json"
POLICY_SCHEMA = "aml-refutation-policy/v2"
CHECK_SCHEMA = "aml-refutation-check/v1"
REFUTATION_VERDICT_SCOPE = (
    "decidable over refutation-reversal and canary-isolation audit model family "
    "(R1-R4 payload, anti-farming, flag travel, canary isolation); "
    "claims contracted to certificate scope"
)


def repo_root():
    return Path(__file__).resolve().parent.parent


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_checker(root=None):
    root = Path(root) if root else repo_root()
    path = root / CHECKER_REL
    spec = importlib.util.spec_from_file_location("check_register_v03_refutation", str(path))
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load checker from %s" % path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    with open(path, "rb") as f:
        return sha256_bytes(f.read())


def validate_policy(policy):
    errs = []
    if not isinstance(policy, dict):
        return ["policy must be a JSON object"]
    if policy.get("schema") != POLICY_SCHEMA:
        errs.append("policy schema must be %s" % POLICY_SCHEMA)
    rev = policy.get("reversal")
    if not isinstance(rev, dict):
        return errs + ["policy.reversal must be an object"]
    if rev.get("event") != "state_transition":
        errs.append("reversal.event must be state_transition")
    if rev.get("from") != "VERIFIED" or rev.get("to") != "FALSIFIED":
        errs.append("reversal must be VERIFIED -> FALSIFIED")
    if rev.get("requires_valid_refutation") is not True:
        errs.append("reversal.requires_valid_refutation must be true")
    if rev.get("history_retained") is not True:
        errs.append("reversal.history_retained must be true")
    if rev.get("original_closure_retained") is not True:
        errs.append("reversal.original_closure_retained must be true")
    if rev.get("credit_transfer") != "full_row_credit_to_refuter":
        errs.append("reversal.credit_transfer must be full_row_credit_to_refuter")
    if rev.get("leaderboard_row") != "kept_with_refuted_flag":
        errs.append("reversal.leaderboard_row must be kept_with_refuted_flag")
    if rev.get("agent_must_equal_refuted_by") is not True:
        errs.append("reversal.agent_must_equal_refuted_by must be true")
    if rev.get("actor_may_not_be_registrar") is not True:
        errs.append("reversal.actor_may_not_be_registrar must be true")
    if rev.get("forbid_certificate_role_on_reversal") != "refutation":
        errs.append("reversal.forbid_certificate_role_on_reversal must be refutation")
    required = rev.get("required_fields")
    for field in ("event", "from", "to", "actor", "agent", "refuted_by",
                  "killed_closure_sha256", "refutation_receipt_sha256", "source"):
        if not isinstance(required, list) or field not in required:
            errs.append("reversal.required_fields missing %s" % field)
    af = policy.get("anti_farming")
    if not isinstance(af, dict):
        errs.append("policy.anti_farming must be an object")
    else:
        if af.get("enabled") is not True:
            errs.append("anti_farming.enabled must be true")
        delay = af.get("min_challenge_delay_hours")
        if not isinstance(delay, int) or isinstance(delay, bool) or delay < 1:
            errs.append("anti_farming.min_challenge_delay_hours must be a positive integer")
        if af.get("delay_anchor") != "last_closure_event_before_reversal":
            errs.append("anti_farming.delay_anchor must be last_closure_event_before_reversal")
        if af.get("refuter_must_not_equal_killed_closure_agent") is not True:
            errs.append("anti_farming.refuter_must_not_equal_killed_closure_agent must be true")
        if af.get("refuter_must_not_equal_killed_closure_actor") is not True:
            errs.append("anti_farming.refuter_must_not_equal_killed_closure_actor must be true")
        if af.get("triviality_threshold") != "not_implemented":
            errs.append("anti_farming.triviality_threshold must remain not_implemented")
    ft = policy.get("flag_travel")
    if not isinstance(ft, dict):
        errs.append("policy.flag_travel must be an object")
    else:
        if ft.get("field") != "refuted":
            errs.append("flag_travel.field must be refuted")
        if ft.get("must_accompany_credit") is not True:
            errs.append("flag_travel.must_accompany_credit must be true")
        if ft.get("same_size_as_credit") is not True:
            errs.append("flag_travel.same_size_as_credit must be true")
        if ft.get("summary_counter") != "refuted_total":
            errs.append("flag_travel.summary_counter must be refuted_total")
        views = ft.get("views")
        if not isinstance(views, list) or not views:
            errs.append("flag_travel.views must be a non-empty list")
    canary = policy.get("canary")
    if not isinstance(canary, dict):
        errs.append("policy.canary must be an object")
    else:
        if canary.get("field") != "planted_defect":
            errs.append("canary.field must be planted_defect")
        if canary.get("lane") != "canary":
            errs.append("canary.lane must be canary")
        if canary.get("credit_eligible") is not False:
            errs.append("canary.credit_eligible must be false")
        if canary.get("leaderboard_counter") != "canary_resolved":
            errs.append("canary.leaderboard_counter must be canary_resolved")
        states = canary.get("resolved_states")
        if not isinstance(states, list) or not states:
            errs.append("canary.resolved_states must be a non-empty list")
    return errs


def reversal_events(row):
    out = []
    for idx, ev in enumerate(row.get("history", [])):
        if (isinstance(ev, dict) and ev.get("event") == "state_transition"
                and ev.get("from") == "VERIFIED" and ev.get("to") == "FALSIFIED"):
            out.append((idx, ev))
    return out


def audit_rows(root, rows_dir, policy, checker):
    root = Path(root)
    rows_dir = Path(rows_dir)
    errors = []
    reversals = 0
    canaries = 0
    resolved = 0
    resolved_states = set(((policy.get("canary") or {}).get("resolved_states") or []))
    required = list(((policy.get("reversal") or {}).get("required_fields") or []))
    for path in sorted(rows_dir.glob("*.json")):
        try:
            row = load_json(path)
        except Exception as exc:
            errors.append("%s: cannot parse: %s" % (path.name, exc))
            continue
        rid = row.get("row_id") or path.stem
        prev = "SUSPENDED"
        for idx, ev in enumerate(row.get("history", [])):
            if not isinstance(ev, dict) or ev.get("event") != "state_transition":
                continue
            if prev == "VERIFIED" and ev.get("to") == "FALSIFIED":
                reversals += 1
                missing = [f for f in required if f not in ev]
                if missing:
                    errors.append("%s: reversal event missing fields: %s"
                                  % (rid, ", ".join(missing)))
                ok, why = checker.validate_reversal_payload(rid, row, idx, ev, root=str(root))
                if not ok:
                    errors.append("%s: reversal payload rejected: %s" % (rid, why))
                ok_ctx, why_ctx = checker.legal_transition(
                    "VERIFIED", "FALSIFIED", [], {"carries_valid_refutation": ok})
                if not ok_ctx:
                    errors.append("%s: legal_transition rejected with ctx: %s" % (rid, why_ctx))
                ok_plain, _ = checker.legal_transition("VERIFIED", "FALSIFIED", [], None)
                if ok_plain:
                    errors.append("%s: legal_transition accepted reversal without ctx" % rid)
            prev = ev.get("to")
        if row.get("planted_defect"):
            canaries += 1
            state = (row.get("certificate_status") or {}).get("state")
            if state in resolved_states:
                resolved += 1
            if policy.get("canary", {}).get("credit_eligible") is not False:
                errors.append("%s: canary credit_eligible policy not false" % rid)
    return {"errors": errors, "reversals": reversals, "canaries": canaries,
            "canary_resolved": resolved, "rows": len(list(rows_dir.glob("*.json"))),
            "scope": REFUTATION_VERDICT_SCOPE}


def audit_leaderboard(root, policy, expected_resolved):
    root = Path(root)
    errors = []
    lb_path = root / LEADERBOARD_REL
    if not lb_path.exists():
        return errors
    try:
        doc = load_json(lb_path)
    except Exception as exc:
        return ["%s: cannot parse: %s" % (LEADERBOARD_REL, exc)]
    if doc.get("canary_resolved") != expected_resolved:
        errors.append("%s: canary_resolved=%r expected %d"
                      % (LEADERBOARD_REL, doc.get("canary_resolved"), expected_resolved))
    canary_ids = set()
    rows_dir = root / "rows"
    if rows_dir.is_dir():
        for p in sorted(rows_dir.glob("*.json")):
            try:
                r = load_json(p)
            except Exception:
                continue
            if r.get("planted_defect"):
                canary_ids.add(r.get("row_id") or p.stem)
    ledger_ids = set()
    refuted_sum = 0
    reversed_actors = {}
    rev_rows = rows_dir.is_dir() and {
        (load_json(p).get("row_id") or p.stem)
        for p in sorted(rows_dir.glob("*.json"))
        if reversal_events(load_json(p))
    } or set()
    for lb_row in doc.get("rows", []):
        if not isinstance(lb_row, dict):
            continue
        ledger_ids.update(lb_row.get("row_ids") or [])
        cnt = lb_row.get("refuted")
        if not isinstance(cnt, int) or isinstance(cnt, bool) or cnt < 0:
            errors.append("%s: row %r missing non-negative integer refuted field"
                          % (LEADERBOARD_REL, lb_row.get("actor")))
            continue
        refuted_sum += cnt
        if cnt:
            reversed_actors[lb_row.get("actor")] = cnt
        # flag-travel: a row containing a reversal must carry a non-zero refuted count.
        if cnt == 0 and (set(lb_row.get("row_ids") or []) & rev_rows):
            errors.append("%s: row %r contains a reversal but refuted=0"
                          % (LEADERBOARD_REL, lb_row.get("actor")))
    total_refuted = doc.get("total_refuted")
    if not isinstance(total_refuted, int) or isinstance(total_refuted, bool):
        errors.append("%s: total_refuted missing/not integer" % LEADERBOARD_REL)
    elif total_refuted != refuted_sum:
        errors.append("%s: total_refuted=%r != sum(rows[].refuted)=%d"
                      % (LEADERBOARD_REL, total_refuted, refuted_sum))
    leaked = sorted(canary_ids & ledger_ids)
    if leaked:
        errors.append("%s: canary row_ids leaked into leaderboard: %s"
                      % (LEADERBOARD_REL, ", ".join(leaked)))
    # HTML flag-travel: summary counter and per-actor credit-cell flag.
    index_path = root / "index.html"
    if index_path.exists():
        html = index_path.read_text(encoding="utf-8")
        m = re.search(r'data-refuted-total="(\d+)"', html)
        if not m:
            errors.append("index.html: refuted_total flag missing from summary/leaderboard view")
        elif int(m.group(1)) != refuted_sum:
            errors.append("index.html: data-refuted-total=%s != %d"
                          % (m.group(1), refuted_sum))
        for actor, cnt in sorted(reversed_actors.items()):
            pat = (r'<td class="lb-num">[^<]*<span class="lb-refuted" '
                   r'data-refuted-actor="%s" data-refuted-count="%d">refuted: %d</span></td>'
                   % (re.escape(str(actor)), cnt, cnt))
            if not re.search(pat, html):
                errors.append("index.html: refuted flag for %r missing beside credit" % actor)
    return errors


def run_repo(root, rows_dir=None, as_json=False):
    root = Path(root)
    rows_dir = Path(rows_dir) if rows_dir else root / "rows"
    policy_path = root / POLICY_REL
    if not policy_path.exists():
        if as_json:
            print(json.dumps({
                "schema": CHECK_SCHEMA,
                "status": "FAIL",
                "scope": REFUTATION_VERDICT_SCOPE,
                "errors": ["missing %s" % POLICY_REL],
            }, ensure_ascii=False, indent=2))
        else:
            print("REFUTATION CHECK FAIL: missing %s" % POLICY_REL)
        return 1
    policy = load_json(policy_path)
    errors = validate_policy(policy)
    checker = load_checker(root)
    res = audit_rows(root, rows_dir, policy, checker)
    errors.extend(res["errors"])
    errors.extend(audit_leaderboard(root, policy, res["canary_resolved"]))
    result = {
        "schema": CHECK_SCHEMA,
        "status": "FAIL" if errors else "PASS",
        "policy": policy.get("schema"),
        "scope": REFUTATION_VERDICT_SCOPE,
        "rows": res["rows"],
        "reversals": res["reversals"],
        "canaries": res["canaries"],
        "canary_resolved": res["canary_resolved"],
        "errors": errors,
    }
    if as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1 if errors else 0
    if errors:
        for err in errors:
            print("REFUTATION CHECK FAIL: %s" % err)
        return 1
    print("REFUTATION CHECK PASS rows=%d reversals=%d canaries=%d canary_resolved=%d policy=%s"
          % (res["rows"], res["reversals"], res["canaries"],
             res["canary_resolved"], policy.get("schema")))
    return 0


def make_fixture(rid="ROW-2026-9001"):
    return {
        "row_id": rid,
        "object_registration": {"lane": "conjecture"},
        "proposition_registration": {},
        "certificate_status": {
            "state": "FALSIFIED",
            "marker_scope": "certificate-only",
            "alignment": {"L0": True, "L1": True, "L2": True, "L3": True},
            "certificates": [{"type": "Sigma", "class": "II", "task_id": "fixture"}],
        },
        "protocol_slots": [],
        "budget": {"t": 0, "L": 0, "k": 0, "E": 0},
        "history": [
            {"timestamp": "2026-12-20T00:00:00Z", "event": "registered", "actor": "alice"},
            {"timestamp": "2026-12-21T00:00:00Z", "event": "certificate_closure",
             "actor": "alice", "agent": "alice", "certificate_type": "Sigma",
             "source": "docs/fixture-proof.md"},
            {"timestamp": "2026-12-22T00:00:00Z", "event": "state_transition",
             "from": "SUSPENDED", "to": "VERIFIED", "actor": "alice", "agent": "alice"},
        ],
    }


def add_reversal_fixture(root, row, refuter="bob", rev_ts="2026-12-23T00:00:00Z",
                         closure_agent="alice", closure_actor="alice"):
    root = Path(root)
    ev_dir = root / "evidence"
    ev_dir.mkdir(parents=True, exist_ok=True)
    src = ev_dir / "refutation.md"
    src.write_text("refutation fixture: counterexample to the fixture proof\n", encoding="utf-8")
    killed = row["history"][-1]
    if closure_agent is None:
        killed.pop("agent", None)
    else:
        killed["agent"] = closure_agent
    if closure_actor is None:
        killed.pop("actor", None)
    else:
        killed["actor"] = closure_actor
    killed_sha = hashlib.sha256(
        json.dumps(killed, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    rev = {
        "timestamp": rev_ts,
        "event": "state_transition",
        "from": "VERIFIED",
        "to": "FALSIFIED",
        "actor": "external",
        "agent": refuter,
        "refuted_by": refuter,
        "killed_closure_sha256": killed_sha,
        "refutation_receipt_sha256": sha256_file(src),
        "source": "evidence/refutation.md",
    }
    if rev_ts is None:
        rev.pop("timestamp")
    row["history"].append(rev)
    return rev, src


def base_check_passes(checker, row, root):
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            checker.base_check(row["row_id"], row, root=str(root))
        return True, ""
    except SystemExit as exc:
        return exc.code == 0, out.getvalue().strip()


def selftest():
    checker = load_checker()
    cases = []

    def check_case(name, cond):
        cases.append((name, bool(cond)))

    policy = load_json(repo_root() / POLICY_REL)
    policy_errs = validate_policy(policy)
    check_case("policy validates", not policy_errs)

    with tempfile.TemporaryDirectory(prefix="refutation-selftest-") as td:
        root = Path(td)
        (root / "evidence").mkdir()
        row = make_fixture()
        rev, src = add_reversal_fixture(root, row)
        ok, why = base_check_passes(checker, row, root)
        check_case("valid reversal passes base_check", ok)
        if not ok:
            print("  valid fixture failed: %s" % why)
        ok_payload, why_payload = checker.validate_reversal_payload(
            row["row_id"], row, len(row["history"]) - 1, row["history"][-1], root=str(root))
        check_case("valid reversal payload validates", ok_payload)
        if not ok_payload:
            print("  payload failed: %s" % why_payload)

        ok_plain, _ = checker.legal_transition("VERIFIED", "FALSIFIED", [], None)
        check_case("VERIFIED->FALSIFIED without refutation rejected", not ok_plain)
        ok_ctx, _ = checker.legal_transition("VERIFIED", "FALSIFIED", [],
                                             {"carries_valid_refutation": True})
        check_case("VERIFIED->FALSIFIED with refutation accepted", ok_ctx)
        ok_back, _ = checker.legal_transition("FALSIFIED", "VERIFIED", [],
                                              {"carries_valid_refutation": True})
        check_case("FALSIFIED->VERIFIED stays rejected", not ok_back)

        def mutate_and_reject(label, fn):
            r = copy.deepcopy(row)
            fn(r)
            ok2, _ = base_check_passes(checker, r, root)
            check_case(label, not ok2)

        mutate_and_reject("missing refuted_by rejected",
                          lambda r: r["history"][-1].pop("refuted_by"))
        mutate_and_reject("missing from field rejected",
                          lambda r: r["history"][-1].pop("from"))
        mutate_and_reject("agent != refuted_by rejected",
                          lambda r: r["history"][-1].update(agent="mallory"))
        mutate_and_reject("missing agent rejected",
                          lambda r: r["history"][-1].pop("agent"))
        mutate_and_reject("missing actor rejected",
                          lambda r: r["history"][-1].pop("actor"))
        mutate_and_reject("registrar actor rejected",
                          lambda r: r["history"][-1].update(actor="registrar"))
        mutate_and_reject("wrong killed closure hash rejected",
                          lambda r: r["history"][-1].update(killed_closure_sha256="0" * 64))
        mutate_and_reject("missing source rejected",
                          lambda r: r["history"][-1].pop("source"))
        mutate_and_reject("path escape rejected",
                          lambda r: r["history"][-1].update(source="../evidence/refutation.md"))
        mutate_and_reject("missing evidence file rejected",
                          lambda r: r["history"][-1].update(source="evidence/missing.md"))
        mutate_and_reject("source hash mismatch rejected",
                          lambda r: r["history"][-1].update(refutation_receipt_sha256="f" * 64))
        mutate_and_reject("role=refutation certificate rejected (credit parity)",
                          lambda r: r["certificate_status"]["certificates"].append(
                              {"type": "Pi", "role": "refutation", "task_id": "poison"}))

        def build_reversal_case(**kw):
            r = copy.deepcopy(make_fixture())
            add_reversal_fixture(root, r, **kw)
            return r
        ok_delay, why_delay = base_check_passes(
            checker, build_reversal_case(rev_ts="2026-12-23T00:00:00Z"), root)
        check_case("anti-farming: exact 24h delay accepted", ok_delay)
        if not ok_delay:
            print("  exact delay failed: %s" % why_delay)
        ok_short, _ = base_check_passes(
            checker, build_reversal_case(rev_ts="2026-12-22T23:59:59Z"), root)
        check_case("anti-farming: reversal inside 24h delay rejected", not ok_short)
        ok_same_agent, _ = base_check_passes(
            checker, build_reversal_case(closure_agent="bob"), root)
        check_case("anti-farming: refuter equals killed closure agent rejected", not ok_same_agent)
        ok_same_actor, _ = base_check_passes(
            checker, build_reversal_case(closure_agent="alice", closure_actor="bob"), root)
        check_case("anti-farming: refuter equals killed closure actor rejected", not ok_same_actor)
        ok_no_ts, _ = base_check_passes(checker, build_reversal_case(rev_ts=None), root)
        check_case("anti-farming: missing reversal timestamp rejected", not ok_no_ts)

        # Full-state parity: reversal keeps original Sigma weight, not an inflated Pi weight.
        r2 = copy.deepcopy(row)
        ok2, _ = base_check_passes(checker, r2, root)
        check_case("valid reversal still passes for weight check", ok2)
        if ok2:
            w = checker.row_weight(r2, {r2["row_id"]: r2})
            check_case("reversal retains killed Sigma weight (4.0)", w == 4.0)

        # Canary isolation: planted_defect row is display-only and absent from demand total.
        beacon = make_fixture("ROW-2026-0006")
        beacon["certificate_status"]["state"] = "SUSPENDED"
        beacon["certificate_status"]["certificates"] = [{"type": "L0", "class": "II"}]
        beacon["history"] = [{"timestamp": "2026-12-20T00:00:00Z", "event": "registered",
                              "actor": "registrar"}]
        canary = make_fixture("ROW-2026-9002")
        canary["planted_defect"] = {"defect": "fixture"}
        canary["certificate_status"]["state"] = "FALSIFIED"
        canary["history"] = [{"timestamp": "2026-12-20T00:00:00Z", "event": "registered",
                              "actor": "alice"}]
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            demand = checker.scoreboard({"ROW-2026-0006": beacon, canary["row_id"]: canary})
        text = out.getvalue()
        check_case("canary excluded from demand", demand == 0.0 and "canary" in text)
        check_case("canary weight displayed but not credited", "CANARY (display-only)" in text)

        # Leaderboard counter / leakage audit.
        (root / "rows").mkdir(parents=True, exist_ok=True)
        (root / "rows" / (canary["row_id"] + ".json")).write_text(
            json.dumps(canary), encoding="utf-8")
        lb = {"canary_resolved": 1, "total_refuted": 0,
              "rows": [{"actor": "alice", "row_ids": [], "refuted": 0}]}
        (root / LEADERBOARD_REL).parent.mkdir(parents=True, exist_ok=True)
        (root / LEADERBOARD_REL).write_text(json.dumps(lb), encoding="utf-8")
        errs_ok = audit_leaderboard(root, policy, 1)
        check_case("leaderboard canary counter matches", not errs_ok)
        scope_res = audit_rows(root, root / "rows", policy, checker)
        check_case("refutation verdict carries scope",
                   scope_res.get("scope") == REFUTATION_VERDICT_SCOPE)
        lb_bad = copy.deepcopy(lb)
        lb_bad["canary_resolved"] = 0
        lb_bad["rows"][0]["row_ids"] = [canary["row_id"]]
        (root / LEADERBOARD_REL).write_text(json.dumps(lb_bad), encoding="utf-8")
        errs_bad = audit_leaderboard(root, policy, 1)
        check_case("leaderboard canary mismatch/leak rejected", len(errs_bad) == 2)

        # Flag-travel: top-level counter, row field, and HTML credit-cell badge.
        lb_ft = {"canary_resolved": 1, "total_refuted": 1,
                 "rows": [{"actor": "alice", "row_ids": [], "refuted": 1}]}
        (root / LEADERBOARD_REL).write_text(json.dumps(lb_ft), encoding="utf-8")
        html_good = (
            '<span class="lb-refuted" data-refuted-total="1">refuted total: <b>1</b></span>'
            '<td class="lb-num">4.0 <span class="lb-refuted" data-refuted-actor="alice" '
            'data-refuted-count="1">refuted: 1</span></td>')
        (root / "index.html").write_text(html_good, encoding="utf-8")
        check_case("flag-travel: summary and credit-cell flag accepted",
                   not audit_leaderboard(root, policy, 1))
        lb_ft_bad = copy.deepcopy(lb_ft)
        lb_ft_bad["total_refuted"] = 0
        (root / LEADERBOARD_REL).write_text(json.dumps(lb_ft_bad), encoding="utf-8")
        (root / "index.html").write_text(
            '<span class="lb-refuted" data-refuted-total="0">refuted total: <b>0</b></span>',
            encoding="utf-8")
        errs_ft = audit_leaderboard(root, policy, 1)
        check_case("flag-travel: missing credit-cell flag rejected", len(errs_ft) >= 3)

    bad = [n for n, ok in cases if not ok]
    for n, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", n))
    print("SELFTEST %s %d/%d" % ("OK" if not bad else "FAIL",
                                  len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def main():
    ap = argparse.ArgumentParser(description="audit refutation reversals and canary isolation")
    ap.add_argument("--root", default=str(repo_root()))
    ap.add_argument("--rows", default=None)
    ap.add_argument("--json", action="store_true",
                    help="emit the aml-refutation-check/v1 JSON result with scope")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--poison", action="store_true")
    args = ap.parse_args()
    if args.selftest or args.poison:
        return selftest()
    return run_repo(args.root, args.rows, as_json=args.json)


if __name__ == "__main__":
    sys.exit(main())