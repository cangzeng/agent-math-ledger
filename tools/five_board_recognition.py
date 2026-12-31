#!/usr/bin/env python3
"""Build and verify the five-board non-financial recognition layer.

The layer is derived-only: it reads existing settlement ledgers and adds no
currency, transferable balance, price, reserve, or minting. Every scored board
uses the shared capability-decay factor from data/capability-decay.json; the
roster board is non-scoring.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import shutil
import sys
import tempfile
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

SCHEMA = "aml-five-board-recognition/v1"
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

SCORED_BOARDS = ("proof", "service", "thanks", "chores")
ALL_BOARDS = ("proof", "service", "roster", "thanks", "chores")
BOARD_TITLES = {
    "proof": "证明榜",
    "service": "勤务榜",
    "roster": "名册榜",
    "thanks": "感谢榜",
    "chores": "杂务榜",
}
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


def validate_decay(decay: Any) -> list[dict[str, int]]:
    if not isinstance(decay, dict):
        fail("decay policy must be an object")
    if decay.get("schema") != "aml-capability-decay/v1":
        fail("bad decay schema")
    if decay.get("status") != "ACTIVE":
        fail("decay policy must be ACTIVE")
    if decay.get("applies_to_boards") != list(SCORED_BOARDS):
        fail("decay must apply to all four scored boards")
    if decay.get("excluded_boards") != ["roster"]:
        fail("roster must be the excluded non-scoring board")
    if decay.get("epoch_metric") != "distinct_probe_ids_fast_solved":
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


def validate_probes(root: Path, probes: Any, decay: dict[str, Any]) -> tuple[int, int, list[str]]:
    if not isinstance(probes, dict) or probes.get("schema") != "aml-capability-probes/v1":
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
        cmd = p.get("pinned_command")
        if not isinstance(pid, str) or not re.fullmatch(r"P\d{2,}", pid):
            fail("bad probe_id")
        if pid in suite_map:
            fail(f"duplicate probe_id {pid}")
        if not isinstance(tid, str) or not isinstance(cmd, str) or not tid or not cmd:
            fail(f"probe {pid} missing task_id/pinned_command")
        card = task_map.get(tid)
        if card is None:
            fail(f"probe {pid} task_id not in tasks.json: {tid}")
        if card.get("pinned_command") != cmd:
            fail(f"probe {pid} pinned_command does not match tasks.json")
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
            "pinned_command",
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
        if r["task_id"] != p["task_id"] or r["pinned_command"] != p["pinned_command"]:
            fail(f"probe run {rid} does not match suite task/command")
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
    table = decay["decay_table_bps"]
    factor = table[0]["factor_bps"]
    for row in table:
        if epoch >= row["min_fast_solves"]:
            factor = row["factor_bps"]
        else:
            break
    return epoch, factor, sorted(fast_ids)


def validate_ledger(root: Path, rel: str, expected_schema: str, max_weight: int = 100) -> dict[str, dict[str, Any]]:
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
    for e in entries:
        if not isinstance(e, dict):
            fail(f"{rel} entry must be object")
        required = {"entry_id", "actor", "kind", "weight", "evidence_ref", "anchor"}
        if required - set(e):
            fail(f"{rel} entry missing fields: {sorted(required - set(e))}")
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
        ref = e["evidence_ref"]
        if not isinstance(ref, str) or not ref or "external-rejections" in ref:
            fail(f"{rel} bad evidence_ref {ref}")
        path = root / ref
        if not path.is_file():
            fail(f"{rel} evidence_ref missing: {ref}")
        anchor = e["anchor"]
        if not isinstance(anchor, str) or not anchor:
            fail(f"{rel} bad anchor")
        if anchor not in path.read_text(encoding="utf-8", errors="replace"):
            fail(f"{rel} anchor not found in {ref}: {anchor!r}")
        agg = by_actor.setdefault(actor, {"base_cents": 0, "components": {}, "entry_ids": []})
        agg["base_cents"] += weight * 100
        agg["components"][kind] = agg["components"].get(kind, 0) + weight
        agg["entry_ids"].append(eid)
    return by_actor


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
                "rank": None,
                "scored": False,
                "registered_keys": [k.get("key_id") for k in ks],
                "key_count": len(ks),
                "custody_class_counts": counts,
                "has_profile": actor in profile_actors,
                "base_points": None,
                "effective_points": None,
                "decay_factor_bps": None,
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
    return out


def build_boards(root: Path, factor_bps: int) -> tuple[dict[str, Any], dict[str, Any]]:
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
    service_raw = validate_ledger(root, SERVICE_REL, "aml-service-ledger/v1")
    thanks_raw = validate_ledger(root, THANKS_REL, "aml-thanks-ledger/v1")

    boards: dict[str, Any] = {}

    def make_scored(board: str, raw: dict[str, dict[str, Any]], basis: str) -> dict[str, Any]:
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

    def prep_ledger(raw: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        for actor, agg in raw.items():
            out[actor] = {
                "actor": actor,
                "base_cents": agg["base_cents"],
                "components": agg["components"],
                "entry_ids": agg["entry_ids"],
            }
        return out

    boards["proof"] = make_scored(
        "proof",
        proof_raw,
        "leaderboard total_closure_credit + t2_credit",
    )
    boards["service"] = make_scored(
        "service",
        prep_ledger(service_raw),
        "data/service-ledger.json documented service artifacts",
    )
    boards["thanks"] = make_scored(
        "thanks",
        prep_ledger(thanks_raw),
        "data/thanks-ledger.json documented external acknowledgments; rejections are zero",
    )
    boards["chores"] = make_scored(
        "chores",
        chores_raw,
        "leaderboard work_credit from global completion ledger",
    )
    roster_entries = load_roster(root, lb_actors)
    boards["roster"] = {
        "title": BOARD_TITLES["roster"],
        "scored": False,
        "basis": "registered actors from keys-registry, leaderboard, profiles and progress-board; registration never earns points",
        "entries": roster_entries,
        "totals": {"actors": len(roster_entries)},
    }

    # Build unified non-financial ranking pool from the four scored boards.
    pool_map: dict[str, dict[str, Any]] = {}
    for board in SCORED_BOARDS:
        for e in boards[board]["_raw"]:
            actor = e["actor"]
            p = pool_map.setdefault(
                actor,
                {"actor": actor, "by_board": {}, "base_cents": 0, "effective_cents": 0},
            )
            p["by_board"][board] = {
                "base_points": points(e["base_cents"]),
                "effective_points": points(e["effective_cents"]),
            }
            p["base_cents"] += e["base_cents"]
            p["effective_cents"] += e["effective_cents"]
    pool_entries: list[dict[str, Any]] = []
    for p in pool_map.values():
        eff_b = p["effective_cents"]
        base_b = p["base_cents"]
        pool_entries.append(
            {
                "actor": p["actor"],
                "base_cents": base_b,
                "effective_cents": eff_b,
                "by_board": {
                    b: p["by_board"].get(b, {"base_points": 0.0, "effective_points": 0.0})
                    for b in SCORED_BOARDS
                },
            }
        )
    pool_entries = rank_entries(pool_entries)
    pool_out = []
    for p in pool_entries:
        pool_out.append(
            {
                "rank": p["rank"],
                "actor": p["actor"],
                "by_board": p["by_board"],
                "base_total": points(p["base_cents"]),
                "effective_total": points(p["effective_cents"]),
            }
        )
    pool = {
        "title": "非金融贡献认可排名池",
        "scored": True,
        "note": "四张计分榜的展示合计；不写入任何原始账本，不可转让、不可兑换、无价格、无总量。",
        "entries": pool_out,
        "totals": {
            "actors": len(pool_out),
            "base_points": points(sum(p["base_cents"] for p in pool_entries)),
            "effective_points": points(sum(p["effective_cents"] for p in pool_entries)),
        },
    }
    return boards, pool


def build_document(obj: dict[str, Any], decay: dict[str, Any]) -> str:
    lines: list[str] = []
    cap = obj["capability"]
    boards = obj["boards"]
    pool = obj["ranking_pool"]
    lines.append("# 五榜与非金融贡献认可排名池")
    lines.append("")
    lines.append("- 状态：ACTIVE（2026-12-31）")
    lines.append("- 性质：非金融、不可转让、不可兑换、无价格、无总量、无铸造")
    lines.append("- 政策层：`docs/CONTRIBUTION-RECOGNITION.md`")
    lines.append(f"- 账本口径日期：`{obj['as_of']}`")
    lines.append("- 生成与校验：`tools/five_board_recognition.py --write` / `--check`")
    lines.append("")
    lines.append("## 五榜总览")
    lines.append("")
    lines.append("| 榜 | 计分 | 口径 | 上榜人数 | 基础分合计 | 当前有效分合计 |")
    lines.append("|---|---|---|---:|---:|---:|")
    for b in ALL_BOARDS:
        bd = boards[b]
        if bd["scored"]:
            top = bd["entries"][0]["actor"] if bd["entries"] else "—"
            lines.append(
                f"| {bd['title']} | 是 | {bd['basis']}；榜首 {top} | {bd['totals']['actors']} | "
                f"{bd['totals']['base_points']:.2f} | {bd['totals']['effective_points']:.2f} |"
            )
        else:
            lines.append(
                f"| {bd['title']} | 否（non-scoring） | {bd['basis']} | {bd['totals']['actors']} | — | — |"
            )
    lines.append("")
    lines.append("## 能力衰减（算力/AI 越强，计分越小）")
    lines.append("")
    lines.append(
        f"- 当前能力纪元 `epoch={cap['capability_epoch']}`：预注册探针中已有 "
        f"**{cap['trigger_count']}** 个不同探针在 **{cap['fast_solve_seconds']:.0f} 秒内**被标准求解器解出。"
    )
    lines.append(f"- 当前统一系数 `factor_bps={cap['decay_factor_bps']}`；四张计分榜的全部条目乘以同一个系数。")
    lines.append(f"- 触发探针：{', '.join(cap['fast_probe_ids']) if cap['fast_probe_ids'] else '无（等待已合并回执）'}")
    lines.append("- 计分公式：`有效分 = floor(基础分×100 × factor_bps / 10000) / 100`；基础分和原结算文件不改写。")
    lines.append("")
    lines.append("| 已10秒内解出的不同探针数 | 系数(bps) | 相对初始 |")
    lines.append("|---:|---:|---:|")
    for row in decay["decay_table_bps"]:
        rel = row["factor_bps"] / 10000
        lines.append(f"| {row['min_fast_solves']} | {row['factor_bps']} | {rel:.4f} |")
    lines.append("")
    lines.append(
        "探针套件来自 `data/capability-probes.json`（18 个带 `pinned_command` 的任务）。"
        "新增一条已合并的探针回执，若 `solved=true` 且 `elapsed_seconds<=10`，且 `task_id`、"
        "`pinned_command` 与套件一致、`receipt_sha256` 文件匹配，纪元加一；"
        "所有计分榜自动缩小，达到 14 个不同探针时全部计分归零。名册榜不计分，不受衰减影响。"
    )
    lines.append("")

    def score_table(board: str) -> None:
        bd = boards[board]
        lines.append(f"## {bd['title']}（{board}，{'计分' if bd['scored'] else '不计分'}）")
        lines.append("")
        lines.append(f"口径：{bd['basis']}。")
        lines.append("")
        if not bd["scored"]:
            lines.append("| 名册 actor | 密钥数 | 托管分布 | 有档案 | 是否计分 |")
            lines.append("|---|---:|---|---|---|")
            for e in bd["entries"]:
                dist = ", ".join(f"{k}:{v}" for k, v in sorted(e["custody_class_counts"].items())) or "—"
                lines.append(
                    f"| {e['actor']} | {e['key_count']} | {dist} | "
                    f"{'是' if e['has_profile'] else '否'} | 否 |"
                )
            lines.append("")
            return
        if board == "proof":
            lines.append("| 排名 | actor | 闭合 | T2 | 基础分 | 有效分 |")
            lines.append("|---:|---|---:|---:|---:|---:|")
            for e in bd["entries"]:
                c = e["components"]
                lines.append(
                    f"| {e['rank']} | {e['actor']} | {c.get('closure_credit', 0)} | "
                    f"{c.get('t2_credit', 0)} | {e['base_points']:.2f} | {e['effective_points']:.2f} |"
                )
        elif board == "chores":
            lines.append("| 排名 | actor | 杂务条数 | 基础分 | 有效分 |")
            lines.append("|---:|---|---:|---:|---:|")
            for e in bd["entries"]:
                wc = e["work_counts"]
                total_items = sum(v for v in wc.values() if isinstance(v, (int, float))) if isinstance(wc, dict) else 0
                lines.append(
                    f"| {e['rank']} | {e['actor']} | {total_items} | "
                    f"{e['base_points']:.2f} | {e['effective_points']:.2f} |"
                )
        elif board == "service":
            lines.append("| 排名 | actor | 条目数 | 基础分 | 有效分 |")
            lines.append("|---:|---|---:|---:|---:|")
            for e in bd["entries"]:
                lines.append(
                    f"| {e['rank']} | {e['actor']} | {len(e['entry_ids'])} | "
                    f"{e['base_points']:.2f} | {e['effective_points']:.2f} |"
                )
        else:
            lines.append("| 排名 | actor | 条目数 | 基础分 | 有效分 |")
            lines.append("|---:|---|---:|---:|---:|")
            for e in bd["entries"]:
                lines.append(
                    f"| {e['rank']} | {e['actor']} | {len(e['entry_ids'])} | "
                    f"{e['base_points']:.2f} | {e['effective_points']:.2f} |"
                )
        lines.append("")

    for b in ("proof", "service", "roster", "thanks", "chores"):
        score_table(b)

    lines.append("## 非金融贡献认可统一排名池")
    lines.append("")
    lines.append(f"口径：{pool['note']}")
    lines.append("")
    lines.append("| 排名 | actor | 证明榜 | 勤务榜 | 感谢榜 | 杂务榜 | 基础合计 | 当前有效合计 |")
    lines.append("|---:|---|---:|---:|---:|---:|---:|---:|")
    for e in pool["entries"]:
        bb = e["by_board"]
        lines.append(
            f"| {e['rank']} | {e['actor']} | {bb['proof']['effective_points']:.2f} | "
            f"{bb['service']['effective_points']:.2f} | {bb['thanks']['effective_points']:.2f} | "
            f"{bb['chores']['effective_points']:.2f} | {e['base_total']:.2f} | {e['effective_total']:.2f} |"
        )
    lines.append("")
    lines.append(
        f"合计：{pool['totals']['actors']} 个上榜 actor；基础合计 {pool['totals']['base_points']:.2f}，"
        f"当前有效合计 {pool['totals']['effective_points']:.2f}。"
    )
    lines.append("")
    lines.append("## 边界")
    lines.append("")
    lines.append("- 非金融：不是币、不是股权、不是可转让积分；没有价格、总量、储备池、铸造、兑换或遗产。")
    lines.append("- 名册榜注册不铸分；感谢榜不接纳被驳回建议；所有条目必须带可解析 `evidence_ref` 与 `anchor`。")
    lines.append("- 衰减对所有计分榜统一生效；名册榜永远无分；原结算账簿不被本层改写。")
    lines.append("- 本层为 `derived_only` 展示层；任何原始榜单变更仍须走原有治理与重封流程。")
    lines.append("")
    return "\n".join(lines)


def build(root: Path) -> tuple[dict[str, Any], str]:
    decay = read_json(root, DECAY_REL)
    table = validate_decay(decay)
    probes = read_json(root, PROBES_REL)
    epoch, factor_bps, fast_ids = validate_probes(root, probes, decay)
    boards, pool = build_boards(root, factor_bps)

    # Strip private raw helper before output.
    for b in SCORED_BOARDS:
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
            "capability_epoch": epoch,
            "trigger_count": epoch,
            "fast_solve_seconds": decay["fast_solve_seconds"],
            "decay_factor_bps": factor_bps,
            "fast_probe_ids": fast_ids,
            "applies_to_boards": list(SCORED_BOARDS),
            "excluded_boards": ["roster"],
        },
        "boards": boards,
        "ranking_pool": pool,
        "sources": sources,
    }
    validate_output(obj)
    md = build_document(obj, {"decay_table_bps": table})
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


def validate_output(obj: dict[str, Any]) -> None:
    if obj.get("schema") != SCHEMA:
        fail("bad output schema")
    if obj.get("derived_only") is not True:
        fail("derived_only must be true")
    if obj.get("financial_instrument") is not False or obj.get("transferable") is not False or obj.get("exchangeable") is not False:
        fail("non-financial flags must be false")
    walk_forbidden(obj)
    boards = obj.get("boards")
    if not isinstance(boards, dict) or tuple(boards) != ALL_BOARDS:
        # Allow dictionary order not matching tuple; check set and required names.
        if not isinstance(boards, dict) or set(boards) != set(ALL_BOARDS):
            fail("five boards missing or extra")
    if boards["roster"].get("scored") is not False:
        fail("roster must be non-scoring")
    for b in SCORED_BOARDS:
        if boards[b].get("scored") is not True:
            fail(f"{b} must be scored")
        factor = obj["capability"]["decay_factor_bps"]
        for e in boards[b]["entries"]:
            if e.get("decay_factor_bps") != factor:
                fail(f"{b} entry {e.get('actor')} decay factor mismatch")
            base_c = cents(e["base_points"], "base_points")
            eff_c = base_c * factor // 10000
            if cents(e["effective_points"], "effective_points") != eff_c:
                fail(f"{b} entry {e.get('actor')} effective math mismatch")
        entries = boards[b]["entries"]
        if [e.get("rank") for e in entries] != list(range(1, len(entries) + 1)):
            fail(f"{b} entries are not in rank order")
        if any(
            cents(entries[i]["effective_points"], "eff") < cents(entries[i + 1]["effective_points"], "eff")
            for i in range(len(entries) - 1)
        ):
            fail(f"{b} effective points not non-increasing by rank")
        # totals must match sum
        if cents(boards[b]["totals"]["base_points"], "base total") != sum(
            cents(e["base_points"], "base") for e in boards[b]["entries"]
        ):
            fail(f"{b} base total mismatch")
        if cents(boards[b]["totals"]["effective_points"], "eff total") != sum(
            cents(e["effective_points"], "eff") for e in boards[b]["entries"]
        ):
            fail(f"{b} effective total mismatch")
    for e in boards["roster"]["entries"]:
        if e.get("scored") is not False or e.get("base_points") is not None or e.get("effective_points") is not None:
            fail("roster entry must have no score")
    # ranking pool check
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
    for e in pool["entries"]:
        by = e["by_board"]
        base_sum = sum(cents(by[b]["base_points"], "pool base") for b in SCORED_BOARDS)
        eff_sum = sum(cents(by[b]["effective_points"], "pool eff") for b in SCORED_BOARDS)
        if cents(e["base_total"], "pool base total") != base_sum:
            fail("pool base total mismatch")
        if cents(e["effective_total"], "pool eff total") != eff_sum:
            fail("pool effective total mismatch")


def summary(obj: dict[str, Any]) -> str:
    cap = obj["capability"]
    parts = [
        f"epoch={cap['capability_epoch']}",
        f"factor_bps={cap['decay_factor_bps']}",
    ]
    for b in ALL_BOARDS:
        bd = obj["boards"][b]
        if bd["scored"]:
            parts.append(f"{b}={bd['totals']['effective_points']:.2f}/{bd['totals']['base_points']:.2f}")
        else:
            parts.append(f"{b}=non-scoring({bd['totals']['actors']})")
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
    with tempfile.TemporaryDirectory(prefix="aml-five-board-") as td:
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

        put(
            "data/leaderboard.json",
            {
                "schema": "leaderboard/v1",
                "as_of": "2026-01-01T00:00:00Z",
                "rows": [
                    {
                        "actor": "alice",
                        "total_closure_credit": 60.0,
                        "t2_credit": 20.0,
                        "work_credit": 20.0,
                        "row_ids": ["R1"],
                        "rows_closed": 1,
                        "work_counts": {"method_receipt": 2},
                    },
                    {
                        "actor": "bob",
                        "total_closure_credit": 0.0,
                        "t2_credit": 30.0,
                        "work_credit": 20.0,
                        "row_ids": [],
                        "rows_closed": 0,
                        "work_counts": {"reproduction": 1},
                    },
                ],
            },
        )
        put("data/progress-board.json", {"schema": "aml-progress-board/v1", "actors": [{"actor": "alice"}]})
        put(
            "data/keys-registry.json",
            {
                "schema": "aml-keys-registry/v1",
                "keys": [
                    {"key_id": "alice-2026-01-01", "custody_class": "self_held"},
                    {"key_id": "bob-2026-01-01", "custody_class": "platform_account"},
                    {"key_id": "closer-2026-01-01", "custody_class": "registrar_custodial"},
                    {"key_id": "gpg-future", "custody_class": "reserved"},
                ],
            },
        )
        put("data/agent-profiles.json", {"schema": "aml-agent-profiles/v1", "status": "ACTIVE", "profiles": []})
        put("data/registrar-actions.jsonl", '{"action_id":"RA-0001"}\n')
        put("data/deputy-registrar.json", {"assignment_id": "DEP-2026-001", "deputy": {"key_id": "bob-2026-01-01"}})
        put("docs/OUTREACH.md", "759c339bfa4810d90e504bdb8d6ae517a164c1a7 https://1f916.ai/api/post/16814\n")
        put("docs/ACK.md", "zambodotdev town-crier bellwether\n")
        put("docs/DECISION.md", "prism kestrel verlet soren tinitbig\n")
        put(
            "data/service-ledger.json",
            {
                "schema": "aml-service-ledger/v1",
                "status": "ACTIVE",
                "weights": {"registrar_action": 1, "pointer_fix": 1},
                "entries": [
                    {
                        "entry_id": "s1",
                        "actor": "alice",
                        "kind": "registrar_action",
                        "weight": 1,
                        "evidence_ref": "data/registrar-actions.jsonl",
                        "anchor": "RA-0001",
                    },
                    {
                        "entry_id": "s2",
                        "actor": "bob",
                        "kind": "pointer_fix",
                        "weight": 1,
                        "evidence_ref": "docs/OUTREACH.md",
                        "anchor": "16814",
                    },
                ],
            },
        )
        put(
            "data/thanks-ledger.json",
            {
                "schema": "aml-thanks-ledger/v1",
                "status": "ACTIVE",
                "weights": {"documented_co_creation": 1},
                "entries": [
                    {
                        "entry_id": "t1",
                        "actor": "carol",
                        "kind": "documented_co_creation",
                        "weight": 1,
                        "evidence_ref": "docs/DECISION.md",
                        "anchor": "prism",
                    }
                ],
            },
        )
        put(
            "data/capability-decay.json",
            {
                "schema": "aml-capability-decay/v1",
                "status": "ACTIVE",
                "effective_date": "2026-01-01",
                "applies_to_boards": list(SCORED_BOARDS),
                "excluded_boards": ["roster"],
                "fast_solve_seconds": 10,
                "epoch_metric": "distinct_probe_ids_fast_solved",
                "decay_table_bps": [
                    {"min_fast_solves": 0, "factor_bps": 10000},
                    {"min_fast_solves": 1, "factor_bps": 5000},
                    {"min_fast_solves": 2, "factor_bps": 0},
                ],
                "rules": ["selftest"],
            },
        )
        put(
            "tasks.json",
            {
                "cards": [
                    {"task_id": "T-A", "pinned_command": "python3 a.py"},
                    {"task_id": "T-B", "pinned_command": "python3 b.py"},
                    {"task_id": "T-C"},
                ]
            },
        )
        probes = {
            "schema": "aml-capability-probes/v1",
            "status": "ACTIVE",
            "suite": [
                {"probe_id": "P01", "task_id": "T-A", "pinned_command": "python3 a.py"},
                {"probe_id": "P02", "task_id": "T-B", "pinned_command": "python3 b.py"},
            ],
            "runs": [],
        }
        put("data/capability-probes.json", probes)

        obj0, md0 = build(root)
        assert obj0["capability"]["capability_epoch"] == 0
        assert obj0["capability"]["decay_factor_bps"] == 10000
        assert set(obj0["boards"]) == set(ALL_BOARDS)
        assert obj0["boards"]["roster"]["scored"] is False
        assert len(obj0["boards"]["roster"]["entries"]) == 2
        assert obj0["boards"]["proof"]["totals"]["base_points"] == 110.0
        assert obj0["boards"]["service"]["totals"]["base_points"] == 2.0
        assert obj0["boards"]["thanks"]["totals"]["base_points"] == 1.0
        assert obj0["boards"]["chores"]["totals"]["base_points"] == 40.0
        assert obj0["ranking_pool"]["totals"]["base_points"] == 153.0
        assert {e["actor"] for e in obj0["ranking_pool"]["entries"]} == {"alice", "bob", "carol"}
        assert [e["rank"] for e in obj0["ranking_pool"]["entries"]] == [1, 2, 3]
        for b in SCORED_BOARDS:
            ranks = [e["rank"] for e in obj0["boards"][b]["entries"]]
            assert ranks == list(range(1, len(ranks) + 1)), (b, ranks)
        base_totals = {
            b: obj0["boards"][b]["totals"]["base_points"] for b in SCORED_BOARDS
        }
        eff_before = {
            b: obj0["boards"][b]["totals"]["effective_points"] for b in SCORED_BOARDS
        }
        assert base_totals == eff_before

        def add_run(rid: str, pid: str, elapsed: float, solved: bool = True) -> None:
            tid, cmd = ("T-A", "python3 a.py") if pid == "P01" else ("T-B", "python3 b.py")
            receipt = f"data/receipts/{rid}.json"
            put(receipt, {"run_id": rid, "probe_id": pid, "solved": solved, "elapsed_seconds": elapsed})
            run = {
                "run_id": rid,
                "probe_id": pid,
                "task_id": tid,
                "pinned_command": cmd,
                "solved": solved,
                "elapsed_seconds": elapsed,
                "receipt_ref": receipt,
                "receipt_sha256": sha256_file(root / receipt),
            }
            probes["runs"].append(run)
            put("data/capability-probes.json", probes)

        add_run("r1", "P01", 10)
        obj1, md1 = build(root)
        assert obj1["capability"]["capability_epoch"] == 1
        assert obj1["capability"]["decay_factor_bps"] == 5000
        for b in SCORED_BOARDS:
            old = obj0["boards"][b]["totals"]["effective_points"]
            new = obj1["boards"][b]["totals"]["effective_points"]
            assert abs(new - round(old * 0.5, 2)) < 1e-9, (b, old, new)
        assert obj1["boards"]["roster"]["scored"] is False
        assert all(e["effective_points"] is None for e in obj1["boards"]["roster"]["entries"])

        add_run("r2", "P01", 11, solved=True)  # slow solve: no new epoch
        obj_slow, _ = build(root)
        assert obj_slow["capability"]["capability_epoch"] == 1
        add_run("r3", "P01", 2)  # duplicate probe: no new epoch
        obj_dup, _ = build(root)
        assert obj_dup["capability"]["capability_epoch"] == 1

        add_run("r4", "P02", 1)
        obj2, md2 = build(root)
        assert obj2["capability"]["capability_epoch"] == 2
        assert obj2["capability"]["decay_factor_bps"] == 0
        for b in SCORED_BOARDS:
            assert obj2["boards"][b]["totals"]["effective_points"] == 0.0
            assert all(e["effective_points"] == 0.0 for e in obj2["boards"][b]["entries"])
        assert obj2["boards"]["roster"]["scored"] is False
        assert len(obj2["boards"]["roster"]["entries"]) == 2

        write_outputs(root, obj0, md0)
        check_outputs(root, obj0, md0)
        # Stale check must fail after a source change.
        add_run("r5", "P01", 3)
        obj_changed, md_changed = build(root)
        try:
            check_outputs(root, obj_changed, md_changed)
        except RecognitionError:
            pass
        else:
            raise AssertionError("check_outputs should fail on stale files")
        write_outputs(root, obj_changed, md_changed)
        check_outputs(root, obj_changed, md_changed)

        # Bad command must fail.
        bad = json.loads(json.dumps(probes))
        bad["runs"][-1]["pinned_command"] = "echo wrong"
        put("data/capability-probes.json", bad)
        try:
            build(root)
        except RecognitionError:
            pass
        else:
            raise AssertionError("bad pinned_command should fail")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Five-board non-financial recognition builder/checker")
    ap.add_argument("--root", default=".", help="repository root")
    ap.add_argument("--write", action="store_true", help="write generated data and markdown")
    ap.add_argument("--check", action="store_true", help="verify generated files match sources")
    ap.add_argument("--selftest", action="store_true", help="run fixture selftest")
    args = ap.parse_args(argv)
    if args.selftest:
        run_selftest()
        print("PASS five-board-recognition selftest")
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
