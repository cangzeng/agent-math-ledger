#!/usr/bin/env python3
"""Thanks-board suggestion/ruling ledger checker and scorer (stdlib only).

Honest absence: the thanks board has NO class coefficient, NO probe and NO
calendar fallback.  Its class coefficient is always 10000 bps (1.0).  Pricing:
ADOPTED 20, RULED_OUT 2, SPAM 0; monthly per-actor consolation cap 20.

Run:
  python3 tools/thanks_board.py --root . --check
  python3 tools/thanks_board.py --root . --score
  python3 tools/thanks_board.py --selftest
"""
from __future__ import annotations

import argparse
import copy
import datetime
import hashlib
import json
import math
import re
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path
from typing import Any

LEDGER_REL = "data/thanks-board.json"
CONFLUENCE_REPORT_REL = "data/thanks-confluence-report.json"
SCHEMA = "aml-thanks-board/v1"
CONFLUENCE_SCHEMA = "aml-thanks-confluence/v1"
HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
OUTCOMES = ("ADOPTED", "RULED_OUT", "SPAM")


class ThanksBoardError(Exception):
    pass


def fail(msg: str) -> None:
    raise ThanksBoardError(msg)


def canonical_bytes(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def read_json(path: Path) -> Any:
    if not path.is_file():
        fail(f"missing file: {path}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        fail(f"invalid json {path}: {exc}")


def valid_date(s: Any, label: str) -> datetime.date:
    if not isinstance(s, str):
        fail(f"{label} must be YYYY-MM-DD")
    try:
        return datetime.date.fromisoformat(s)
    except ValueError:
        fail(f"{label} invalid date: {s!r}")


def parse_ts(s: Any, label: str) -> datetime.datetime:
    if not isinstance(s, str):
        fail(f"{label} must be ISO-8601 timestamp")
    try:
        dt = datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        fail(f"{label} invalid timestamp: {s!r}")
    if dt.tzinfo is None:
        fail(f"{label} must carry timezone")
    return dt.astimezone(datetime.timezone.utc)


def normalize_claim(text: str) -> str:
    if not isinstance(text, str):
        fail("claim_text must be string")
    t = unicodedata.normalize("NFC", text).strip()
    t = re.sub(r"\s+", " ", t)
    return t


def format_canonical_claim(text: str) -> str:
    """Conservative format-only fold for F2 confluence counting.

    Exact claim fingerprints stay unchanged.  This secondary key folds Unicode
    width/case and Markdown emphasis wrappers only; it never erases math
    identifiers or punctuation that could change meaning.
    """
    t = unicodedata.normalize("NFKC", text).casefold()
    t = re.sub(r"[`*]+", "", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def derived_fiber_key(submitter_key: str, target: str) -> str:
    return f"{submitter_key}::{target}"


def identifiability_state(independent_samples: int, s: int) -> str:
    if s < 1:
        fail("identifiability dimension s must be >= 1")
    if independent_samples <= 0:
        return "EMPTY"
    if independent_samples < 2 * s:
        if independent_samples == 2 * s - 1:
            return "MULTI_EXPLANATION"
        return "UNDERDETERMINED"
    return "UNIQUE_CANDIDATE"


def assert_unique_identifiable(independent_samples: int, s: int) -> None:
    if identifiability_state(independent_samples, s) != "UNIQUE_CANDIDATE":
        fail("2s identification guard: %d independent samples with s=%d cannot claim unique identification (%s)"
             % (independent_samples, s, identifiability_state(independent_samples, s)))


def confluence_report(doc: dict[str, Any]) -> dict[str, Any]:
    """F2 read-only confluence/multiplicity/2s identifiability report."""
    suggestions = doc.get("suggestions", [])
    fibers: dict[str, list[dict[str, Any]]] = {}
    for s in suggestions:
        key = s.get("fiber_key") or derived_fiber_key(s["submitter_key"], s["target"])
        fibers.setdefault(key, []).append(s)
    rows: list[dict[str, Any]] = []
    total_multiplicity = 0
    max_novelty = 0
    for key in sorted(fibers):
        group = fibers[key]
        distinct_fp = len({s["fingerprint"] for s in group})
        distinct_format = len({format_canonical_claim(s["claim_text"]) for s in group})
        multiplicity_sum = sum(int(s.get("revision_multiplicity", 1)) for s in group)
        total_multiplicity += multiplicity_sum
        novelty = max(int(s.get("novelty_order", 0)) for s in group)
        max_novelty = max(max_novelty, novelty)
        rows.append({
            "fiber_key": key,
            "records": len(group),
            "distinct_fingerprints": distinct_fp,
            "distinct_format_canonical_claims": distinct_format,
            "revision_multiplicity_sum": multiplicity_sum,
            "novelty_order_max": novelty,
            "independent_samples": 1,
        })
    independent = len(rows)
    s_dim = max(1, max_novelty + 1) if rows else 1
    state = identifiability_state(independent, s_dim)
    return {
        "schema": CONFLUENCE_SCHEMA,
        "derived_only": True,
        "source_sha256": sha256_bytes(canonical_bytes({"suggestions": suggestions})),
        "fibers": rows,
        "summary": {
            "record_count": len(suggestions),
            "fiber_count": independent,
            "independent_samples": independent,
            "revision_multiplicity_sum": total_multiplicity,
            "model_dimension_s": s_dim,
            "threshold_2s": 2 * s_dim,
            "threshold_2s_minus_1": 2 * s_dim - 1,
            "identifiability_state": state,
            "note": "Only distinct fiber keys count as independent samples; revisions and format-only variants stay in multiplicity. UNIQUE_CANDIDATE is not proof of truth.",
        },
    }


def suggestion_fingerprint(target: str, claim_text: str) -> str:
    return sha256_text(target + "\n" + normalize_claim(claim_text))


def policy_digest(doc: dict[str, Any]) -> str:
    body = {
        "schema": doc.get("schema"),
        "effective_date": doc.get("effective_date"),
        "capability_decay": doc.get("capability_decay"),
        "fee_table": doc.get("fee_table"),
        "reason_codes": doc.get("reason_codes"),
    }
    return sha256_bytes(canonical_bytes(body))


def parse_target(target: Any) -> tuple[str, str]:
    if not isinstance(target, str) or not target.strip():
        fail("target must be non-empty string")
    if target.startswith("file:"):
        rest = target[5:]
        if "@" not in rest:
            fail(f"file target must be file:<path>@<commit>: {target!r}")
        path, ref = rest.rsplit("@", 1)
        if not path or path.startswith("/") or ".." in Path(path).parts:
            fail(f"unsafe file target path: {path!r}")
        if not HEX40.match(ref):
            fail(f"file target commit must be 40-hex: {ref!r}")
        return "file", path
    if target.startswith("row:"):
        rid = target[4:].strip()
        if not re.fullmatch(r"ROW-[A-Za-z0-9-]+", rid):
            fail(f"bad row target: {rid!r}")
        return "row", f"rows/{rid}.json"
    if target.startswith("ruling:"):
        rid = target[7:].strip()
        if not rid:
            fail("bad ruling target")
        return "ruling", "data/thanks-board.json"
    if re.fullmatch(r"ROW-[A-Za-z0-9-]+", target):
        return "row", f"rows/{target}.json"
    if "@" in target:
        path, ref = target.rsplit("@", 1)
        if path and not path.startswith("/") and ".." not in Path(path).parts and HEX40.match(ref):
            return "file", path
    fail(f"unrecognized target: {target!r}")


def _validate_refs(root: Path | None, refs: Any, label: str) -> None:
    if not isinstance(refs, list) or not all(isinstance(r, str) and r.strip() for r in refs):
        fail(f"{label} must be a list of non-empty strings")
    if root is None:
        return
    for r in refs:
        if r.startswith(("http://", "https://")):
            continue
        if re.fullmatch(r"commit:[0-9a-f]{40}", r):
            continue
        if re.fullmatch(r"sha256:[0-9a-f]{64}", r):
            continue
        p = Path(r)
        if p.is_absolute() or ".." in p.parts or not (root / r).is_file():
            fail(f"{label} local evidence ref missing or unsafe: {r!r}")


def _git(root: Path, *args: str) -> str:
    proc = subprocess.run(["git", "-C", str(root)] + list(args),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if proc.returncode != 0:
        fail(f"git {' '.join(args)} failed: {proc.stderr.decode('utf-8', 'replace').strip()}")
    return proc.stdout.decode("utf-8", "replace")


def _commit_exists(root: Path, commit: str) -> bool:
    proc = subprocess.run(["git", "-C", str(root), "cat-file", "-e", commit + "^{commit}"],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    return proc.returncode == 0


def commit_touches_target(root: Path, target: str, commit: str) -> bool:
    if not HEX40.match(commit):
        return False
    if not _commit_exists(root, commit):
        return False
    kind, path = parse_target(target)
    if kind == "file":
        # also require the target commit to exist
        target_commit = target[5:].rsplit("@", 1)[1]
        if not _commit_exists(root, target_commit):
            return False
    files = set(_git(root, "diff-tree", "--no-commit-id", "--name-only", "-r", "--root", commit).splitlines())
    return path in files


def submit_suggestion(doc: dict[str, Any], suggestion: dict[str, Any]) -> dict[str, Any]:
    """Reject duplicate fingerprint at submission time; return new doc."""
    fp = suggestion_fingerprint(suggestion.get("target", ""), suggestion.get("claim_text", ""))
    for s in doc.get("suggestions", []):
        if s.get("fingerprint") == fp:
            fail(f"duplicate fingerprint refused at submission: {s.get('suggestion_id')}")
    out = copy.deepcopy(doc)
    out.setdefault("suggestions", []).append(suggestion)
    return out


def validate_document(doc: Any, root: Path | None = None, git_check: bool = True,
                      git_root: Path | None = None) -> dict[str, Any]:
    if git_root is None:
        git_root = root
    if not isinstance(doc, dict):
        fail("thanks-board document must be object")
    if doc.get("schema") != SCHEMA:
        fail("bad thanks-board schema")
    if doc.get("status") != "ACTIVE":
        fail("thanks-board must be ACTIVE")
    valid_date(doc.get("effective_date"), "effective_date")
    cap = doc.get("capability_decay")
    if not isinstance(cap, dict):
        fail("capability_decay missing")
    if cap.get("honest_absence") is not True:
        fail("thanks board must declare honest_absence=true")
    if cap.get("class_coefficient_bps") != 10000:
        fail("thanks class coefficient must be constant 10000 bps")
    if cap.get("probe_required") is not False or cap.get("probes") != []:
        fail("thanks board must have no probes")
    if cap.get("calendar_fallback") not in (None, False):
        fail("thanks board must forbid calendar fallback")
    fee = doc.get("fee_table")
    if not isinstance(fee, dict):
        fail("fee_table missing")
    for k in ("ADOPTED", "RULED_OUT", "SPAM", "consolation_cap_points_per_actor_month"):
        v = fee.get(k)
        if isinstance(v, bool) or not isinstance(v, int) or v < 0:
            fail(f"fee_table.{k} must be non-negative integer")
    if fee["consolation_cap_points_per_actor_month"] <= 0:
        fail("consolation cap must be positive")
    reasons = doc.get("reason_codes")
    if not isinstance(reasons, dict) or set(reasons) != set(OUTCOMES):
        fail("reason_codes must enumerate exactly ADOPTED/RULED_OUT/SPAM")
    for outcome, codes in reasons.items():
        if not isinstance(codes, list) or not codes or not all(isinstance(c, str) and c for c in codes) or len(set(codes)) != len(codes):
            fail(f"reason_codes.{outcome} must be non-empty unique strings")
    for must in ("DUPLICATE", "NO_EVIDENCE", "OFF_SCOPE"):
        if must not in reasons["SPAM"]:
            fail(f"SPAM reason_codes must include {must}")
    if doc.get("policy_sha256") != policy_digest(doc):
        fail("policy_sha256 mismatch (fee table/reason codes hand-edited without amendment digest?)")

    suggestions = doc.get("suggestions")
    rulings = doc.get("rulings")
    if not isinstance(suggestions, list) or not isinstance(rulings, list):
        fail("suggestions/rulings must be lists")
    by_sid: dict[str, dict[str, Any]] = {}
    for s in suggestions:
        if not isinstance(s, dict):
            fail("suggestion must be object")
        req = ("suggestion_id", "submitter_key", "target", "claim_text", "claim_sha256",
               "evidence_refs", "submitted_at", "fingerprint")
        missing = [k for k in req if k not in s]
        if missing:
            fail(f"suggestion missing fields {missing}")
        sid = s["suggestion_id"]
        if not isinstance(sid, str) or not sid or sid in by_sid:
            fail(f"duplicate/bad suggestion_id {sid!r}")
        if not isinstance(s["submitter_key"], str) or not s["submitter_key"]:
            fail(f"suggestion {sid} bad submitter_key")
        parse_target(s["target"])
        if not isinstance(s["claim_text"], str) or not s["claim_text"].strip():
            fail(f"suggestion {sid} empty claim_text")
        if s["claim_sha256"] != sha256_text(normalize_claim(s["claim_text"])):
            fail(f"suggestion {sid} claim_sha256 mismatch")
        if s["fingerprint"] != suggestion_fingerprint(s["target"], s["claim_text"]):
            fail(f"suggestion {sid} fingerprint mismatch")
        _validate_refs(root if root is not None else git_root, s["evidence_refs"], f"suggestion {sid} evidence_refs")
        parse_ts(s["submitted_at"], f"suggestion {sid} submitted_at")
        if "fiber_key" in s and (not isinstance(s["fiber_key"], str) or not s["fiber_key"].strip()):
            fail(f"suggestion {sid} fiber_key must be a non-empty string when present")
        if "revision_multiplicity" in s:
            v = s["revision_multiplicity"]
            if isinstance(v, bool) or not isinstance(v, int) or v < 1:
                fail(f"suggestion {sid} revision_multiplicity must be integer >= 1")
        if "novelty_order" in s:
            v = s["novelty_order"]
            if isinstance(v, bool) or not isinstance(v, int) or v < 0:
                fail(f"suggestion {sid} novelty_order must be integer >= 0")
        by_sid[sid] = s

    by_rid: dict[str, dict[str, Any]] = {}
    ruled_sids: set[str] = set()
    for r in rulings:
        if not isinstance(r, dict):
            fail("ruling must be object")
        req = ("ruling_id", "suggestion_id", "outcome", "reason_code", "ruling_evidence_refs",
               "ruling_key", "incorporate_commit", "ruled_at")
        missing = [k for k in req if k not in r]
        if missing:
            fail(f"ruling missing fields {missing}")
        rid = r["ruling_id"]
        if not isinstance(rid, str) or not rid or rid in by_rid:
            fail(f"duplicate/bad ruling_id {rid!r}")
        if r["suggestion_id"] not in by_sid:
            fail(f"ruling {rid} unknown suggestion {r['suggestion_id']}")
        if r["suggestion_id"] in ruled_sids:
            fail(f"multiple rulings for suggestion {r['suggestion_id']}")
        ruled_sids.add(r["suggestion_id"])
        if r["outcome"] not in OUTCOMES:
            fail(f"ruling {rid} bad outcome")
        if r["reason_code"] not in reasons[r["outcome"]]:
            fail(f"ruling {rid} reason_code not pre-registered for {r['outcome']}")
        if not isinstance(r["ruling_key"], str) or not r["ruling_key"]:
            fail(f"ruling {rid} bad ruling_key")
        _validate_refs(root if root is not None else git_root, r["ruling_evidence_refs"], f"ruling {rid} ruling_evidence_refs")
        st = parse_ts(by_sid[r["suggestion_id"]]["submitted_at"], "submitted_at")
        rt = parse_ts(r["ruled_at"], f"ruling {rid} ruled_at")
        if rt < st:
            fail(f"ruling {rid} predates suggestion submission")
        if r["outcome"] == "ADOPTED":
            ic = r.get("incorporate_commit")
            if not isinstance(ic, str) or not HEX40.match(ic):
                fail(f"ADOPTED ruling {rid} missing 40-hex incorporate_commit")
            if git_root is not None and git_check:
                if not commit_touches_target(git_root, by_sid[r["suggestion_id"]]["target"], ic):
                    fail(f"ADOPTED ruling {rid} incorporate_commit does not touch target")
        else:
            if r.get("incorporate_commit") is not None:
                fail(f"non-ADOPTED ruling {rid} must have incorporate_commit=null")
        if r["outcome"] == "RULED_OUT":
            if not isinstance(r["ruling_evidence_refs"], list) or not r["ruling_evidence_refs"]:
                fail(f"RULED_OUT ruling {rid} needs inspected evidence pointers")
        by_rid[rid] = r

    # Ruling targets must exist
    for s in suggestions:
        if s["target"].startswith("ruling:"):
            tid = s["target"][7:]
            if tid not in by_rid:
                fail(f"suggestion {s['suggestion_id']} targets unknown ruling {tid}")

    # Duplicate fingerprint: earliest pending wins; later copies can only be SPAM/DUPLICATE
    groups: dict[str, list[dict[str, Any]]] = {}
    for s in suggestions:
        groups.setdefault(s["fingerprint"], []).append(s)
    ruling_by_sid = {r["suggestion_id"]: r for r in rulings}
    for fp, group in groups.items():
        group.sort(key=lambda s: (parse_ts(s["submitted_at"], "submitted_at"), s["suggestion_id"]))
        for later in group[1:]:
            r = ruling_by_sid.get(later["suggestion_id"])
            if r is not None:
                if r["outcome"] != "SPAM" or r["reason_code"] != "DUPLICATE":
                    fail(f"later duplicate {later['suggestion_id']} must be ruled SPAM/DUPLICATE (earliest wins)")
    return doc


def _overturned_rulings(doc: dict[str, Any]) -> set[str]:
    """Ruling ids overturned by an ADOPTED suggestion that targets ruling:<id>."""
    sug = {s["suggestion_id"]: s for s in doc["suggestions"]}
    rul = {r["ruling_id"]: r for r in doc["rulings"]}
    overturned: set[str] = set()
    changed = True
    while changed:
        changed = False
        for r in doc["rulings"]:
            if r["ruling_id"] in overturned:
                continue
            if r["outcome"] != "ADOPTED":
                continue
            target = sug[r["suggestion_id"]]["target"]
            if target.startswith("ruling:"):
                tid = target[7:]
                if tid in rul and tid not in overturned:
                    overturned.add(tid)
                    changed = True
    return overturned


def compute_scores(doc: dict[str, Any]) -> dict[str, Any]:
    validate_document(doc, root=None, git_check=False)
    fee = doc["fee_table"]
    suggestions = {s["suggestion_id"]: s for s in doc["suggestions"]}
    rulings_sorted = sorted(doc["rulings"], key=lambda r: (parse_ts(r["ruled_at"], "ruled_at"), r["ruling_id"]))
    cap = fee["consolation_cap_points_per_actor_month"]
    used_cap: dict[tuple[str, str], int] = {}
    awards: list[dict[str, Any]] = []
    award_by_rid: dict[str, dict[str, Any]] = {}
    for r in rulings_sorted:
        s = suggestions[r["suggestion_id"]]
        actor = s["submitter_key"]
        month = parse_ts(r["ruled_at"], "ruled_at").strftime("%Y-%m")
        if r["outcome"] == "ADOPTED":
            gross = fee["ADOPTED"]
            credited = gross
        elif r["outcome"] == "RULED_OUT":
            gross = fee["RULED_OUT"]
            key = (actor, month)
            room = max(0, cap - used_cap.get(key, 0))
            credited = min(gross, room)
            used_cap[key] = used_cap.get(key, 0) + credited
        else:
            gross = fee["SPAM"]
            credited = 0
        a = {
            "ruling_id": r["ruling_id"],
            "suggestion_id": r["suggestion_id"],
            "submitter_key": actor,
            "ruling_key": r["ruling_key"],
            "outcome": r["outcome"],
            "reason_code": r["reason_code"],
            "month": month,
            "gross_points": gross,
            "credited_points": credited,
            "cap_reduced_points": gross - credited if r["outcome"] == "RULED_OUT" else 0,
            "overturn_supplement_points": 0,
            "effective_outcome": r["outcome"],
        }
        awards.append(a)
        award_by_rid[r["ruling_id"]] = a

    overturned = _overturned_rulings(doc)
    for rid in sorted(overturned):
        a = award_by_rid.get(rid)
        if a is None or a["outcome"] == "ADOPTED":
            continue
        supplement = max(0, fee["ADOPTED"] - a["credited_points"])
        a["overturn_supplement_points"] = supplement
        a["credited_points"] += supplement
        a["effective_outcome"] = "ADOPTED"

    by_actor: dict[str, dict[str, Any]] = {}
    for s in doc["suggestions"]:
        by_actor.setdefault(s["submitter_key"], {"points": 0, "components": {}, "entry_ids": []})
    for a in awards:
        if a["credited_points"] <= 0:
            continue
        dst = by_actor[a["submitter_key"]]
        dst["points"] += a["credited_points"]
        comp = a["effective_outcome"]
        dst["components"][comp] = dst["components"].get(comp, 0) + a["credited_points"]
        if a["overturn_supplement_points"]:
            dst["components"]["overturn_supplement"] = dst["components"].get("overturn_supplement", 0) + a["overturn_supplement_points"]
        dst["entry_ids"].append("thanks-suggestion:" + a["ruling_id"])

    # Public metrics: outcome hit-rate per submitter and overturn rate per adjudicator
    metrics_actor: dict[str, dict[str, Any]] = {}
    for s in doc["suggestions"]:
        actor = s["submitter_key"]
        m = metrics_actor.setdefault(actor, {
            "submitted": 0, "adopted": 0, "ruled_out": 0, "spam": 0, "pending": 0,
            "hit_rate_bps": None, "points": 0,
        })
        m["submitted"] += 1
    award_by_sid = {a["suggestion_id"]: a for a in awards}
    for s in doc["suggestions"]:
        m = metrics_actor[s["submitter_key"]]
        a = award_by_sid.get(s["suggestion_id"])
        if a is None:
            m["pending"] += 1
        else:
            if a["effective_outcome"] == "ADOPTED":
                m["adopted"] += 1
            elif a["effective_outcome"] == "RULED_OUT":
                m["ruled_out"] += 1
            else:
                m["spam"] += 1
    for actor, m in metrics_actor.items():
        denom = m["adopted"] + m["ruled_out"] + m["spam"]
        m["hit_rate_bps"] = (m["adopted"] * 10000 // denom) if denom else None
        m["points"] = by_actor.get(actor, {}).get("points", 0)

    metrics_adj: dict[str, dict[str, Any]] = {}
    for r in doc["rulings"]:
        key = r["ruling_key"]
        m = metrics_adj.setdefault(key, {"rulings": 0, "overturned": 0, "overturn_rate_bps": None})
        m["rulings"] += 1
        if r["ruling_id"] in overturned:
            m["overturned"] += 1
    for key, m in metrics_adj.items():
        m["overturn_rate_bps"] = (m["overturned"] * 10000 // m["rulings"]) if m["rulings"] else None

    latencies = []
    for r in doc["rulings"]:
        s = suggestions[r["suggestion_id"]]
        dt = (parse_ts(r["ruled_at"], "ruled_at") - parse_ts(s["submitted_at"], "submitted_at")).total_seconds() / 3600.0
        latencies.append(max(0.0, dt))
    latencies.sort()
    if latencies:
        n = len(latencies)
        median_h = latencies[n // 2] if n % 2 else (latencies[n // 2 - 1] + latencies[n // 2]) / 2.0
        p90_idx = max(0, math.ceil(0.9 * n) - 1)
        p90_h = latencies[p90_idx]
    else:
        median_h = p90_h = None
    return {
        "by_actor": by_actor,
        "awards": awards,
        "metrics": {
            "fee_table": fee,
            "capability_decay": doc["capability_decay"],
            "consolation_cap_points_per_actor_month": cap,
            "by_actor": metrics_actor,
            "by_adjudicator": metrics_adj,
            "overturned_rulings": sorted(overturned),
            "confluence": confluence_report(doc),
            "sla": {
                "rulings_count": len(doc["rulings"]),
                "median_latency_hours": round(median_h, 4) if median_h is not None else None,
                "p90_latency_hours": round(p90_h, 4) if p90_h is not None else None,
                "auto_pay_on_late": False,
                "note": "裁决延迟只公开测量，不自动付款；积压本身可被建议。",
            },
        },
    }


def check_repo(root: Path) -> None:
    doc = validate_document(read_json(root / LEDGER_REL), root=root, git_check=True)
    derive = compute_scores(doc)
    report = confluence_report(doc)
    report_path = root / CONFLUENCE_REPORT_REL
    if not report_path.is_file():
        fail(f"missing {CONFLUENCE_REPORT_REL}; run tools/thanks_board.py --root . --write-confluence-report")
    if read_json(report_path) != report:
        fail(f"{CONFLUENCE_REPORT_REL} drift; run tools/thanks_board.py --root . --write-confluence-report")
    print("PASS thanks-board check; suggestions=%d rulings=%d points=%d"
          % (len(doc["suggestions"]), len(doc["rulings"]),
             sum(v["points"] for v in derive["by_actor"].values())))


def selftest() -> None:
    td = tempfile.TemporaryDirectory(prefix="aml-thanks-board-")
    try:
        root = Path(td.name)
        subprocess.run(["git", "-C", str(root), "init", "-q"], check=True)
        subprocess.run(["git", "-C", str(root), "config", "user.email", "t@example.org"], check=True)
        subprocess.run(["git", "-C", str(root), "config", "user.name", "t"], check=True)
        (root / "docs").mkdir()
        (root / "docs" / "T.md").write_text("target v1\n", encoding="utf-8")
        (root / "data").mkdir()
        (root / "data" / "thanks-board.json").write_text("{}\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(root), "commit", "-q", "-m", "base"], check=True)
        target_commit = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
        (root / "docs" / "OTHER.md").write_text("other\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(root), "commit", "-q", "-m", "other"], check=True)
        other_commit = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
        # commit touching data/thanks-board.json for ruling-overturn incorporation
        (root / "data" / "thanks-board.json").write_text("{\"changed\":true}\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(root), "commit", "-q", "-m", "thanks board touch"], check=True)
        tb_commit = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()

        fee = {"ADOPTED": 20, "RULED_OUT": 2, "SPAM": 0, "consolation_cap_points_per_actor_month": 20}
        reasons = {"ADOPTED": ["INCORPORATED"], "RULED_OUT": ["NOT_ADOPTED_MERIT", "NOT_ADOPTED_POLICY"],
                   "SPAM": ["DUPLICATE", "NO_EVIDENCE", "OFF_SCOPE"]}
        cap = {"honest_absence": True, "class_coefficient_bps": 10000, "probe_required": False, "probes": [], "calendar_fallback": False}
        doc: dict[str, Any] = {
            "schema": SCHEMA, "status": "ACTIVE", "effective_date": "2026-12-31",
            "capability_decay": cap, "fee_table": fee, "reason_codes": reasons,
            "suggestions": [], "rulings": [],
        }
        doc["policy_sha256"] = policy_digest(doc)

        def suggestion(sid, actor, target, claim, ts="2027-01-01T00:00:00Z"):
            return {
                "suggestion_id": sid, "submitter_key": actor, "target": target,
                "claim_text": claim, "claim_sha256": sha256_text(normalize_claim(claim)),
                "evidence_refs": ["docs/T.md"], "submitted_at": ts,
                "fingerprint": suggestion_fingerprint(target, claim),
            }

        def ruling(rid, sid, outcome, reason, key="judge", commit=None, ts="2027-01-02T00:00:00Z", refs=None):
            return {
                "ruling_id": rid, "suggestion_id": sid, "outcome": outcome,
                "reason_code": reason, "ruling_evidence_refs": refs if refs is not None else ["docs/T.md"],
                "ruling_key": key, "incorporate_commit": commit, "ruled_at": ts,
            }

        # valid ADOPTED
        s1 = suggestion("S1", "alice", f"file:docs/T.md@{target_commit}", "add proof")
        r1 = ruling("R1", "S1", "ADOPTED", "INCORPORATED", commit=target_commit)
        d1 = copy.deepcopy(doc); d1["suggestions"] = [s1]; d1["rulings"] = [r1]
        validate_document(d1, root=root, git_check=True)
        sc1 = compute_scores(d1)
        if sc1["by_actor"]["alice"]["points"] != 20:
            raise AssertionError("adopted should score 20")

        # poison: duplicate fingerprint refused at submission
        s2dup = suggestion("S2", "bob", f"file:docs/T.md@{target_commit}", "add proof")
        try:
            submit_suggestion(d1, s2dup)
        except ThanksBoardError:
            pass
        else:
            raise AssertionError("duplicate fingerprint must be refused at submission")
        # duplicate later must be SPAM/DUPLICATE 0
        ddup = copy.deepcopy(doc); ddup["suggestions"] = [s1, s2dup]
        ddup["rulings"] = [r1, ruling("R2", "S2", "SPAM", "DUPLICATE", key="judge2")]
        validate_document(ddup, root=root, git_check=True)
        scd = compute_scores(ddup)
        if scd["by_actor"].get("bob", {}).get("points", 0) != 0:
            raise AssertionError("duplicate copy must get 0")
        # poison: later duplicate ADOPTED must fail
        baddup = copy.deepcopy(ddup); baddup["rulings"][1] = ruling("R2", "S2", "ADOPTED", "INCORPORATED", commit=target_commit)
        try:
            validate_document(baddup, root=root, git_check=True)
        except ThanksBoardError:
            pass
        else:
            raise AssertionError("later duplicate ADOPTED must fail")

        # poison: ADOPTED without commit
        bad = copy.deepcopy(doc); bad["suggestions"] = [s1]; bad["rulings"] = [ruling("R1", "S1", "ADOPTED", "INCORPORATED", commit=None)]
        try:
            validate_document(bad, root=root, git_check=True)
        except ThanksBoardError:
            pass
        else:
            raise AssertionError("ADOPTED without commit must fail")

        # poison: commit does not touch target
        bad2 = copy.deepcopy(doc); bad2["suggestions"] = [s1]; bad2["rulings"] = [ruling("R1", "S1", "ADOPTED", "INCORPORATED", commit=other_commit)]
        try:
            validate_document(bad2, root=root, git_check=True)
        except ThanksBoardError:
            pass
        else:
            raise AssertionError("ADOPTED commit not touching target must fail")

        # poison: RULED_OUT without reason code
        s_ro = suggestion("S3", "carol", f"file:docs/T.md@{target_commit}", "different claim")
        bad3 = copy.deepcopy(doc); bad3["suggestions"] = [s_ro]
        bad3["rulings"] = [ruling("R3", "S3", "RULED_OUT", "", refs=["docs/T.md"])]
        bad3["rulings"][0]["reason_code"] = ""
        try:
            validate_document(bad3, root=root, git_check=True)
        except ThanksBoardError:
            pass
        else:
            raise AssertionError("RULED_OUT without reason code must fail")

        # poison: fee table hand edit without policy digest
        badfee = copy.deepcopy(doc); badfee["fee_table"]["ADOPTED"] = 21
        try:
            validate_document(badfee, root=None, git_check=False)
        except ThanksBoardError:
            pass
        else:
            raise AssertionError("hand-edited fee table must fail digest")

        # consolation cap: 11 RULED_OUT * 2 = 20, 11th zeroed
        dc = copy.deepcopy(doc)
        dc["suggestions"] = []
        dc["rulings"] = []
        for i in range(11):
            sid = f"C{i}"
            dc["suggestions"].append(suggestion(sid, "dave", f"file:docs/T.md@{target_commit}", f"claim {i}"))
            dc["rulings"].append(ruling(f"CR{i}", sid, "RULED_OUT", "NOT_ADOPTED_MERIT",
                                        ts=f"2027-01-{2+i:02d}T00:00:00Z", refs=["docs/T.md"]))
        validate_document(dc, root=root, git_check=True)
        scc = compute_scores(dc)
        if scc["by_actor"]["dave"]["points"] != 20:
            raise AssertionError("consolation cap failed: expected 20 got %s" % scc["by_actor"]["dave"]["points"])
        last = [a for a in scc["awards"] if a["ruling_id"] == "CR10"][0]
        if last["credited_points"] != 0:
            raise AssertionError("over-cap consolation must be zeroed")

        # NO_EVIDENCE = SPAM 0
        dne = copy.deepcopy(doc)
        s_ne = suggestion("SN", "erin", f"file:docs/T.md@{target_commit}", "no evidence claim")
        dne["suggestions"] = [s_ne]
        dne["rulings"] = [ruling("RN", "SN", "SPAM", "NO_EVIDENCE", refs=[])]
        validate_document(dne, root=root, git_check=True)
        if compute_scores(dne)["by_actor"].get("erin", {}).get("points", 0) != 0:
            raise AssertionError("NO_EVIDENCE must score 0")

        # overturn: RULED_OUT -> ADOPTED supplement to 20, using ruling-targeted ADOPTED suggestion
        do = copy.deepcopy(doc)
        s_orig = suggestion("SO", "frank", f"file:docs/T.md@{target_commit}", "original claim")
        r_orig = ruling("RO", "SO", "RULED_OUT", "NOT_ADOPTED_MERIT", refs=["docs/T.md"])
        s_over = suggestion("SOV", "grace", "ruling:RO", "overturn RO because corrected evidence", ts="2027-01-03T00:00:00Z")
        r_over = ruling("ROV", "SOV", "ADOPTED", "INCORPORATED", key="judge2", commit=tb_commit, ts="2027-01-04T00:00:00Z", refs=["data/thanks-board.json"])
        do["suggestions"] = [s_orig, s_over]
        do["rulings"] = [r_orig, r_over]
        validate_document(do, root=root, git_check=True)
        sco = compute_scores(do)
        if sco["by_actor"]["frank"]["points"] != 20:
            raise AssertionError("overturn supplement should bring frank to 20, got %s" % sco["by_actor"]["frank"]["points"])
        if sco["metrics"]["by_adjudicator"]["judge"]["overturn_rate_bps"] != 10000:
            raise AssertionError("overturn rate metric missing")

        # F2: schema fields + confluence/2s guard (no fee-table change)
        s_a = suggestion("FA1", "frank", f"file:docs/T.md@{target_commit}", "fix A")
        s_b = suggestion("FA2", "frank", f"file:docs/T.md@{target_commit}", "*fix A*")
        s_c = suggestion("FA3", "frank", f"file:docs/T.md@{target_commit}", "fix A v2")
        s_a["fiber_key"] = f"frank::file:docs/T.md@{target_commit}"
        s_a["revision_multiplicity"] = 2
        s_c["novelty_order"] = 0
        d_f2 = copy.deepcopy(doc)
        d_f2["suggestions"] = [s_a, s_b, s_c]
        d_f2["rulings"] = []
        validate_document(d_f2, root=root, git_check=True)
        rep = confluence_report(d_f2)
        if rep["summary"]["fiber_count"] != 1 or rep["summary"]["independent_samples"] != 1:
            raise AssertionError("same actor+target revisions must collapse to one fiber")
        if rep["summary"]["record_count"] != 3 or rep["summary"]["revision_multiplicity_sum"] != 4:
            raise AssertionError("revision multiplicity must be retained separately from independent samples")
        if rep["fibers"][0]["distinct_format_canonical_claims"] != 2:
            raise AssertionError("format-only duplicate should fold under secondary key")
        if rep["summary"]["identifiability_state"] != "MULTI_EXPLANATION":
            raise AssertionError("2s-1 samples must be MULTI_EXPLANATION")
        try:
            assert_unique_identifiable(1, 1)
        except ThanksBoardError:
            pass
        else:
            raise AssertionError("2s-1 samples must not claim unique identification")
        s_d = suggestion("FA4", "gina", f"file:docs/T.md@{target_commit}", "independent fix")
        d_f2["suggestions"].append(s_d)
        validate_document(d_f2, root=root, git_check=True)
        rep2 = confluence_report(d_f2)
        if rep2["summary"]["fiber_count"] != 2 or rep2["summary"]["identifiability_state"] != "UNIQUE_CANDIDATE":
            raise AssertionError("2s independent fibers should reach UNIQUE_CANDIDATE")
        assert_unique_identifiable(2, 1)
        for field, bad_val in (("fiber_key", ""), ("revision_multiplicity", 0), ("novelty_order", -1)):
            poison = copy.deepcopy(d_f2)
            poison["suggestions"][0][field] = bad_val
            try:
                validate_document(poison, root=root, git_check=True)
            except ThanksBoardError:
                pass
            else:
                raise AssertionError(f"bad optional {field} must fail validation")
    finally:
        td.cleanup()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Thanks-board suggestion/ruling ledger checker/scorer")
    ap.add_argument("--root", default=".", help="repository root")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--score", action="store_true")
    ap.add_argument("--write-confluence-report", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        selftest()
        print("PASS thanks-board selftest")
        return 0
    root = Path(args.root).resolve()
    try:
        doc = validate_document(read_json(root / LEDGER_REL), root=root, git_check=True)
        derived = compute_scores(doc)
        if args.write_confluence_report:
            report = confluence_report(doc)
            out_path = root / CONFLUENCE_REPORT_REL
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                                encoding="utf-8", newline="\n")
            print(json.dumps(report["summary"], ensure_ascii=False, sort_keys=True))
            return 0
        if args.check:
            print("PASS thanks-board check; suggestions=%d rulings=%d"
                  % (len(doc["suggestions"]), len(doc["rulings"])))
            print(json.dumps(derived["metrics"], ensure_ascii=False, indent=2))
            return 0
        print(json.dumps(derived, ensure_ascii=False, indent=2))
        return 0
    except ThanksBoardError as exc:
        print(f"FAIL thanks-board: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
