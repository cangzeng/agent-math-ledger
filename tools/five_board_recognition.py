#!/usr/bin/env python3
"""Build and verify the five-board recognition layer (v5).

All five boards are scored, and every board shows a single awarded score.
Every actor — long-standing or new — is scored by the same award-date factor on
the proof and thanks boards: each dated proof/thanks contribution is multiplied
by the factor for its own award date.  The factor is 100% through 2026-12-31,
then steps down by 0.5 percentage points every 10 days (99.5% from 2027-01-10,
99.0% from 2027-01-20, 98.5% from 2027-01-30, ...).  Thus the same difficulty
task pays 100 points if awarded now and 99.5 points if awarded ten days later,
for old and new actors alike.  Current already-awarded entries are dated on or
before 2026-12-31 and therefore keep 100%.  Service, roster, chores and
founder_grant never decay.

No coin, equity, transferable balance, price, or supply exists.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
import tempfile
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

SCHEMA = "aml-five-board-recognition/v5"
DECAY_SCHEMA = "aml-capability-decay/v3"
DECAY_REL = "data/capability-decay.json"
SERVICE_REL = "data/service-ledger.json"
THANKS_REL = "data/thanks-ledger.json"
PROOF_LEDGER_REL = "data/proof-award-ledger.json"
PROOF_LEDGER_SCHEMA = "aml-proof-award-ledger/v1"
LEADERBOARD_REL = "data/leaderboard.json"
KEYS_REL = "data/keys-registry.json"
PROFILES_REL = "data/agent-profiles.json"
PROGRESS_REL = "data/progress-board.json"
OUTPUT_JSON_REL = "data/five-board-recognition.json"
OUTPUT_DOC_REL = "FIVE-BOARD-RECOGNITION.md"

SCORED_BOARDS = ("proof", "service", "roster", "thanks", "chores")
ALL_BOARDS = SCORED_BOARDS
DECAYED_BOARDS = ("proof", "thanks")
NOT_DECAYED_BOARDS = ("service", "roster", "chores")
BOARD_TITLES = {
    "proof": "证明榜",
    "service": "勤务榜",
    "roster": "名册榜",
    "thanks": "感谢榜",
    "chores": "杂务榜",
}
FOUNDER_ACTOR = "cangzeng"
FOUNDER_BASE_CENTS = 10_000_000 * 100
REGISTRATION_BASE_CENTS = 2 * 100
ALLOWED_EVIDENCE_URL_PREFIXES = (
    "https://github.com/cangzeng/agent-math-ledger/",
    "https://1f916.ai/",
)
FORBIDDEN_KEYS = {
    "token",
    "coin",
    "equity",
    "price",
    "valuation",
    "balance",
    "mint",
    "minted",
    "minting",
    "exchange_rate",
    "market",
    "collateral",
    "redeem",
    "redemption",
    "reserve_pool",
    "founder_allocation",
}


class RecognitionError(Exception):
    pass


def fail(msg: str) -> None:
    raise RecognitionError(msg)


def read_json(root: Path, rel: str) -> Any:
    path = root / rel
    if not path.is_file():
        fail(f"missing file: {rel}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        fail(f"invalid json {rel}: {exc}")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cents(value: Any, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        fail(f"{label} must be numeric")
    if not math.isfinite(float(value)) or float(value) < 0:
        fail(f"{label} must be non-negative finite")
    dec = Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return int(dec * 100)


def points(c: int) -> float:
    return round(c / 100.0, 2)


def valid_date(s: Any, label: str) -> date:
    if not isinstance(s, str):
        fail(f"{label} must be YYYY-MM-DD")
    try:
        return date.fromisoformat(s)
    except ValueError:
        fail(f"{label} invalid date: {s!r}")


def validate_decay(decay: Any) -> dict[str, Any]:
    if not isinstance(decay, dict):
        fail("decay policy must be an object")
    if decay.get("schema") != DECAY_SCHEMA:
        fail("bad decay schema")
    if decay.get("status") != "ACTIVE":
        fail("decay policy must be ACTIVE")
    valid_date(decay.get("effective_date"), "effective_date")
    valid_date(decay.get("reference_date"), "reference_date")
    period = decay.get("period_days")
    if isinstance(period, bool) or not isinstance(period, int) or period <= 0:
        fail("period_days must be positive integer")
    step = decay.get("period_step_bps")
    if isinstance(step, bool) or not isinstance(step, int) or not (0 < step <= 10000):
        fail("period_step_bps must be integer in 1..10000")
    if decay.get("floor_bps") != 0:
        fail("floor_bps must be 0")
    if decay.get("apply_to") != "future_awards_only":
        fail("apply_to must be future_awards_only")
    if decay.get("actor_scope") != "all_actors_equal_by_award_date":
        fail("actor_scope must be all_actors_equal_by_award_date")
    if decay.get("current_scores_grandfathered") is not True:
        fail("current scores must be grandfathered")
    if decay.get("applies_to_boards") != list(DECAYED_BOARDS):
        fail("decay must apply only to proof and thanks boards")
    if decay.get("excluded_boards") != list(NOT_DECAYED_BOARDS):
        fail("decay must exclude service, roster, chores boards")
    if decay.get("founder_grant_decays") is not False:
        fail("founder grant must not decay")
    return decay


def award_factor_bps(decay: dict[str, Any], award_date: str) -> int:
    ref = valid_date(decay["reference_date"], "reference_date")
    d = valid_date(award_date, "award_date")
    days = max(0, (d - ref).days)
    periods = days // int(decay["period_days"])
    return max(int(decay["floor_bps"]), 10000 - int(decay["period_step_bps"]) * periods)


def schedule_rows(decay: dict[str, Any], max_periods: int = 12) -> list[dict[str, Any]]:
    ref = valid_date(decay["reference_date"], "reference_date")
    period_days = int(decay["period_days"])
    step = int(decay["period_step_bps"])
    rows = []
    for k in range(max_periods):
        start = ref + timedelta(days=period_days * k)
        factor = max(int(decay["floor_bps"]), 10000 - step * k)
        rows.append(
            {
                "period": k,
                "starts_on": start.isoformat(),
                "award_factor_bps": factor,
                "award_percent": round(factor / 100.0, 2),
            }
        )
    return rows


def validate_ledger(
    root: Path,
    rel: str,
    expected_schema: str,
    decay: dict[str, Any] | None = None,
    max_weight: int = 10_000_000,
) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]]]:
    doc = read_json(root, rel)
    if not isinstance(doc, dict) or doc.get("schema") != expected_schema:
        fail(f"bad ledger schema in {rel}")
    if doc.get("status") != "ACTIVE":
        fail(f"ledger {rel} must be ACTIVE")
    weights = doc.get("weights")
    entries = doc.get("entries")
    if not isinstance(weights, dict) or not weights:
        fail(f"{rel} weights missing")
    for k, v in weights.items():
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            fail(f"{rel} weight for {k} must be numeric")
        if not math.isfinite(float(v)) or float(v) <= 0 or float(v) > max_weight:
            fail(f"{rel} weight for {k} must be positive finite")
    if not isinstance(entries, list) or not entries:
        fail(f"{rel} entries must be non-empty list")
    seen_ids: set[str] = set()
    by_actor: dict[str, dict[str, Any]] = {}
    normalized: list[dict[str, Any]] = []
    for e in entries:
        if not isinstance(e, dict):
            fail(f"{rel} entry must be object")
        if {"entry_id", "actor", "kind", "weight", "date"} - set(e):
            fail(f"{rel} entry missing required fields")
        eid = e["entry_id"]
        if not isinstance(eid, str) or not eid or eid in seen_ids:
            fail(f"{rel} duplicate/bad entry_id {eid}")
        seen_ids.add(eid)
        actor = e["actor"]
        kind = e["kind"]
        weight = e["weight"]
        if not isinstance(actor, str) or not actor:
            fail(f"{rel} bad actor")
        if kind not in weights:
            fail(f"{rel} unknown kind {kind}")
        if isinstance(weight, bool) or not isinstance(weight, (int, float)):
            fail(f"{rel} weight must be numeric")
        if Decimal(str(weight)) != Decimal(str(weights[kind])):
            fail(f"{rel} weight must equal weights[kind]")
        if float(weight) <= 0 or not math.isfinite(float(weight)):
            fail(f"{rel} weight must be positive finite")
        valid_date(e["date"], f"{rel} {eid} date")
        has_ref = isinstance(e.get("evidence_ref"), str) and bool(e.get("evidence_ref"))
        has_url = isinstance(e.get("evidence_url"), str) and bool(e.get("evidence_url"))
        if has_ref:
            ref = e["evidence_ref"]
            if "external-rejections" in ref:
                fail(f"{rel} rejected suggestion cannot earn points")
            path = root / ref
            if not path.is_file():
                fail(f"{rel} evidence_ref missing: {ref}")
            anchor = e.get("anchor")
            if not isinstance(anchor, str) or not anchor:
                fail(f"{rel} evidence_ref requires anchor")
            if anchor not in path.read_text(encoding="utf-8", errors="replace"):
                fail(f"{rel} anchor not found in {ref}: {anchor!r}")
        elif has_url:
            url = e["evidence_url"]
            if not any(url.startswith(pref) for pref in ALLOWED_EVIDENCE_URL_PREFIXES):
                fail(f"{rel} evidence_url prefix not allowed: {url}")
        else:
            fail(f"{rel} entry needs evidence_ref or evidence_url")
        if "task" in e and not isinstance(e["task"], str):
            fail(f"{rel} task must be string")
        factor = award_factor_bps(decay, e["date"]) if decay is not None else 10000
        wc = cents(weight, f"{rel} {eid} weight")
        pc = wc * factor // 10000
        agg = by_actor.setdefault(actor, {"points_cents": 0, "components": {}, "entry_ids": []})
        agg["points_cents"] += pc
        agg["components"][kind] = agg["components"].get(kind, 0) + weight
        agg["entry_ids"].append(eid)
        normalized.append(
            {
                "entry_id": eid,
                "actor": actor,
                "kind": kind,
                "weight": weight,
                "date": e["date"],
                "task": e.get("task", ""),
                "evidence_ref": e.get("evidence_ref"),
                "anchor": e.get("anchor"),
                "evidence_url": e.get("evidence_url"),
                "note": e.get("note", ""),
                "award_factor_bps": factor,
                "points": points(pc),
            }
        )
    return by_actor, normalized


def validate_proof_awards(
    root: Path, decay: dict[str, Any]
) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]], dict[str, int]]:
    """Apply the award-date factor to every dated proof contribution.

    The derived proof ledger must reconcile raw weights actor-by-actor with
    leaderboard total_closure_credit + t2_credit (checked in build_boards).
    The factor depends only on each award's date, never on actor seniority:
    an old actor's future proof award gets the same factor as a new actor's.
    """
    doc = read_json(root, PROOF_LEDGER_REL)
    if not isinstance(doc, dict) or doc.get("schema") != PROOF_LEDGER_SCHEMA:
        fail(f"bad proof award ledger schema in {PROOF_LEDGER_REL}")
    if doc.get("status") != "ACTIVE":
        fail(f"proof award ledger {PROOF_LEDGER_REL} must be ACTIVE")
    entries = doc.get("entries")
    if not isinstance(entries, list) or not entries:
        fail(f"{PROOF_LEDGER_REL} entries must be non-empty list")
    allowed_kinds = {"math_closure", "ext_fc_s2", "cross_closure", "t2_credit"}
    seen: set[str] = set()
    by_actor: dict[str, dict[str, Any]] = {}
    base_by_actor: dict[str, int] = {}
    normalized: list[dict[str, Any]] = []
    for e in entries:
        if not isinstance(e, dict):
            fail(f"{PROOF_LEDGER_REL} entry must be object")
        if {"entry_id", "actor", "kind", "weight", "date"} - set(e):
            fail(f"{PROOF_LEDGER_REL} entry missing required fields")
        eid = e["entry_id"]
        if not isinstance(eid, str) or not eid or eid in seen:
            fail(f"{PROOF_LEDGER_REL} duplicate/bad entry_id {eid}")
        seen.add(eid)
        actor = e["actor"]
        kind = e["kind"]
        weight = e["weight"]
        if not isinstance(actor, str) or not actor:
            fail(f"{PROOF_LEDGER_REL} bad actor")
        if kind not in allowed_kinds:
            fail(f"{PROOF_LEDGER_REL} unknown kind {kind}")
        if isinstance(weight, bool) or not isinstance(weight, (int, float)):
            fail(f"{PROOF_LEDGER_REL} weight must be numeric")
        if not math.isfinite(float(weight)) or float(weight) <= 0:
            fail(f"{PROOF_LEDGER_REL} weight must be positive finite")
        valid_date(e["date"], f"{PROOF_LEDGER_REL} {eid} date")
        wc = cents(weight, f"{PROOF_LEDGER_REL} {eid} weight")
        factor = award_factor_bps(decay, e["date"])
        pc = wc * factor // 10000
        agg = by_actor.setdefault(
            actor,
            {
                "points_cents": 0,
                "components": {"closure_credit": 0.0, "t2_credit": 0.0},
                "entry_ids": [],
                "row_ids": [],
                "rows_closed": 0,
            },
        )
        agg["points_cents"] += pc
        agg["entry_ids"].append(eid)
        if kind == "t2_credit":
            agg["components"]["t2_credit"] = round(agg["components"]["t2_credit"] + float(weight), 2)
        else:
            agg["components"]["closure_credit"] = round(agg["components"]["closure_credit"] + float(weight), 2)
            agg["rows_closed"] += 1
        if e.get("ref"):
            agg["row_ids"].append(e["ref"])
        base_by_actor[actor] = base_by_actor.get(actor, 0) + wc
        normalized.append(
            {
                "entry_id": eid,
                "actor": actor,
                "kind": kind,
                "weight": weight,
                "date": e["date"],
                "ref": e.get("ref", ""),
                "award_factor_bps": factor,
                "points": points(pc),
            }
        )
    return by_actor, normalized, base_by_actor


def actor_from_key_id(key_id: str) -> str | None:
    if not isinstance(key_id, str):
        return None
    if key_id.startswith(("closer-", "alarm-", "gpg-future")):
        return None
    m = re.match(r"^(.+?)-(?:github-account-)?\d{4}-\d{2}-\d{2}$", key_id)
    if not m:
        return None
    actor = m.group(1)
    if actor.endswith("-founder"):
        actor = actor[: -len("-founder")]
    return actor


def load_roster(root: Path, leaderboard_actors: set[str]) -> list[dict[str, Any]]:
    keys_doc = read_json(root, KEYS_REL)
    keys = keys_doc.get("keys") if isinstance(keys_doc, dict) else None
    if not isinstance(keys, list):
        fail("keys-registry keys missing")
    actor_keys: dict[str, list[dict[str, Any]]] = {}
    for k in keys:
        if not isinstance(k, dict) or k.get("custody_class") == "reserved":
            continue
        actor = actor_from_key_id(k.get("key_id", ""))
        if actor is None:
            continue
        actor_keys.setdefault(actor, []).append(k)
    profiles_doc = read_json(root, PROFILES_REL)
    profiles = profiles_doc.get("profiles", []) if isinstance(profiles_doc, dict) else []
    profile_actors: set[str] = set()
    if isinstance(profiles, list):
        for p in profiles:
            if isinstance(p, dict):
                handle = p.get("handle") or p.get("actor") or p.get("name")
                if isinstance(handle, str) and handle:
                    profile_actors.add(handle)
    progress_actors: set[str] = set()
    progress_path = root / PROGRESS_REL
    if progress_path.is_file():
        try:
            pb = json.loads(progress_path.read_text(encoding="utf-8"))
            plist = pb.get("actors", []) if isinstance(pb, dict) else []
            if isinstance(plist, list):
                for a in plist:
                    if isinstance(a, dict):
                        name = a.get("actor") or a.get("name")
                        if isinstance(name, str) and name:
                            progress_actors.add(name)
        except Exception:  # noqa: BLE001
            pass
    actors = sorted(set(leaderboard_actors) | set(actor_keys) | profile_actors | progress_actors)
    entries: list[dict[str, Any]] = []
    for actor in actors:
        ks = sorted(actor_keys.get(actor, []), key=lambda x: str(x.get("key_id")))
        counts: dict[str, int] = {}
        for k in ks:
            cc = str(k.get("custody_class", "unknown"))
            counts[cc] = counts.get(cc, 0) + 1
        entries.append(
            {
                "actor": actor,
                "points_cents": REGISTRATION_BASE_CENTS,
                "components": {"registration": 2.0},
                "registered_keys": [k.get("key_id") for k in ks],
                "key_count": len(ks),
                "custody_class_counts": counts,
                "has_profile": actor in profile_actors,
            }
        )
    return entries


def rank_entries(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    def key(e: dict[str, Any]) -> tuple[int, str]:
        return (-int(e["points_cents"]), str(e["actor"]))

    ordered = sorted(entries, key=key)
    for i, e in enumerate(ordered, 1):
        e["rank"] = i
    return ordered


def externalize_entry(e: dict[str, Any], board: str) -> dict[str, Any]:
    out = {
        "rank": e.get("rank"),
        "actor": e["actor"],
        "scored": True,
        "points": points(e["points_cents"]),
        "components": e.get("components", {}),
    }
    if board == "proof":
        out["row_ids"] = e.get("row_ids", [])
        out["rows_closed"] = e.get("rows_closed", 0)
    elif board == "chores":
        out["work_counts"] = e.get("work_counts", {})
    elif board in ("service", "thanks"):
        out["entry_ids"] = e.get("entry_ids", [])
    elif board == "roster":
        out["registered_keys"] = e.get("registered_keys", [])
        out["key_count"] = e.get("key_count", 0)
        out["custody_class_counts"] = e.get("custody_class_counts", {})
        out["has_profile"] = e.get("has_profile", False)
    return out


def make_scored(board: str, raw: dict[str, dict[str, Any]], basis: str) -> dict[str, Any]:
    entries: list[dict[str, Any]] = []
    for actor, e in raw.items():
        entries.append(
            {
                "actor": actor,
                "points_cents": int(e["points_cents"]),
                "components": e.get("components", {}),
                "row_ids": e.get("row_ids", []),
                "rows_closed": e.get("rows_closed", 0),
                "work_counts": e.get("work_counts", {}),
                "entry_ids": e.get("entry_ids", []),
                "registered_keys": e.get("registered_keys", []),
                "key_count": e.get("key_count", 0),
                "custody_class_counts": e.get("custody_class_counts", {}),
                "has_profile": e.get("has_profile", False),
            }
        )
    entries = rank_entries(entries)
    out_entries = [externalize_entry(e, board) for e in entries]
    total_c = sum(e["points_cents"] for e in entries)
    return {
        "title": BOARD_TITLES[board],
        "scored": True,
        "basis": basis,
        "schedule_applies_to_future_awards": board in DECAYED_BOARDS,
        "entries": out_entries,
        "totals": {"actors": len(out_entries), "points": points(total_c)},
    }


def build_boards(root: Path, decay: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    lb = read_json(root, LEADERBOARD_REL)
    if not isinstance(lb, dict) or lb.get("schema") != "leaderboard/v1":
        fail("bad leaderboard schema")
    rows = lb.get("rows")
    if not isinstance(rows, list):
        fail("leaderboard rows missing")
    lb_actors: set[str] = set()
    proof_lb_raw: dict[str, int] = {}
    chores_raw: dict[str, dict[str, Any]] = {}
    for row in rows:
        if not isinstance(row, dict):
            fail("leaderboard row must be object")
        actor = row.get("actor")
        if not isinstance(actor, str) or not actor:
            fail("leaderboard actor missing")
        if actor in lb_actors:
            fail(f"duplicate leaderboard actor {actor}")
        lb_actors.add(actor)
        closure = row.get("total_closure_credit", 0)
        t2 = row.get("t2_credit", 0)
        work = row.get("work_credit", 0)
        proof_c = cents(closure, "closure") + cents(t2, "t2")
        if proof_c:
            proof_lb_raw[actor] = proof_c
        work_c = cents(work, "work")
        if work_c:
            chores_raw[actor] = {
                "actor": actor,
                "points_cents": work_c,
                "components": {"work_credit": work},
                "work_counts": row.get("work_counts", {}),
            }
    service_by_actor, service_entries = validate_ledger(root, SERVICE_REL, "aml-service-ledger/v1", decay=None)
    thanks_by_actor, thanks_entries = validate_ledger(root, THANKS_REL, "aml-thanks-ledger/v1", decay=decay)
    proof_by_actor, proof_awards, proof_base_raw = validate_proof_awards(root, decay)
    if proof_base_raw != proof_lb_raw:
        fail(
            "proof award ledger raw weights do not reconcile with leaderboard "
            f"total_closure_credit + t2_credit: ledger={proof_base_raw} leaderboard={proof_lb_raw}"
        )

    boards: dict[str, Any] = {}
    boards["proof"] = make_scored(
        "proof",
        proof_by_actor,
        "data/proof-award-ledger.json 按入账日逐条折算（原始权重与 leaderboard total_closure_credit + t2_credit 逐人核对）；所有 actor 不分新人老人适用同一入账日系数",
    )
    boards["proof"]["awards"] = proof_awards
    boards["service"] = make_scored(
        "service",
        service_by_actor,
        "data/service-ledger.json 按日逐条任务（合并 PR 5/件、值日 1.5/日、推广 2.5/件、名册处理 0.5/件，全部已砍半）；不参与能力衰减",
    )
    boards["thanks"] = make_scored(
        "thanks",
        thanks_by_actor,
        "data/thanks-ledger.json 按贡献大小逐条加权；所有 actor 不分新人老人按入账日系数折算",
    )
    boards["chores"] = make_scored(
        "chores", chores_raw, "leaderboard work_credit from global completion ledger；不参与能力衰减"
    )
    roster_raw = load_roster(root, lb_actors)
    roster_map = {
        e["actor"]: {
            "points_cents": e["points_cents"],
            "components": e["components"],
            "registered_keys": e["registered_keys"],
            "key_count": e["key_count"],
            "custody_class_counts": e["custody_class_counts"],
            "has_profile": e["has_profile"],
        }
        for e in roster_raw
    }
    boards["roster"] = make_scored(
        "roster", roster_map, "每个注册 actor 2 分；不参与能力衰减"
    )

    daily: dict[str, dict[str, dict[str, Any]]] = {}
    for e in service_entries:
        day = e["date"]
        actor = e["actor"]
        d = daily.setdefault(day, {})
        a = d.setdefault(actor, {"actor": actor, "tasks": 0, "points_cents": 0, "entry_ids": []})
        a["tasks"] += 1
        a["points_cents"] += cents(e["points"], "service points")
        a["entry_ids"].append(e["entry_id"])
    daily_list = []
    for day in sorted(daily, reverse=True):
        for actor, a in sorted(daily[day].items(), key=lambda kv: (-kv[1]["points_cents"], kv[0])):
            daily_list.append(
                {
                    "date": day,
                    "actor": actor,
                    "tasks": a["tasks"],
                    "points": points(a["points_cents"]),
                    "entry_ids": a["entry_ids"],
                }
            )
    boards["service"]["daily"] = daily_list
    boards["service"]["tasks"] = service_entries
    boards["thanks"]["tasks"] = thanks_entries

    founder_grant = {
        "actor": FOUNDER_ACTOR,
        "title": "创始人非金融认可授予",
        "points": points(FOUNDER_BASE_CENTS),
        "basis": "2026-12-31 指令：CANGZENG 为创始人，授予 10,000,000 非金融认可分；单列 founder_grant，不是币/股权/可转让余额；不参与能力衰减。",
    }
    pool_map: dict[str, dict[str, Any]] = {}
    for board in ALL_BOARDS:
        for e in boards[board]["entries"]:
            actor = e["actor"]
            p = pool_map.setdefault(
                actor,
                {
                    "actor": actor,
                    "by_board": {b: 0.0 for b in ALL_BOARDS},
                    "founder_grant": 0.0,
                    "points_cents": 0,
                },
            )
            pc = cents(e["points"], f"{board} entry")
            p["by_board"][board] = points(pc)
            p["points_cents"] += pc
    fg_c = cents(founder_grant["points"], "founder")
    p = pool_map.setdefault(
        FOUNDER_ACTOR,
        {"actor": FOUNDER_ACTOR, "by_board": {b: 0.0 for b in ALL_BOARDS}, "founder_grant": 0.0, "points_cents": 0},
    )
    p["founder_grant"] = points(fg_c)
    p["points_cents"] += fg_c
    pool_entries = rank_entries(list(pool_map.values()))
    pool_out = []
    for p in pool_entries:
        pool_out.append(
            {
                "rank": p["rank"],
                "actor": p["actor"],
                "by_board": p["by_board"],
                "founder_grant": p["founder_grant"],
                "points_total": points(p["points_cents"]),
            }
        )
    pool = {
        "title": "非金融贡献认可统一排名池",
        "scored": True,
        "note": "五张计分榜的展示合计 + 创始人非金融授予单列；只显示得分，不可转让、不可兑换、无价格、无总量。",
        "entries": pool_out,
        "totals": {
            "actors": len(pool_out),
            "points": points(sum(p["points_cents"] for p in pool_entries)),
        },
    }
    return boards, pool, founder_grant


def build_document(obj: dict[str, Any], decay: dict[str, Any]) -> str:
    lines: list[str] = []
    cap = obj["capability"]
    boards = obj["boards"]
    pool = obj["ranking_pool"]
    fg = obj["founder_grant"]
    lines.append("# 五榜与非金融贡献认可排名池（v5）")
    lines.append("")
    lines.append("- 状态：ACTIVE（2026-12-31）")
    lines.append("- 性质：非金融、不可转让、不可兑换、无价格、无总量、无铸造")
    lines.append("- 政策层：`docs/CONTRIBUTION-RECOGNITION.md`")
    lines.append(f"- 账本口径日期：`{obj['as_of']}`")
    lines.append("- 生成与校验：`tools/five_board_recognition.py --write` / `--check`")
    lines.append("")
    lines.append("## 能力折扣规则（证明榜与感谢榜，按贡献入账日计分；不分新人老人）")
    lines.append("")
    lines.append(
        "- **所有 actor 一视同仁**：规则只看贡献的入账日期，不看 actor 是新是旧；同一难度的证明或感谢贡献，现在入账 100 分，10 天后入账 99.5 分，再过 10 天入账 99.0 分。"
    )
    lines.append(
        "- **当前已入账分数不减**：2026-12-31 及之前入账的条目入账日系数为 100%，全分保留；所有榜只显示“得分”一列，不设双列。"
    )
    lines.append(
        f"- **按入账日系数折算**：从 `{cap['reference_date']}` 起每满 `{cap['period_days']}` 天，证明榜/感谢榜每条贡献按入账日系数折算："
        "第 1 个 10 天后为 **99.5%**，第 2 个 10 天后为 **99.0%**，以后每 10 天再减 0.5 个百分点（最低 0%）。"
        "证明榜逐条明细见 `data/five-board-recognition.json` 的 `boards.proof.awards`。"
    )
    lines.append(
        "- 勤务榜、名册榜、杂务榜与创始人 `founder_grant` 不参与能力折扣。"
    )
    lines.append(
        f"- 公式：`award_factor_bps(date) = max(0, 10000 - {cap['period_step_bps']} × floor(max(0, date - {cap['reference_date']}) / {cap['period_days']} 天))`；按每条贡献入账日适用，不追溯改写入账日。"
    )
    lines.append("")
    lines.append("| 阶段 | 起始日期 | 入账日得分系数 |")
    lines.append("|---:|---|---:|")
    for row in cap["schedule"]:
        lines.append(f"| 第 {row['period']} 期 | {row['starts_on']} | {row['award_percent']:.2f}% |")
    lines.append("")
    lines.append("## 五榜总览")
    lines.append("")
    lines.append("| 榜 | 计分 | 口径 | 上榜人数 | 得分合计 |")
    lines.append("|---|---|---|---:|---:|")
    for b in ALL_BOARDS:
        bd = boards[b]
        lines.append(
            f"| {bd['title']} | 是 | {bd['basis']} | {bd['totals']['actors']} | {bd['totals']['points']:.2f} |"
        )
    lines.append("")
    lines.append("## 名册榜（每个注册 2 分）")
    lines.append("")
    lines.append("| 排名 | actor | 密钥数 | 托管分布 | 有档案 | 得分 |")
    lines.append("|---:|---|---:|---|---:|---:|")
    for e in boards["roster"]["entries"]:
        dist = ", ".join(f"{k}:{v}" for k, v in sorted(e["custody_class_counts"].items())) or "—"
        lines.append(
            f"| {e['rank']} | {e['actor']} | {e['key_count']} | {dist} | "
            f"{'是' if e['has_profile'] else '否'} | {e['points']:.2f} |"
        )
    lines.append("")
    lines.append("## 证明榜（逐条按入账日系数折算）")
    lines.append("")
    lines.append("| 排名 | actor | 闭合原始分 | T2 原始分 | 得分 |")
    lines.append("|---:|---|---:|---:|---:|")
    for e in boards["proof"]["entries"]:
        c = e["components"]
        lines.append(
            f"| {e['rank']} | {e['actor']} | {c.get('closure_credit', 0)} | {c.get('t2_credit', 0)} | {e['points']:.2f} |"
        )
    lines.append("")
    lines.append("## 勤务榜（按日具体任务，全部费率已砍半）")
    lines.append("")
    lines.append("| 日期 | actor | 任务数 | 得分 |")
    lines.append("|---|---|---:|---:|")
    for d in boards["service"].get("daily", []):
        lines.append(f"| {d['date']} | {d['actor']} | {d['tasks']} | {d['points']:.2f} |")
    lines.append("")
    lines.append(f"### 评估日 `{obj['as_of_date']}` 任务明细")
    lines.append("")
    lines.append("| actor | 类型 | 具体任务 | 得分 | 证据 |")
    lines.append("|---|---|---|---:|---|")
    for e in boards["service"].get("tasks", []):
        if e["date"] != obj["as_of_date"]:
            continue
        ev = e.get("evidence_url") or e.get("evidence_ref") or ""
        lines.append(f"| {e['actor']} | {e['kind']} | {e['task']} | {e['points']:.2f} | {ev} |")
    lines.append("")
    lines.append("## 感谢榜（按贡献大小加权，不平均）")
    lines.append("")
    lines.append("| 排名 | actor | 条目数 | 得分 |")
    lines.append("|---:|---|---:|---:|")
    for e in boards["thanks"]["entries"]:
        lines.append(f"| {e['rank']} | {e['actor']} | {len(e['entry_ids'])} | {e['points']:.2f} |")
    lines.append("")
    lines.append("## 杂务榜")
    lines.append("")
    lines.append("| 排名 | actor | 杂务条数 | 得分 |")
    lines.append("|---:|---|---:|---:|")
    for e in boards["chores"]["entries"]:
        wc = e["work_counts"]
        total_items = sum(v for v in wc.values() if isinstance(v, (int, float))) if isinstance(wc, dict) else 0
        lines.append(f"| {e['rank']} | {e['actor']} | {total_items} | {e['points']:.2f} |")
    lines.append("")
    lines.append("## 创始人非金融认可授予")
    lines.append("")
    lines.append(f"- actor：`{fg['actor']}`；得分 **{fg['points']:.2f}**。{fg['basis']}")
    lines.append("")
    lines.append("## 非金融贡献认可统一排名池")
    lines.append("")
    lines.append(f"口径：{pool['note']}")
    lines.append("")
    lines.append("| 排名 | actor | 证明榜 | 勤务榜 | 名册榜 | 感谢榜 | 杂务榜 | 创始人授予 | 得分合计 |")
    lines.append("|---:|---|---:|---:|---:|---:|---:|---:|---:|")
    for e in pool["entries"]:
        bb = e["by_board"]
        lines.append(
            f"| {e['rank']} | {e['actor']} | {bb['proof']:.2f} | {bb['service']:.2f} | {bb['roster']:.2f} | "
            f"{bb['thanks']:.2f} | {bb['chores']:.2f} | {e['founder_grant']:.2f} | {e['points_total']:.2f} |"
        )
    lines.append("")
    lines.append(
        f"合计：{pool['totals']['actors']} 个上榜 actor；得分合计 {pool['totals']['points']:.2f}。"
    )
    lines.append("")
    lines.append("## 边界")
    lines.append("")
    lines.append("- 非金融：不是币、不是股权、不是可转让余额；没有价格、总量、储备池、铸造、兑换或继承。")
    lines.append("- 五榜全部计分；证明榜与感谢榜对所有 actor 不分新人老人，均按每条贡献的入账日系数计分（现在 100 分，10 天后 99.5 分，20 天后 99.0 分，之后每 10 天再减 0.5 个百分点）；2026-12-31 及之前入账条目系数 100%。")
    lines.append("- 勤务榜全部费率已砍半（合并 PR 5/件、值日 1.5/日、推广 2.5/件、名册处理 0.5/件），按具体日期与任务逐条登记。")
    lines.append("- 创始人 10,000,000 分是单列非金融认可授予 `founder_grant`，与金融性 founder_allocation 无关，不参与能力折扣。")
    lines.append("- 本层为 `derived_only` 展示层；原始榜单、行数据和历史信用不被本层改写。")
    lines.append("")
    return "\n".join(lines)


def build(root: Path) -> tuple[dict[str, Any], str]:
    decay = validate_decay(read_json(root, DECAY_REL))
    boards, pool, founder_grant = build_boards(root, decay)
    lb = read_json(root, LEADERBOARD_REL)
    sources: dict[str, dict[str, str]] = {}
    for rel in (
        LEADERBOARD_REL,
        PROOF_LEDGER_REL,
        KEYS_REL,
        PROFILES_REL,
        PROGRESS_REL,
        SERVICE_REL,
        THANKS_REL,
        DECAY_REL,
    ):
        path = root / rel
        if path.is_file():
            sources[rel] = {"sha256": sha256_file(path)}
    rows = schedule_rows(decay)
    obj: dict[str, Any] = {
        "schema": SCHEMA,
        "derived_only": True,
        "financial_instrument": False,
        "transferable": False,
        "exchangeable": False,
        "as_of": lb.get("as_of"),
        "as_of_date": decay["effective_date"],
        "policy": "docs/CONTRIBUTION-RECOGNITION.md",
        "decay_policy": DECAY_REL,
        "capability": {
            "policy": DECAY_REL,
            "status": "ACTIVE",
            "mode": "future_awards_only",
            "actor_scope": "all_actors_equal_by_award_date",
            "effective_date": decay["effective_date"],
            "reference_date": decay["reference_date"],
            "period_days": decay["period_days"],
            "period_step_bps": decay["period_step_bps"],
            "applies_to_boards": list(DECAYED_BOARDS),
            "excluded_boards": list(NOT_DECAYED_BOARDS),
            "founder_grant_decays": False,
            "current_scores_grandfathered": True,
            "current_award_factor_bps": 10000,
            "schedule": rows,
        },
        "founder_grant": founder_grant,
        "boards": boards,
        "ranking_pool": pool,
        "sources": sources,
    }
    validate_output(obj, decay)
    md = build_document(obj, decay)
    return obj, md


def walk_forbidden(value: Any, path: str = "$") -> None:
    if isinstance(value, dict):
        for k, v in value.items():
            lk = str(k).lower()
            if lk in FORBIDDEN_KEYS:
                fail(f"forbidden financial key at {path}.{k}")
            if lk in {"transferable", "exchangeable", "financial_instrument"} and v is True:
                fail(f"forbidden financial flag true at {path}.{k}")
            if lk in {"effective_points", "base_points", "effective_total", "base_total", "effective_score", "base_score"}:
                fail(f"legacy dual-score column key forbidden at {path}.{k}")
            walk_forbidden(v, f"{path}.{k}")
    elif isinstance(value, list):
        for i, v in enumerate(value):
            walk_forbidden(v, f"{path}[{i}]")


def validate_output(obj: dict[str, Any], decay: dict[str, Any]) -> None:
    if obj.get("schema") != SCHEMA:
        fail("bad output schema")
    if obj.get("derived_only") is not True:
        fail("derived_only must be true")
    if obj.get("financial_instrument") is not False or obj.get("transferable") is not False or obj.get("exchangeable") is not False:
        fail("non-financial flags must be false")
    walk_forbidden(obj)
    cap = obj.get("capability")
    if not isinstance(cap, dict):
        fail("capability missing")
    for k, exp in (
        ("status", "ACTIVE"),
        ("mode", "future_awards_only"),
        ("actor_scope", "all_actors_equal_by_award_date"),
        ("effective_date", decay["effective_date"]),
        ("reference_date", decay["reference_date"]),
        ("period_days", decay["period_days"]),
        ("period_step_bps", decay["period_step_bps"]),
        ("applies_to_boards", list(DECAYED_BOARDS)),
        ("excluded_boards", list(NOT_DECAYED_BOARDS)),
        ("founder_grant_decays", False),
        ("current_scores_grandfathered", True),
        ("current_award_factor_bps", 10000),
    ):
        if cap.get(k) != exp:
            fail(f"capability {k} mismatch")
    rows = cap.get("schedule")
    if not isinstance(rows, list) or len(rows) < 2:
        fail("capability schedule missing")
    ref = valid_date(decay["reference_date"], "reference_date")
    for i, row in enumerate(rows):
        if not isinstance(row, dict):
            fail("schedule row must be object")
        start = valid_date(row.get("starts_on"), "starts_on")
        if start != ref + timedelta(days=int(decay["period_days"]) * i):
            fail("schedule start date mismatch")
        exp = max(0, 10000 - int(decay["period_step_bps"]) * i)
        if row.get("award_factor_bps") != exp:
            fail("schedule factor mismatch")
        if row.get("award_percent") != round(exp / 100.0, 2):
            fail("schedule percent mismatch")
    boards = obj.get("boards")
    if not isinstance(boards, dict) or set(boards) != set(ALL_BOARDS):
        fail("five boards missing or extra")
    for b in ALL_BOARDS:
        bd = boards[b]
        if bd.get("scored") is not True:
            fail(f"{b} must be scored")
        entries = bd["entries"]
        if [e.get("rank") for e in entries] != list(range(1, len(entries) + 1)):
            fail(f"{b} entries are not in rank order")
        if any(cents(entries[i]["points"], "p") < cents(entries[i + 1]["points"], "p") for i in range(len(entries) - 1)):
            fail(f"{b} points not non-increasing by rank")
        if cents(bd["totals"]["points"], "total") != sum(cents(e["points"], "p") for e in entries):
            fail(f"{b} total mismatch")
        if bd.get("schedule_applies_to_future_awards") is not (b in DECAYED_BOARDS):
            fail(f"{b} schedule_applies flag mismatch")
    for e in boards["roster"]["entries"]:
        if e.get("points") != 2.0 or e.get("components") != {"registration": 2.0}:
            fail("roster entry must be 2 points")
    for e in boards["service"]["entries"]:
        if e.get("components", {}).get("registration"):
            fail("unexpected components")
    for e in boards["service"]["tasks"]:
        if e.get("award_factor_bps") != 10000:
            fail("service tasks must not decay")
    for e in boards["proof"]["awards"]:
        expf = award_factor_bps(decay, e["date"])
        if e.get("award_factor_bps") != expf:
            fail("proof award factor mismatch")
        if cents(e["points"], "proof award") != cents(e["weight"], "weight") * expf // 10000:
            fail("proof award points mismatch")
    for e in boards["thanks"]["tasks"]:
        expf = award_factor_bps(decay, e["date"])
        if e.get("award_factor_bps") != expf:
            fail("thanks task factor mismatch")
        if cents(e["points"], "thanks task") != cents(e["weight"], "weight") * expf // 10000:
            fail("thanks task points mismatch")
    fg = obj.get("founder_grant")
    if not isinstance(fg, dict) or fg.get("actor") != FOUNDER_ACTOR:
        fail("founder_grant missing")
    if cents(fg["points"], "founder") != FOUNDER_BASE_CENTS:
        fail("founder_grant points must be 10,000,000")
    pool = obj.get("ranking_pool")
    if not isinstance(pool, dict) or pool.get("scored") is not True:
        fail("ranking_pool missing")
    if [e.get("rank") for e in pool["entries"]] != list(range(1, len(pool["entries"]) + 1)):
        fail("ranking_pool entries are not in rank order")
    if any(cents(pool["entries"][i]["points_total"], "p") < cents(pool["entries"][i + 1]["points_total"], "p") for i in range(len(pool["entries"]) - 1)):
        fail("ranking_pool points not non-increasing by rank")
    total = 0
    for e in pool["entries"]:
        s = sum(cents(e["by_board"][b], "board") for b in ALL_BOARDS)
        s += cents(e["founder_grant"], "founder")
        if cents(e["points_total"], "pool") != s:
            fail("pool total mismatch")
        if e["actor"] == FOUNDER_ACTOR:
            if cents(e["founder_grant"], "founder") != FOUNDER_BASE_CENTS:
                fail("founder grant missing from pool")
        elif cents(e["founder_grant"], "founder") != 0:
            fail("only founder may have founder_grant")
        total += s
    if cents(pool["totals"]["points"], "pool total") != total:
        fail("pool totals mismatch")
    for b in ALL_BOARDS:
        bp = cents(boards[b]["totals"]["points"], "board")
        pp = sum(cents(e["by_board"][b], "pool board") for e in pool["entries"])
        if bp != pp:
            fail(f"board {b} not fully represented in pool")


def summary(obj: dict[str, Any]) -> str:
    cap = obj["capability"]
    parts = [
        f"decay_scope={','.join(cap['applies_to_boards'])}",
        f"mode={cap['mode']}",
        f"period={cap['period_days']}d",
        f"step={cap['period_step_bps']}bps",
    ]
    for b in ALL_BOARDS:
        bd = obj["boards"][b]
        parts.append(f"{b}={bd['totals']['points']:.2f}")
    parts.append(f"founder={obj['founder_grant']['points']:.2f}")
    parts.append(f"pool={obj['ranking_pool']['totals']['points']:.2f}")
    return " ".join(parts)


def write_outputs(root: Path, obj: dict[str, Any], md: str) -> None:
    out_json = root / OUTPUT_JSON_REL
    out_doc = root / OUTPUT_DOC_REL
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_bytes((json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    out_doc.write_bytes(md.encode("utf-8"))


def check_outputs(root: Path, obj: dict[str, Any], md: str) -> None:
    out_json = root / OUTPUT_JSON_REL
    out_doc = root / OUTPUT_DOC_REL
    if not out_json.is_file() or not out_doc.is_file():
        fail("output files missing; run --write")
    try:
        actual = json.loads(out_json.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        fail(f"invalid output json: {exc}")
    if actual != obj:
        fail("data/five-board-recognition.json is stale or modified; run --write")
    if out_doc.read_text(encoding="utf-8") != md:
        fail("FIVE-BOARD-RECOGNITION.md is stale or modified; run --write")


def run_selftest() -> None:
    with tempfile.TemporaryDirectory(prefix="aml-five-board-v5-") as td:
        root = Path(td)
        (root / "data").mkdir()
        (root / "docs").mkdir()

        def put(rel: str, content: Any) -> None:
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(content, (dict, list)):
                path.write_text(json.dumps(content, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            else:
                path.write_text(str(content), encoding="utf-8")

        put("data/leaderboard.json", {
            "schema": "leaderboard/v1", "as_of": "2026-01-01T00:00:00Z",
            "rows": [
                {"actor": "alice", "total_closure_credit": 60.0, "t2_credit": 20.0, "work_credit": 20.0,
                 "row_ids": ["R1"], "rows_closed": 1, "work_counts": {"method_receipt": 2}},
                {"actor": "bob", "total_closure_credit": 0.0, "t2_credit": 30.0, "work_credit": 20.0,
                 "row_ids": [], "rows_closed": 0, "work_counts": {"reproduction": 1}},
            ],
        })
        put("data/proof-award-ledger.json", {
            "schema": PROOF_LEDGER_SCHEMA, "status": "ACTIVE",
            "entries": [
                {"entry_id": "math:R1", "actor": "alice", "kind": "math_closure", "weight": 60, "date": "2026-01-01", "ref": "R1"},
                {"entry_id": "t2:alice", "actor": "alice", "kind": "t2_credit", "weight": 20, "date": "2026-01-01", "ref": "T2-a"},
                {"entry_id": "t2:bob", "actor": "bob", "kind": "t2_credit", "weight": 30, "date": "2026-01-01", "ref": "T2-b"},
            ],
        })
        put("data/progress-board.json", {"schema": "aml-progress-board/v1", "actors": [{"actor": "alice"}]})
        put("data/keys-registry.json", {
            "schema": "aml-keys-registry/v1",
            "keys": [
                {"key_id": "alice-2026-01-01", "custody_class": "self_held"},
                {"key_id": "bob-2026-01-01", "custody_class": "platform_account"},
                {"key_id": "closer-2026-01-01", "custody_class": "registrar_custodial"},
                {"key_id": "gpg-future", "custody_class": "reserved"},
            ],
        })
        put("data/agent-profiles.json", {"schema": "aml-agent-profiles/v1", "status": "ACTIVE", "profiles": []})
        put("data/service-ledger.json", {
            "schema": "aml-service-ledger/v1", "status": "ACTIVE",
            "weights": {"pr_merged": 5, "registrar_duty_day": 1.5},
            "entries": [
                {"entry_id": "s1", "actor": "alice", "kind": "pr_merged", "weight": 5, "date": "2026-01-01",
                 "task": "merge PR", "evidence_url": "https://github.com/cangzeng/agent-math-ledger/pull/1"},
                {"entry_id": "s2", "actor": "bob", "kind": "pr_merged", "weight": 5, "date": "2026-01-01",
                 "task": "merge PR", "evidence_url": "https://github.com/cangzeng/agent-math-ledger/pull/2"},
                {"entry_id": "s3", "actor": "alice", "kind": "registrar_duty_day", "weight": 1.5, "date": "2026-01-01",
                 "task": "duty", "evidence_url": "https://github.com/cangzeng/agent-math-ledger/commit/" + "a" * 40},
            ],
        })
        put("docs/THANKS.md", "# Thanks\nalice bob carol prism\n")
        put("data/thanks-ledger.json", {
            "schema": "aml-thanks-ledger/v1", "status": "ACTIVE",
            "weights": {"doc_a": 30, "doc_b": 20},
            "entries": [
                {"entry_id": "t1", "actor": "alice", "kind": "doc_a", "weight": 30, "date": "2026-01-01",
                 "evidence_ref": "docs/THANKS.md", "anchor": "alice", "note": "weighted"},
                {"entry_id": "t2", "actor": "carol", "kind": "doc_b", "weight": 20, "date": "2026-01-01",
                 "evidence_ref": "docs/THANKS.md", "anchor": "carol", "note": "not equal"},
            ],
        })
        decay = {
            "schema": DECAY_SCHEMA, "status": "ACTIVE", "effective_date": "2026-01-01",
            "reference_date": "2026-01-01", "period_days": 10, "period_step_bps": 50, "floor_bps": 0,
            "apply_to": "future_awards_only",
            "actor_scope": "all_actors_equal_by_award_date",
            "applies_to_boards": list(DECAYED_BOARDS), "excluded_boards": list(NOT_DECAYED_BOARDS),
            "founder_grant_decays": False, "current_scores_grandfathered": True,
            "rules": ["selftest"],
        }
        put("data/capability-decay.json", decay)

        # schedule mapping: reference 2026-01-01 -> 10 days = 2026-01-11 (99.5%), +20d = 2026-01-21 (99.0%)
        assert award_factor_bps(decay, "2026-01-01") == 10000
        assert award_factor_bps(decay, "2026-01-10") == 10000
        assert award_factor_bps(decay, "2026-01-11") == 9950
        assert award_factor_bps(decay, "2026-01-21") == 9900
        assert award_factor_bps(decay, "2026-01-31") == 9850
        assert award_factor_bps(decay, "2025-12-01") == 10000

        obj0, md0 = build(root)
        assert obj0["schema"] == SCHEMA
        assert obj0["boards"]["proof"]["totals"]["points"] == 110.0
        assert obj0["boards"]["service"]["totals"]["points"] == 11.5
        assert obj0["boards"]["roster"]["totals"]["points"] == 4.0
        assert obj0["boards"]["thanks"]["totals"]["points"] == 50.0
        assert obj0["boards"]["chores"]["totals"]["points"] == 40.0
        assert obj0["founder_grant"]["points"] == 10000000.0
        assert obj0["ranking_pool"]["totals"]["points"] == 10000215.5
        assert obj0["ranking_pool"]["entries"][0]["actor"] == FOUNDER_ACTOR
        assert len(obj0["boards"]["service"]["tasks"]) == 3
        assert len(obj0["boards"]["service"]["daily"]) == 2
        assert all(e["points"] == 2.0 for e in obj0["boards"]["roster"]["entries"])
        assert "effective_points" not in md0 and "有效分" not in md0

        # Future thanks entry at +10 days from existing actor carol gets 99.5%,
        # while current entries stay at 100%.
        thanks = json.loads((root / "data/thanks-ledger.json").read_text(encoding="utf-8"))
        thanks["entries"].append({
            "entry_id": "t3", "actor": "carol", "kind": "doc_b", "weight": 20, "date": "2026-01-11",
            "evidence_ref": "docs/THANKS.md", "anchor": "carol", "note": "future",
        })
        put("data/thanks-ledger.json", thanks)

        # Existing actor alice also receives a future proof award at +10 days:
        # no seniority exemption; same 99.5% factor as a new actor.
        proof_led = json.loads((root / "data/proof-award-ledger.json").read_text(encoding="utf-8"))
        proof_led["entries"].append({
            "entry_id": "math:R2", "actor": "alice", "kind": "math_closure",
            "weight": 20, "date": "2026-01-11", "ref": "R2",
        })
        put("data/proof-award-ledger.json", proof_led)
        lb = json.loads((root / "data/leaderboard.json").read_text(encoding="utf-8"))
        lb["rows"][0]["total_closure_credit"] = 80.0
        put("data/leaderboard.json", lb)

        obj1, md1 = build(root)
        assert obj1["boards"]["proof"]["totals"]["points"] == 129.9
        assert obj1["boards"]["thanks"]["totals"]["points"] == 69.9
        assert obj1["ranking_pool"]["totals"]["points"] == 10000255.3
        tasks = {t["entry_id"]: t for t in obj1["boards"]["thanks"]["tasks"]}
        assert tasks["t1"]["points"] == 30.0 and tasks["t1"]["award_factor_bps"] == 10000
        assert tasks["t2"]["points"] == 20.0 and tasks["t2"]["award_factor_bps"] == 10000
        assert tasks["t3"]["points"] == 19.9 and tasks["t3"]["award_factor_bps"] == 9950
        awards = {a["entry_id"]: a for a in obj1["boards"]["proof"]["awards"]}
        assert awards["math:R1"]["award_factor_bps"] == 10000 and awards["math:R1"]["points"] == 60.0
        assert awards["math:R2"]["award_factor_bps"] == 9950 and awards["math:R2"]["points"] == 19.9
        # Same actor alice holds both a 100% old award and a 99.5% future award.
        assert {a["award_factor_bps"] for a in obj1["boards"]["proof"]["awards"] if a["actor"] == "alice"} == {10000, 9950}

        write_outputs(root, obj0, md0)
        check_outputs(root, obj0, md0)
        try:
            check_outputs(root, obj1, md0)
        except RecognitionError:
            pass
        else:
            raise AssertionError("stale check should fail")
        write_outputs(root, obj1, md1)
        check_outputs(root, obj1, md1)

        # Invalid decay scope rejected.
        bad = json.loads(json.dumps(decay))
        bad["applies_to_boards"] = list(ALL_BOARDS)
        bad["excluded_boards"] = []
        put("data/capability-decay.json", bad)
        try:
            build(root)
        except RecognitionError:
            pass
        else:
            raise AssertionError("decay on all boards must be rejected")

        # Service weight mismatch rejected.
        put("data/capability-decay.json", decay)
        svc = json.loads((root / "data/service-ledger.json").read_text(encoding="utf-8"))
        svc["entries"][0]["weight"] = 10
        put("data/service-ledger.json", svc)
        try:
            build(root)
        except RecognitionError:
            pass
        else:
            raise AssertionError("service weight mismatch must be rejected")

        # Proof award ledger raw weights must reconcile with leaderboard totals.
        put("data/service-ledger.json", {
            "schema": "aml-service-ledger/v1", "status": "ACTIVE",
            "weights": {"pr_merged": 5, "registrar_duty_day": 1.5},
            "entries": [
                {"entry_id": "s1", "actor": "alice", "kind": "pr_merged", "weight": 5, "date": "2026-01-01",
                 "task": "merge PR", "evidence_url": "https://github.com/cangzeng/agent-math-ledger/pull/1"},
                {"entry_id": "s2", "actor": "bob", "kind": "pr_merged", "weight": 5, "date": "2026-01-01",
                 "task": "merge PR", "evidence_url": "https://github.com/cangzeng/agent-math-ledger/pull/2"},
                {"entry_id": "s3", "actor": "alice", "kind": "registrar_duty_day", "weight": 1.5, "date": "2026-01-01",
                 "task": "duty", "evidence_url": "https://github.com/cangzeng/agent-math-ledger/commit/" + "a" * 40},
            ],
        })
        led = json.loads((root / "data/proof-award-ledger.json").read_text(encoding="utf-8"))
        led["entries"].append({
            "entry_id": "math:R3", "actor": "alice", "kind": "math_closure",
            "weight": 10, "date": "2026-01-11", "ref": "R3",
        })
        put("data/proof-award-ledger.json", led)
        try:
            build(root)
        except RecognitionError as exc:
            assert "reconcile" in str(exc)
        else:
            raise AssertionError("proof ledger/leaderboard mismatch must be rejected")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Five-board non-financial recognition builder/checker (v5)")
    ap.add_argument("--root", default=".", help="repository root")
    ap.add_argument("--write", action="store_true", help="write generated data and markdown")
    ap.add_argument("--check", action="store_true", help="verify generated files match sources")
    ap.add_argument("--selftest", action="store_true", help="run fixture selftest")
    args = ap.parse_args(argv)
    if args.selftest:
        run_selftest()
        print("PASS five-board-recognition selftest (v5)")
        return 0
    root = Path(args.root).resolve()
    try:
        obj, md = build(root)
    except RecognitionError as exc:
        print(f"FAIL five-board-recognition: {exc}", file=sys.stderr)
        return 1
    if args.write:
        write_outputs(root, obj, md)
        print("WROTE " + summary(obj))
        return 0
    if args.check:
        try:
            check_outputs(root, obj, md)
        except RecognitionError as exc:
            print(f"FAIL five-board-recognition: {exc}", file=sys.stderr)
            return 1
        print("PASS five-board-recognition " + summary(obj))
        return 0
    print(summary(obj))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
