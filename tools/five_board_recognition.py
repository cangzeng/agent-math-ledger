#!/usr/bin/env python3
"""Build and verify the five-board recognition layer (v3).

All five boards are scored: proof, service, roster, thanks, chores.
The capability decay applies ONLY to the proof and thanks boards:
  * a calendar capability clock (fixed half-life, never starved by receipts), and
  * a pre-registered hard-task probe factor (<=10 seconds solved receipts).
Service, roster, chores and the founder non-financial recognition grant do not
decay. No coin/equity/transferable value exists.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
import tempfile
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

SCHEMA = "aml-five-board-recognition/v3"
DECAY_SCHEMA = "aml-capability-decay/v1"
PROBES_SCHEMA = "aml-capability-probes/v1"
DECAY_REL = "data/capability-decay.json"
PROBES_REL = "data/capability-probes.json"
SERVICE_REL = "data/service-ledger.json"
THANKS_REL = "data/thanks-ledger.json"
LEADERBOARD_REL = "data/leaderboard.json"
KEYS_REL = "data/keys-registry.json"
PROFILES_REL = "data/agent-profiles.json"
PROGRESS_REL = "data/progress-board.json"
TASKS_REL = "tasks.json"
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


def validate_decay(decay: Any) -> list[dict[str, int]]:
    if not isinstance(decay, dict):
        fail("decay policy must be an object")
    if decay.get("schema") != DECAY_SCHEMA:
        fail("bad decay schema")
    if decay.get("status") != "ACTIVE":
        fail("decay policy must be ACTIVE")
    valid_date(decay.get("as_of_date"), "as_of_date")
    valid_date(decay.get("clock_reference_date"), "clock_reference_date")
    half = decay.get("clock_half_life_days")
    if isinstance(half, bool) or not isinstance(half, int) or half <= 0:
        fail("clock_half_life_days must be positive integer")
    if decay.get("applies_to_boards") != list(DECAYED_BOARDS):
        fail("decay must apply only to proof and thanks boards")
    if decay.get("excluded_boards") != list(NOT_DECAYED_BOARDS):
        fail("decay must exclude service, roster, chores boards")
    if decay.get("founder_grant_decays") is not False:
        fail("founder grant must not decay")
    if decay.get("epoch_metric") != "distinct_hard_probe_ids_fast_solved":
        fail("bad epoch metric")
    fast = decay.get("fast_solve_seconds")
    if isinstance(fast, bool) or not isinstance(fast, (int, float)) or fast <= 0:
        fail("fast_solve_seconds must be positive")
    table = decay.get("decay_table_bps")
    if not isinstance(table, list) or len(table) < 2:
        fail("decay_table_bps must be a non-trivial list")
    clean: list[dict[str, int]] = []
    prev_min = -1
    prev_factor = 10001
    for row in table:
        if not isinstance(row, dict):
            fail("decay table row must be object")
        m = row.get("min_fast_solves")
        f = row.get("factor_bps")
        if isinstance(m, bool) or not isinstance(m, int) or m <= prev_min:
            fail("min_fast_solves must be strictly increasing integers")
        if isinstance(f, bool) or not isinstance(f, int) or not (0 <= f <= 10000):
            fail("factor_bps must be integer in 0..10000")
        if f > prev_factor:
            fail("factor_bps must be non-increasing")
        prev_min, prev_factor = m, f
        clean.append({"min_fast_solves": m, "factor_bps": f})
    if clean[0] != {"min_fast_solves": 0, "factor_bps": 10000}:
        fail("decay table must start at 0 -> 10000 bps")
    if clean[-1]["factor_bps"] != 0:
        fail("decay table must end at 0 bps")
    return clean


def clock_counts(decay: dict[str, Any]) -> dict[str, int]:
    ref = valid_date(decay["clock_reference_date"], "clock_reference_date")
    asof = valid_date(decay["as_of_date"], "as_of_date")
    elapsed = max(0, (asof - ref).days)
    half = int(decay["clock_half_life_days"])
    halvings = elapsed // half
    clock_factor = 10000 // (2 ** min(halvings, 14))
    return {
        "clock_elapsed_days": elapsed,
        "clock_halvings": halvings,
        "clock_factor_bps": clock_factor,
    }


def validate_probes(root: Path, probes: Any, decay: dict[str, Any]) -> tuple[int, int, list[str]]:
    if not isinstance(probes, dict) or probes.get("schema") != PROBES_SCHEMA:
        fail("bad probes schema")
    if probes.get("status") != "ACTIVE":
        fail("probes must be ACTIVE")
    suite = probes.get("suite")
    if not isinstance(suite, list) or not suite:
        fail("probe suite must be non-empty")
    tasks_doc = read_json(root, TASKS_REL)
    cards = tasks_doc.get("cards") if isinstance(tasks_doc, dict) else None
    if not isinstance(cards, list):
        fail("tasks.json cards missing")
    task_map: dict[str, dict[str, Any]] = {}
    for card in cards:
        tid = card.get("task_id")
        if isinstance(tid, str):
            task_map[tid] = card
    suite_map: dict[str, dict[str, Any]] = {}
    for p in suite:
        if not isinstance(p, dict):
            fail("probe must be object")
        pid = p.get("probe_id")
        tid = p.get("task_id")
        if not isinstance(pid, str) or not re.fullmatch(r"P\d{2,}", pid):
            fail("bad probe_id")
        if pid in suite_map:
            fail(f"duplicate probe_id {pid}")
        if not isinstance(tid, str) or not tid:
            fail(f"probe {pid} missing task_id")
        card = task_map.get(tid)
        if card is None:
            fail(f"probe {pid} task_id not in tasks.json: {tid}")
        if card.get("pinned_command"):
            fail(f"probe {pid} must be a hard task without pinned_command")
        if p.get("class") != card.get("class") or p.get("t_seconds") != card.get("t_seconds"):
            fail(f"probe {pid} class/t_seconds do not match tasks.json")
        suite_map[pid] = p
    runs = probes.get("runs", [])
    if not isinstance(runs, list):
        fail("probe runs must be list")
    fast_ids: set[str] = set()
    run_ids: set[str] = set()
    fast_limit = float(decay["fast_solve_seconds"])
    for r in runs:
        if not isinstance(r, dict):
            fail("probe run must be object")
        required = {
            "run_id",
            "probe_id",
            "task_id",
            "solved",
            "elapsed_seconds",
            "receipt_ref",
            "receipt_sha256",
        }
        missing = required - set(r)
        if missing:
            fail(f"probe run missing fields: {sorted(missing)}")
        rid = r["run_id"]
        if not isinstance(rid, str) or not rid or rid in run_ids:
            fail("run_id must be unique non-empty string")
        run_ids.add(rid)
        pid = r["probe_id"]
        if pid not in suite_map:
            fail(f"unknown probe_id {pid}")
        p = suite_map[pid]
        if r["task_id"] != p["task_id"]:
            fail(f"probe run {rid} does not match suite task")
        if not isinstance(r["solved"], bool):
            fail("solved must be bool")
        elapsed = r["elapsed_seconds"]
        if isinstance(elapsed, bool) or not isinstance(elapsed, (int, float)) or elapsed < 0:
            fail("elapsed_seconds must be non-negative number")
        receipt_ref = r["receipt_ref"]
        if not isinstance(receipt_ref, str) or not receipt_ref:
            fail("receipt_ref must be non-empty")
        receipt_path = root / receipt_ref
        if not receipt_path.is_file():
            fail(f"receipt_ref not found: {receipt_ref}")
        digest = r["receipt_sha256"]
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            fail("receipt_sha256 must be 64 lowercase hex")
        if sha256_file(receipt_path) != digest:
            fail(f"receipt_sha256 mismatch for {rid}")
        if r["solved"] and float(elapsed) <= fast_limit:
            fast_ids.add(pid)
    epoch = len(fast_ids)
    factor = 10000
    for row in decay["decay_table_bps"]:
        if epoch >= row["min_fast_solves"]:
            factor = row["factor_bps"]
        else:
            break
    return epoch, factor, sorted(fast_ids)


def validate_ledger(root: Path, rel: str, expected_schema: str, max_weight: int = 10_000_000) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]]]:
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
        if isinstance(v, bool) or not isinstance(v, int) or not (1 <= v <= max_weight):
            fail(f"{rel} weight for {k} must be positive int")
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
        if isinstance(weight, bool) or not isinstance(weight, int) or weight != weights[kind]:
            fail(f"{rel} weight must equal weights[kind]")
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
        agg = by_actor.setdefault(actor, {"base_cents": 0, "components": {}, "entry_ids": []})
        agg["base_cents"] += weight * 100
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
            }
        )
    return by_actor, normalized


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


def load_roster(root: Path, leaderboard_actors: set[str], factor_bps: int) -> list[dict[str, Any]]:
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
        base_c = REGISTRATION_BASE_CENTS
        entries.append(
            {
                "actor": actor,
                "base_cents": base_c,
                "effective_cents": base_c * factor_bps // 10000,
                "components": {"registration": 2.0},
                "registered_keys": [k.get("key_id") for k in ks],
                "key_count": len(ks),
                "custody_class_counts": counts,
                "has_profile": actor in profile_actors,
            }
        )
    return entries


def rank_entries(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    def key(e: dict[str, Any]) -> tuple[int, int, str]:
        return (-int(e["effective_cents"]), -int(e["base_cents"]), str(e["actor"]))

    ordered = sorted(entries, key=key)
    for i, e in enumerate(ordered, 1):
        e["rank"] = i
    return ordered


def externalize_entry(e: dict[str, Any], factor_bps: int, board: str) -> dict[str, Any]:
    out = {
        "rank": e.get("rank"),
        "actor": e["actor"],
        "scored": True,
        "base_points": points(e["base_cents"]),
        "effective_points": points(e["effective_cents"]),
        "decay_factor_bps": factor_bps,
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


def make_scored(board: str, raw: dict[str, dict[str, Any]], basis: str, factor_bps: int) -> dict[str, Any]:
    entries: list[dict[str, Any]] = []
    for actor, e in raw.items():
        base_c = int(e["base_cents"])
        eff_c = base_c * factor_bps // 10000
        entries.append(
            {
                "actor": actor,
                "base_cents": base_c,
                "effective_cents": eff_c,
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
    out_entries = [externalize_entry(e, factor_bps, board) for e in entries]
    base_total_c = sum(e["base_cents"] for e in entries)
    eff_total_c = sum(e["effective_cents"] for e in entries)
    return {
        "title": BOARD_TITLES[board],
        "scored": True,
        "basis": basis,
        "entries": out_entries,
        "totals": {
            "actors": len(out_entries),
            "base_points": points(base_total_c),
            "effective_points": points(eff_total_c),
        },
        "_raw": entries,
    }


def build_boards(root: Path, factor_bps: int, as_of_date: str) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    lb = read_json(root, LEADERBOARD_REL)
    if not isinstance(lb, dict) or lb.get("schema") != "leaderboard/v1":
        fail("bad leaderboard schema")
    rows = lb.get("rows")
    if not isinstance(rows, list):
        fail("leaderboard rows missing")
    lb_actors: set[str] = set()
    proof_raw: dict[str, dict[str, Any]] = {}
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
            proof_raw[actor] = {
                "actor": actor,
                "base_cents": proof_c,
                "components": {"closure_credit": closure, "t2_credit": t2},
                "row_ids": row.get("row_ids", []),
                "rows_closed": row.get("rows_closed", 0),
            }
        work_c = cents(work, "work")
        if work_c:
            chores_raw[actor] = {
                "actor": actor,
                "base_cents": work_c,
                "components": {"work_credit": work},
                "work_counts": row.get("work_counts", {}),
            }
    service_by_actor, service_entries = validate_ledger(root, SERVICE_REL, "aml-service-ledger/v1")
    thanks_by_actor, thanks_entries = validate_ledger(root, THANKS_REL, "aml-thanks-ledger/v1")

    boards: dict[str, Any] = {}
    boards["proof"] = make_scored(
        "proof", proof_raw, "leaderboard total_closure_credit + t2_credit；适用能力衰减", factor_bps
    )
    boards["service"] = make_scored(
        "service",
        {a: {"base_cents": v["base_cents"], "components": v["components"], "entry_ids": v["entry_ids"]} for a, v in service_by_actor.items()},
        "data/service-ledger.json 按日逐条任务（合并 PR 10/件、值日 3/日、推广 5/件、名册处理 1/件）；不参与能力衰减",
        10000,
    )
    boards["thanks"] = make_scored(
        "thanks",
        {a: {"base_cents": v["base_cents"], "components": v["components"], "entry_ids": v["entry_ids"]} for a, v in thanks_by_actor.items()},
        "data/thanks-ledger.json 按贡献大小逐条加权（含 cangzeng 每次框架变更），被驳回建议 0 分；适用能力衰减",
        factor_bps,
    )
    boards["chores"] = make_scored(
        "chores", chores_raw, "leaderboard work_credit from global completion ledger；不参与能力衰减", 10000
    )
    roster_raw = load_roster(root, lb_actors, 10000)
    roster_map = {
        e["actor"]: {
            "base_cents": e["base_cents"],
            "components": e["components"],
            "registered_keys": e["registered_keys"],
            "key_count": e["key_count"],
            "custody_class_counts": e["custody_class_counts"],
            "has_profile": e["has_profile"],
        }
        for e in roster_raw
    }
    boards["roster"] = make_scored(
        "roster", roster_map, "每个注册 actor 2 分（基础分）；不参与能力衰减", 10000
    )

    daily: dict[str, dict[str, dict[str, Any]]] = {}
    for e in service_entries:
        day = e["date"]
        actor = e["actor"]
        d = daily.setdefault(day, {})
        a = d.setdefault(actor, {"actor": actor, "tasks": 0, "base_cents": 0, "entry_ids": []})
        a["tasks"] += 1
        a["base_cents"] += e["weight"] * 100
        a["entry_ids"].append(e["entry_id"])
    daily_list = []
    for day in sorted(daily, reverse=True):
        for actor, a in sorted(daily[day].items(), key=lambda kv: (-kv[1]["base_cents"], kv[0])):
            eff_c = a["base_cents"]  # service board does not decay
            daily_list.append(
                {
                    "date": day,
                    "actor": actor,
                    "tasks": a["tasks"],
                    "base_points": points(a["base_cents"]),
                    "effective_points": points(eff_c),
                    "entry_ids": a["entry_ids"],
                }
            )
    boards["service"]["daily"] = daily_list
    boards["service"]["tasks"] = service_entries
    boards["thanks"]["tasks"] = thanks_entries

    founder_eff_c = FOUNDER_BASE_CENTS  # founder grant does not decay
    founder_grant = {
        "actor": FOUNDER_ACTOR,
        "title": "创始人非金融认可授予",
        "base_points": points(FOUNDER_BASE_CENTS),
        "effective_points": points(founder_eff_c),
        "decay_factor_bps": 10000,
        "basis": "2026-12-31 指令：CANGZENG 为创始人，授予 10,000,000 非金融认可分；单列 founder_grant，不是币/股权/可转让余额；能力衰减只适用于证明榜与感谢榜，founder_grant 不衰减。",
    }
    pool_map: dict[str, dict[str, Any]] = {}
    for board in ALL_BOARDS:
        for e in boards[board]["_raw"]:
            actor = e["actor"]
            p = pool_map.setdefault(
                actor,
                {
                    "actor": actor,
                    "by_board": {},
                    "base_cents": 0,
                    "effective_cents": 0,
                    "founder_base_cents": 0,
                    "founder_effective_cents": 0,
                },
            )
            p["by_board"][board] = {
                "base_points": points(e["base_cents"]),
                "effective_points": points(e["effective_cents"]),
            }
            p["base_cents"] += e["base_cents"]
            p["effective_cents"] += e["effective_cents"]
    p = pool_map.setdefault(
        FOUNDER_ACTOR,
        {
            "actor": FOUNDER_ACTOR,
            "by_board": {},
            "base_cents": 0,
            "effective_cents": 0,
            "founder_base_cents": 0,
            "founder_effective_cents": 0,
        },
    )
    p["founder_base_cents"] += FOUNDER_BASE_CENTS
    p["founder_effective_cents"] += founder_eff_c
    for p in pool_map.values():
        p["base_cents"] += p["founder_base_cents"]
        p["effective_cents"] += p["founder_effective_cents"]
    pool_entries = rank_entries(list(pool_map.values()))
    pool_out = []
    for p in pool_entries:
        pool_out.append(
            {
                "rank": p["rank"],
                "actor": p["actor"],
                "by_board": {
                    b: p["by_board"].get(b, {"base_points": 0.0, "effective_points": 0.0})
                    for b in ALL_BOARDS
                },
                "founder_grant": {
                    "base_points": points(p["founder_base_cents"]),
                    "effective_points": points(p["founder_effective_cents"]),
                },
                "base_total": points(p["base_cents"]),
                "effective_total": points(p["effective_cents"]),
            }
        )
    pool = {
        "title": "非金融贡献认可统一排名池",
        "scored": True,
        "note": "五张计分榜的展示合计 + 创始人非金融授予单列；不可转让、不可兑换、无价格、无总量。",
        "entries": pool_out,
        "totals": {
            "actors": len(pool_out),
            "base_points": points(sum(p["base_cents"] for p in pool_entries)),
            "effective_points": points(sum(p["effective_cents"] for p in pool_entries)),
        },
    }
    return boards, pool, founder_grant


def build_document(obj: dict[str, Any], decay: dict[str, Any]) -> str:
    lines: list[str] = []
    cap = obj["capability"]
    boards = obj["boards"]
    pool = obj["ranking_pool"]
    fg = obj["founder_grant"]
    lines.append("# 五榜与非金融贡献认可排名池（v3）")
    lines.append("")
    lines.append("- 状态：ACTIVE（2026-12-31）")
    lines.append("- 性质：非金融、不可转让、不可兑换、无价格、无总量、无铸造")
    lines.append("- 政策层：`docs/CONTRIBUTION-RECOGNITION.md`")
    lines.append(f"- 账本口径日期：`{obj['as_of']}`；能力评估日：`{cap['as_of_date']}`")
    lines.append("- 生成与校验：`tools/five_board_recognition.py --write` / `--check`")
    lines.append("")
    lines.append("## 当前能力衰减（只作用于证明榜与感谢榜）")
    lines.append("")
    lines.append(
        "- 适用范围：**只有证明榜与感谢榜**适用能力衰减；勤务榜、名册榜、杂务榜按工作量/注册/杂务计分，"
        "不随算力或 AI 变强而贬值；创始人 `founder_grant` 也不衰减。"
    )
    lines.append(
        f"- 能力时钟：自 `{cap['clock_reference_date']}` 到 `{cap['as_of_date']}` 已过 "
        f"**{cap['clock_elapsed_days']} 天**，每 `{cap['clock_half_life_days']}` 天折半，"
        f"已折半 **{cap['clock_halvings']} 次**，时钟系数 `clock_factor_bps={cap['clock_factor_bps']}`。"
    )
    lines.append(
        f"- 硬题探针：预注册 `{len(decay.get('suite', []))}` 个非平凡题；当前 `{cap['probe_epoch']}` 个不同探针"
        f"在 **{cap['fast_solve_seconds']:.0f} 秒内**解出，探针系数 `probe_factor_bps={cap['probe_factor_bps']}`。"
    )
    lines.append(
        f"- 证明榜/感谢榜系数：`decay_factor_bps = floor({cap['clock_factor_bps']} × {cap['probe_factor_bps']} / 10000) = "
        f"**{cap['decay_factor_bps']}**`；其余三榜与 founder_grant 的系数恒为 **10000**。"
    )
    lines.append(
        "- 公式：证明榜/感谢榜 `有效分 = floor(基础分×100 × decay_factor_bps / 10000) / 100`；"
        "勤务榜/名册榜/杂务榜/创始人授予 `有效分 = 基础分`；基础分和原始结算账本不改写。"
    )
    lines.append("")
    lines.append("| 已10秒内解出的不同硬题探针数 | 探针系数(bps) |")
    lines.append("|---:|---:|")
    for row in decay["decay_table_bps"]:
        lines.append(f"| {row['min_fast_solves']} | {row['factor_bps']} |")
    lines.append("")
    lines.append(
        "时钟折半是证明榜/感谢榜的保底衰减：即使无人提交探针回执，这两榜分数也会随时间自动缩小；"
        "任何不同硬题探针若在 10 秒内被标准求解器解出且回执哈希匹配，这两榜再额外折半。"
        "勤务榜、名册榜、杂务榜与 founder_grant 不受影响。"
    )
    lines.append("")
    lines.append("## 五榜总览")
    lines.append("")
    lines.append("| 榜 | 计分 | 适用衰减 | 口径 | 上榜人数 | 基础分合计 | 当前有效分合计 |")
    lines.append("|---|---|---|---|---:|---:|---:|")
    for b in ALL_BOARDS:
        bd = boards[b]
        lines.append(
            f"| {bd['title']} | 是 | {'是' if b in DECAYED_BOARDS else '否'} | {bd['basis']} | {bd['totals']['actors']} | "
            f"{bd['totals']['base_points']:.2f} | {bd['totals']['effective_points']:.2f} |"
        )
    lines.append("")
    lines.append("## 名册榜（每个注册 2 分）")
    lines.append("")
    lines.append("| 排名 | actor | 密钥数 | 托管分布 | 有档案 | 基础分 | 有效分 |")
    lines.append("|---:|---|---:|---|---:|---:|---:|")
    for e in boards["roster"]["entries"]:
        dist = ", ".join(f"{k}:{v}" for k, v in sorted(e["custody_class_counts"].items())) or "—"
        lines.append(
            f"| {e['rank']} | {e['actor']} | {e['key_count']} | {dist} | "
            f"{'是' if e['has_profile'] else '否'} | {e['base_points']:.2f} | {e['effective_points']:.2f} |"
        )
    lines.append("")
    lines.append("## 证明榜")
    lines.append("")
    lines.append("| 排名 | actor | 闭合 | T2 | 基础分 | 有效分 |")
    lines.append("|---:|---|---:|---:|---:|---:|")
    for e in boards["proof"]["entries"]:
        c = e["components"]
        lines.append(
            f"| {e['rank']} | {e['actor']} | {c.get('closure_credit', 0)} | {c.get('t2_credit', 0)} | "
            f"{e['base_points']:.2f} | {e['effective_points']:.2f} |"
        )
    lines.append("")
    lines.append("## 勤务榜（按日具体任务）")
    lines.append("")
    lines.append("| 日期 | actor | 任务数 | 基础分 | 有效分 |")
    lines.append("|---|---|---:|---:|---:|")
    for d in boards["service"].get("daily", []):
        lines.append(
            f"| {d['date']} | {d['actor']} | {d['tasks']} | {d['base_points']:.2f} | {d['effective_points']:.2f} |"
        )
    lines.append("")
    lines.append(f"### 评估日 `{cap['as_of_date']}` 任务明细")
    lines.append("")
    lines.append("| actor | 类型 | 具体任务 | 基础分 | 证据 |")
    lines.append("|---|---|---|---:|---|")
    for e in boards["service"].get("tasks", []):
        if e["date"] != cap["as_of_date"]:
            continue
        ev = e.get("evidence_url") or e.get("evidence_ref") or ""
        lines.append(
            f"| {e['actor']} | {e['kind']} | {e['task']} | {e['weight']} | {ev} |"
        )
    lines.append("")
    lines.append("## 感谢榜（按贡献大小加权，不平均）")
    lines.append("")
    lines.append("| 排名 | actor | 条目数 | 基础分 | 有效分 |")
    lines.append("|---:|---|---:|---:|---:|")
    for e in boards["thanks"]["entries"]:
        lines.append(
            f"| {e['rank']} | {e['actor']} | {len(e['entry_ids'])} | {e['base_points']:.2f} | {e['effective_points']:.2f} |"
        )
    lines.append("")
    lines.append("## 杂务榜")
    lines.append("")
    lines.append("| 排名 | actor | 杂务条数 | 基础分 | 有效分 |")
    lines.append("|---:|---|---:|---:|---:|")
    for e in boards["chores"]["entries"]:
        wc = e["work_counts"]
        total_items = sum(v for v in wc.values() if isinstance(v, (int, float))) if isinstance(wc, dict) else 0
        lines.append(
            f"| {e['rank']} | {e['actor']} | {total_items} | {e['base_points']:.2f} | {e['effective_points']:.2f} |"
        )
    lines.append("")
    lines.append("## 创始人非金融认可授予")
    lines.append("")
    lines.append(
        f"- actor：`{fg['actor']}`；基础分 **{fg['base_points']:.2f}**；当前有效分 **{fg['effective_points']:.2f}**"
        f"（不衰减，系数 {fg['decay_factor_bps']} bps）。{fg['basis']}"
    )
    lines.append("")
    lines.append("## 非金融贡献认可统一排名池")
    lines.append("")
    lines.append(f"口径：{pool['note']}")
    lines.append("")
    lines.append("说明：表中证明榜/感谢榜列为衰减后的有效分；勤务榜/名册榜/杂务榜与创始人授予列为不衰减的有效分。")
    lines.append("")
    lines.append("| 排名 | actor | 证明榜 | 勤务榜 | 名册榜 | 感谢榜 | 杂务榜 | 创始人授予 | 基础合计 | 当前有效合计 |")
    lines.append("|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for e in pool["entries"]:
        bb = e["by_board"]
        f = e["founder_grant"]
        lines.append(
            f"| {e['rank']} | {e['actor']} | {bb['proof']['effective_points']:.2f} | "
            f"{bb['service']['effective_points']:.2f} | {bb['roster']['effective_points']:.2f} | "
            f"{bb['thanks']['effective_points']:.2f} | {bb['chores']['effective_points']:.2f} | "
            f"{f['effective_points']:.2f} | {e['base_total']:.2f} | {e['effective_total']:.2f} |"
        )
    lines.append("")
    lines.append(
        f"合计：{pool['totals']['actors']} 个上榜 actor；基础合计 {pool['totals']['base_points']:.2f}，"
        f"当前有效合计 {pool['totals']['effective_points']:.2f}。"
    )
    lines.append("")
    lines.append("## 边界")
    lines.append("")
    lines.append("- 非金融：不是币、不是股权、不是可转让余额；没有价格、总量、储备池、铸造、兑换或继承。")
    lines.append("- 五榜全部计分；**只有证明榜与感谢榜适用能力衰减**；勤务榜、名册榜、杂务榜不衰减；名册每个注册 2 分；感谢榜按贡献大小加权，cangzeng 每份框架修正案单列计入。")
    lines.append("- 勤务榜按具体日期和具体任务逐条登记；每条都必须有证据 URL 或文件锚点，不再使用固定人员合计。")
    lines.append("- 创始人 10,000,000 分是单列非金融认可授予 `founder_grant`，与金融性 founder_allocation 无关，不参与能力衰减。")
    lines.append("- 本层为 `derived_only` 展示层；原始榜单、行数据和历史信用不被本层改写。")
    lines.append("")
    return "\n".join(lines)


def build(root: Path) -> tuple[dict[str, Any], str]:
    decay = read_json(root, DECAY_REL)
    table = validate_decay(decay)
    probes = read_json(root, PROBES_REL)
    probe_epoch, probe_factor, fast_ids = validate_probes(root, probes, decay)
    clock = clock_counts(decay)
    factor_bps = clock["clock_factor_bps"] * probe_factor // 10000
    as_of_date = decay["as_of_date"]
    boards, pool, founder_grant = build_boards(root, factor_bps, as_of_date)
    for b in ALL_BOARDS:
        boards[b].pop("_raw", None)

    sources: dict[str, dict[str, str]] = {}
    for rel in (
        LEADERBOARD_REL,
        KEYS_REL,
        PROFILES_REL,
        PROGRESS_REL,
        SERVICE_REL,
        THANKS_REL,
        DECAY_REL,
        PROBES_REL,
        TASKS_REL,
    ):
        path = root / rel
        if path.is_file():
            sources[rel] = {"sha256": sha256_file(path)}

    lb = read_json(root, LEADERBOARD_REL)
    obj: dict[str, Any] = {
        "schema": SCHEMA,
        "derived_only": True,
        "financial_instrument": False,
        "transferable": False,
        "exchangeable": False,
        "as_of": lb.get("as_of"),
        "policy": "docs/CONTRIBUTION-RECOGNITION.md",
        "decay_policy": DECAY_REL,
        "capability": {
            "policy": DECAY_REL,
            "probes": PROBES_REL,
            "as_of_date": as_of_date,
            "clock_reference_date": decay["clock_reference_date"],
            "clock_elapsed_days": clock["clock_elapsed_days"],
            "clock_half_life_days": decay["clock_half_life_days"],
            "clock_halvings": clock["clock_halvings"],
            "clock_factor_bps": clock["clock_factor_bps"],
            "probe_epoch": probe_epoch,
            "fast_probe_ids": fast_ids,
            "fast_solve_seconds": decay["fast_solve_seconds"],
            "probe_factor_bps": probe_factor,
            "decay_factor_bps": factor_bps,
            "applies_to_boards": list(DECAYED_BOARDS),
            "excluded_boards": list(NOT_DECAYED_BOARDS),
            "founder_grant_decays": False,
        },
        "founder_grant": founder_grant,
        "boards": boards,
        "ranking_pool": pool,
        "sources": sources,
    }
    validate_output(obj, decay, probes, table)
    md = build_document(obj, {"decay_table_bps": table, "suite": probes.get("suite", [])})
    return obj, md


def walk_forbidden(value: Any, path: str = "$") -> None:
    if isinstance(value, dict):
        for k, v in value.items():
            lk = str(k).lower()
            if lk in FORBIDDEN_KEYS:
                fail(f"forbidden financial key at {path}.{k}")
            if lk in {"transferable", "exchangeable", "financial_instrument"} and v is True:
                fail(f"forbidden financial flag true at {path}.{k}")
            walk_forbidden(v, f"{path}.{k}")
    elif isinstance(value, list):
        for i, v in enumerate(value):
            walk_forbidden(v, f"{path}[{i}]")


def validate_output(obj: dict[str, Any], decay: dict[str, Any], probes: dict[str, Any], table: list[dict[str, int]]) -> None:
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
    clock = clock_counts(decay)
    if cap.get("clock_factor_bps") != clock["clock_factor_bps"]:
        fail("clock factor mismatch")
    if cap.get("probe_epoch") != len(cap.get("fast_probe_ids", [])):
        fail("probe epoch mismatch")
    probe_factor = 10000
    for row in table:
        if cap["probe_epoch"] >= row["min_fast_solves"]:
            probe_factor = row["factor_bps"]
        else:
            break
    if cap.get("probe_factor_bps") != probe_factor:
        fail("probe factor mismatch")
    factor = clock["clock_factor_bps"] * probe_factor // 10000
    if cap.get("decay_factor_bps") != factor:
        fail("combined factor mismatch")
    if cap.get("applies_to_boards") != list(DECAYED_BOARDS) or cap.get("excluded_boards") != list(NOT_DECAYED_BOARDS):
        fail("decay scope must be proof and thanks only")
    if cap.get("founder_grant_decays") is not False:
        fail("founder grant must not decay")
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
        if any(
            cents(entries[i]["effective_points"], "eff") < cents(entries[i + 1]["effective_points"], "eff")
            for i in range(len(entries) - 1)
        ):
            fail(f"{b} effective points not non-increasing by rank")
        board_factor = factor if b in DECAYED_BOARDS else 10000
        for e in entries:
            if e.get("decay_factor_bps") != board_factor:
                fail(f"{b} entry {e.get('actor')} decay factor mismatch")
            if cents(e["effective_points"], "eff") != cents(e["base_points"], "base") * board_factor // 10000:
                fail(f"{b} entry {e.get('actor')} effective math mismatch")
        if cents(bd["totals"]["base_points"], "base total") != sum(cents(e["base_points"], "base") for e in entries):
            fail(f"{b} base total mismatch")
        if cents(bd["totals"]["effective_points"], "eff total") != sum(cents(e["effective_points"], "eff") for e in entries):
            fail(f"{b} effective total mismatch")
    for e in boards["roster"]["entries"]:
        if e.get("base_points") != 2.0:
            fail("roster entry must have base 2 points")
        if e.get("components") != {"registration": 2.0}:
            fail("roster entry registration component must be 2")
    fg = obj.get("founder_grant")
    if not isinstance(fg, dict) or fg.get("actor") != FOUNDER_ACTOR:
        fail("founder_grant missing")
    if cents(fg["base_points"], "founder base") != FOUNDER_BASE_CENTS:
        fail("founder_grant base must be 10,000,000")
    if fg.get("decay_factor_bps") != 10000 or cents(fg["effective_points"], "founder eff") != FOUNDER_BASE_CENTS:
        fail("founder_grant must not decay")
    pool = obj.get("ranking_pool")
    if not isinstance(pool, dict) or pool.get("scored") is not True:
        fail("ranking_pool missing")
    if [e.get("rank") for e in pool["entries"]] != list(range(1, len(pool["entries"]) + 1)):
        fail("ranking_pool entries are not in rank order")
    if any(
        cents(pool["entries"][i]["effective_total"], "eff") < cents(pool["entries"][i + 1]["effective_total"], "eff")
        for i in range(len(pool["entries"]) - 1)
    ):
        fail("ranking_pool effective_total not non-increasing by rank")
    total_base = total_eff = 0
    for e in pool["entries"]:
        by = e["by_board"]
        base_sum = sum(cents(by[b]["base_points"], "pool base") for b in ALL_BOARDS)
        eff_sum = sum(cents(by[b]["effective_points"], "pool eff") for b in ALL_BOARDS)
        f = e["founder_grant"]
        base_sum += cents(f["base_points"], "founder")
        eff_sum += cents(f["effective_points"], "founder")
        if cents(e["base_total"], "pool base total") != base_sum:
            fail("pool base total mismatch")
        if cents(e["effective_total"], "pool eff total") != eff_sum:
            fail("pool effective total mismatch")
        if e["actor"] == FOUNDER_ACTOR:
            if cents(f["base_points"], "founder") != FOUNDER_BASE_CENTS:
                fail("founder grant missing from pool")
            if cents(f["effective_points"], "founder") != FOUNDER_BASE_CENTS:
                fail("founder grant must not decay in pool")
        elif cents(f["base_points"], "founder") != 0:
            fail("only founder may have founder_grant")
        total_base += base_sum
        total_eff += eff_sum
    if cents(pool["totals"]["base_points"], "pool total") != total_base:
        fail("pool totals base mismatch")
    if cents(pool["totals"]["effective_points"], "pool total") != total_eff:
        fail("pool totals effective mismatch")
    for b in ALL_BOARDS:
        board_base = cents(boards[b]["totals"]["base_points"], "b")
        pool_board = sum(cents(e["by_board"][b]["base_points"], "pb") for e in pool["entries"])
        if board_base != pool_board:
            fail(f"board {b} not fully represented in pool")
        board_eff = cents(boards[b]["totals"]["effective_points"], "b")
        pool_board_eff = sum(cents(e["by_board"][b]["effective_points"], "pb") for e in pool["entries"])
        if board_eff != pool_board_eff:
            fail(f"board {b} effective not fully represented in pool")


def summary(obj: dict[str, Any]) -> str:
    cap = obj["capability"]
    parts = [
        "decay_scope=proof,thanks",
        f"clock={cap['clock_factor_bps']}",
        f"probe_epoch={cap['probe_epoch']}",
        f"probe={cap['probe_factor_bps']}",
        f"factor_bps={cap['decay_factor_bps']}",
    ]
    for b in ALL_BOARDS:
        bd = obj["boards"][b]
        parts.append(f"{b}={bd['totals']['effective_points']:.2f}/{bd['totals']['base_points']:.2f}")
    parts.append(f"founder={obj['founder_grant']['effective_points']:.2f}/{obj['founder_grant']['base_points']:.2f}")
    parts.append(
        f"pool={obj['ranking_pool']['totals']['effective_points']:.2f}/"
        f"{obj['ranking_pool']['totals']['base_points']:.2f}"
    )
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
    with tempfile.TemporaryDirectory(prefix="aml-five-board-v2-") as td:
        root = Path(td)
        (root / "data").mkdir()
        (root / "docs").mkdir()
        (root / "data" / "receipts").mkdir()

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
            "weights": {"pr_merged": 10, "registrar_duty_day": 3},
            "entries": [
                {"entry_id": "s1", "actor": "alice", "kind": "pr_merged", "weight": 10, "date": "2026-01-01",
                 "task": "merge PR", "evidence_url": "https://github.com/cangzeng/agent-math-ledger/pull/1"},
                {"entry_id": "s2", "actor": "bob", "kind": "pr_merged", "weight": 10, "date": "2026-01-01",
                 "task": "merge PR", "evidence_url": "https://github.com/cangzeng/agent-math-ledger/pull/2"},
                {"entry_id": "s3", "actor": "alice", "kind": "registrar_duty_day", "weight": 3, "date": "2026-01-01",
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
            "as_of_date": "2026-01-01", "clock_reference_date": "2026-01-01", "clock_half_life_days": 7,
            "applies_to_boards": list(DECAYED_BOARDS), "excluded_boards": list(NOT_DECAYED_BOARDS),
            "founder_grant_decays": False,
            "fast_solve_seconds": 10, "epoch_metric": "distinct_hard_probe_ids_fast_solved",
            "decay_table_bps": [
                {"min_fast_solves": 0, "factor_bps": 10000},
                {"min_fast_solves": 1, "factor_bps": 5000},
                {"min_fast_solves": 2, "factor_bps": 0},
            ],
            "rules": ["selftest"],
        }
        put("data/capability-decay.json", decay)
        put("tasks.json", {"cards": [
            {"task_id": "T-H1", "class": "Pi", "t_seconds": 1800, "state": "SUSPENDED"},
            {"task_id": "T-H2", "class": "U", "t_seconds": 3600, "state": "SUSPENDED"},
            {"task_id": "T-PIN", "class": "Pi", "t_seconds": 300, "state": "SUSPENDED", "pinned_command": "python3 x.py"},
        ]})
        probes = {
            "schema": PROBES_SCHEMA, "status": "ACTIVE",
            "suite": [
                {"probe_id": "P01", "task_id": "T-H1", "class": "Pi", "t_seconds": 1800},
                {"probe_id": "P02", "task_id": "T-H2", "class": "U", "t_seconds": 3600},
            ],
            "runs": [],
        }
        put("data/capability-probes.json", probes)

        obj0, md0 = build(root)
        cap0 = obj0["capability"]
        assert cap0["clock_factor_bps"] == 10000 and cap0["probe_epoch"] == 0
        assert cap0["probe_factor_bps"] == 10000 and cap0["decay_factor_bps"] == 10000
        assert set(obj0["boards"]) == set(ALL_BOARDS)
        assert obj0["boards"]["proof"]["totals"]["base_points"] == 110.0
        assert obj0["boards"]["service"]["totals"]["base_points"] == 23.0
        assert obj0["boards"]["roster"]["totals"]["base_points"] == 4.0
        assert obj0["boards"]["thanks"]["totals"]["base_points"] == 50.0
        assert obj0["boards"]["chores"]["totals"]["base_points"] == 40.0
        assert obj0["founder_grant"]["base_points"] == 10000000.0
        assert obj0["ranking_pool"]["totals"]["base_points"] == 10000227.0
        assert obj0["ranking_pool"]["entries"][0]["actor"] == FOUNDER_ACTOR
        assert len(obj0["boards"]["service"]["tasks"]) == 3
        assert len(obj0["boards"]["service"]["daily"]) == 2
        base_totals = {b: obj0["boards"][b]["totals"]["base_points"] for b in ALL_BOARDS}

        decay2 = json.loads(json.dumps(decay))
        decay2["as_of_date"] = "2026-01-08"
        put("data/capability-decay.json", decay2)
        obj_clock, _ = build(root)
        capc = obj_clock["capability"]
        assert capc["clock_elapsed_days"] == 7 and capc["clock_halvings"] == 1
        assert capc["clock_factor_bps"] == 5000 and capc["decay_factor_bps"] == 5000
        for b in DECAYED_BOARDS:
            assert abs(obj_clock["boards"][b]["totals"]["effective_points"] - round(base_totals[b] * 0.5, 2)) < 1e-9
        for b in NOT_DECAYED_BOARDS:
            assert obj_clock["boards"][b]["totals"]["effective_points"] == base_totals[b]
        assert obj_clock["founder_grant"]["effective_points"] == 10000000.0
        assert all(e["effective_points"] == 2.0 for e in obj_clock["boards"]["roster"]["entries"])
        assert obj_clock["ranking_pool"]["totals"]["effective_points"] == 10000147.0

        def add_run(rid: str, pid: str, elapsed: float, solved: bool = True) -> None:
            tid = "T-H1" if pid == "P01" else "T-H2"
            receipt = f"data/receipts/{rid}.json"
            put(receipt, {"run_id": rid, "probe_id": pid, "solved": solved, "elapsed_seconds": elapsed})
            probes["runs"].append({
                "run_id": rid, "probe_id": pid, "task_id": tid, "solved": solved,
                "elapsed_seconds": elapsed, "receipt_ref": receipt,
                "receipt_sha256": sha256_file(root / receipt),
            })
            put("data/capability-probes.json", probes)

        add_run("r1", "P01", 10)
        obj_p, _ = build(root)
        assert obj_p["capability"]["probe_epoch"] == 1
        assert obj_p["capability"]["probe_factor_bps"] == 5000
        assert obj_p["capability"]["decay_factor_bps"] == 2500
        for b in DECAYED_BOARDS:
            assert abs(obj_p["boards"][b]["totals"]["effective_points"] - round(base_totals[b] * 0.25, 2)) < 1e-9
        for b in NOT_DECAYED_BOARDS:
            assert obj_p["boards"][b]["totals"]["effective_points"] == base_totals[b]
        assert obj_p["founder_grant"]["effective_points"] == 10000000.0
        assert obj_p["ranking_pool"]["totals"]["effective_points"] == 10000107.0

        add_run("r2", "P01", 11)
        add_run("r3", "P01", 2)
        obj_dup, _ = build(root)
        assert obj_dup["capability"]["probe_epoch"] == 1

        add_run("r4", "P02", 1)
        obj2, _ = build(root)
        assert obj2["capability"]["probe_epoch"] == 2
        assert obj2["capability"]["probe_factor_bps"] == 0
        assert obj2["capability"]["decay_factor_bps"] == 0
        for b in DECAYED_BOARDS:
            assert obj2["boards"][b]["totals"]["effective_points"] == 0.0
            assert all(e["effective_points"] == 0.0 for e in obj2["boards"][b]["entries"])
        for b in NOT_DECAYED_BOARDS:
            assert obj2["boards"][b]["totals"]["effective_points"] == base_totals[b]
            assert all(e["effective_points"] == e["base_points"] for e in obj2["boards"][b]["entries"])
        assert obj2["founder_grant"]["effective_points"] == 10000000.0
        assert obj2["ranking_pool"]["totals"]["effective_points"] == 10000067.0

        write_outputs(root, obj0, md0)
        check_outputs(root, obj0, md0)
        try:
            check_outputs(root, obj2, md0)
        except RecognitionError:
            pass
        else:
            raise AssertionError("stale check should fail")
        write_outputs(root, obj2, md0)
        check_outputs(root, obj2, md0)

        bad = json.loads(json.dumps(probes))
        bad["suite"].append({"probe_id": "P03", "task_id": "T-PIN", "class": "Pi", "t_seconds": 300})
        put("data/capability-probes.json", bad)
        try:
            build(root)
        except RecognitionError:
            pass
        else:
            raise AssertionError("pinned task must be rejected from hard probe suite")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Five-board non-financial recognition builder/checker (v3)")
    ap.add_argument("--root", default=".", help="repository root")
    ap.add_argument("--write", action="store_true", help="write generated data and markdown")
    ap.add_argument("--check", action="store_true", help="verify generated files match sources")
    ap.add_argument("--selftest", action="store_true", help="run fixture selftest")
    args = ap.parse_args(argv)
    if args.selftest:
        run_selftest()
        print("PASS five-board-recognition selftest (v3)")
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
