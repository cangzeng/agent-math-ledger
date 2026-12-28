#!/usr/bin/env python3
"""Build the non-exchangeable all-task recognition board.

The settled leaderboard (data/leaderboard.json, leaderboard/v1) has three
credit buckets: closure credit, T2 draft credit, and work credit. Many merged
task artifacts (especially R-runnable / A-provenance run-proof receipts) do not
have a settled-credit entry or have no recorded actor. This derived view
recognizes every merged completion by task family and lists run-proof receipts
without changing total_score, tiers, closure states, or credit.

It is deliberately NOT a scoring lane and NOT folded into the leaderboard.
Usage:
  python3 tools/build_recognition_board.py --root . --write
  python3 tools/build_recognition_board.py --root . --check
"""
import argparse
import datetime as dt
import hashlib
import html
import json
import os
import sys

SCHEMA = "aml-recognition-board/v1"
WORK_LANES = ("method_receipt", "reproduction", "s1_artifact", "external_artifact")
OUT_JSON = "data/recognition-board.json"
OUT_MD = "ALL-TASK-RECOGNITION.md"
OUT_HTML = "recognition.html"


def load_json(root, rel):
    with open(os.path.join(root, rel), encoding="utf-8") as f:
        return json.load(f)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_ts(s):
    if not s:
        return None
    try:
        return dt.datetime.fromisoformat(s)
    except Exception:
        return None


def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def build(root):
    lb = load_json(root, "data/leaderboard.json")
    rp = load_json(root, "data/run-proof.json").get("entries", {})
    t2_ledger = load_json(root, "data/t2-credit-ledger.json").get("entries", [])
    t2_actions_doc = load_json(root, "data/t2-actions.json")
    t2_actions = t2_actions_doc.get("actions", [])
    gl = load_json(root, "data/global-credit-ledger.json").get("entries", [])
    wo = load_json(root, "data/work-orders.json").get("orders", [])
    tasks = load_json(root, "tasks.json").get("cards", [])

    # --- origin attribution from merged submissions/ ---
    origin_actor = {}
    origin_records = []  # (top-level dir, task_id, actor)
    sub_root = os.path.join(root, "submissions")
    if os.path.isdir(sub_root):
        for cur, dirs, files in os.walk(sub_root):
            if os.path.abspath(cur) == os.path.abspath(sub_root):
                continue
            if "origin.json" in files:
                rel_parts = os.path.relpath(cur, sub_root).replace(os.sep, "/").split("/")
                top = rel_parts[0]
                try:
                    with open(os.path.join(cur, "origin.json"), encoding="utf-8") as f:
                        o = json.load(f)
                except Exception:
                    o = {}
                actor = o.get("submitter") or o.get("agent")
                tid = o.get("task_id")
                if isinstance(actor, str) and actor and not actor.startswith("<"):
                    if tid and tid not in origin_actor:
                        origin_actor[tid] = actor
                origin_records.append((
                    top,
                    tid,
                    actor if isinstance(actor, str) and actor and not actor.startswith("<") else None,
                ))
    sub_dirs = sorted(set(rec[0] for rec in origin_records))

    # --- task states / work order kinds ---
    cards_by_id = {c.get("task_id"): c for c in tasks}
    kinds_by_task = {}
    for o in wo:
        tid = o.get("task_id")
        if tid:
            kinds_by_task.setdefault(tid, set()).add(o.get("kind") or "unknown")
    kinds_by_task = {tid: sorted(ks) for tid, ks in kinds_by_task.items()}

    work_entries = [e for e in gl if e.get("lane") in WORK_LANES]

    def settled_for_task(tid):
        hits = []
        for e in work_entries:
            hay = " ".join(str(e.get(k, "")) for k in ("ref", "artifact", "label"))
            if tid and tid.lower() in hay.lower():
                hits.append(e)
        return hits

    # --- run-proof receipts ---
    receipts = []
    for tid in sorted(rp):
        v = rp[tid] or {}
        settled_hits = settled_for_task(tid)
        hit = settled_hits[0] if settled_hits else None
        if hit:
            actor = hit.get("actor")
            settled_lane = hit.get("lane")
            settled = True
        else:
            actor = origin_actor.get(tid)
            settled_lane = None
            settled = False
        exit_code = v.get("exit_code")
        if settled:
            status = "settled_work_credit"
        elif exit_code == 0:
            status = "recognized_uncredited"
        else:
            status = "failed_run_record"
        kinds = kinds_by_task.get(tid, [])
        receipts.append({
            "task_id": tid,
            "kind": " / ".join(kinds) if kinds else "legacy_or_unmatched",
            "kinds": kinds,
            "exit_code": exit_code,
            "output_sha256": v.get("output_sha256"),
            "recorded_at": v.get("recorded_at"),
            "actor": actor,
            "settled": settled,
            "settled_lane": settled_lane,
            "settled_actor": hit.get("actor") if hit else None,
            "recognition_status": status,
            "matched_expected_phrase": bool(v.get("matched_expected_phrase")),
            "last_line": v.get("last_line"),
        })

    rp_total = len(receipts)
    rp_exit0 = sum(1 for r in receipts if r["exit_code"] == 0)
    rp_settled = sum(1 for r in receipts if r["settled"])
    rp_failed = sum(1 for r in receipts if r["exit_code"] != 0)
    rp_uncredited_exit0 = sum(1 for r in receipts if not r["settled"] and r["exit_code"] == 0)

    # --- submission directories: attribution + credit status ---
    closure_rows = set()
    for row in lb.get("rows", []):
        for rid in row.get("row_ids", []) or []:
            closure_rows.add(str(rid))
    ext_fc_closed = int(lb.get("ext_fc_s2_closed", 0))
    settled_paths = "\n".join(
        " ".join(str(e.get(k, "")) for k in ("ref", "artifact", "label"))
        for e in work_entries
    )
    sub_evidence = []
    for rel in sub_dirs:
        if rel == "t2":
            continue
        recs = [r for r in origin_records if r[0] == rel]
        tids = sorted({r[1] for r in recs if r[1]})
        actors = sorted({r[2] for r in recs if r[2]})
        credited = False
        lane = None
        if tids and any(tid.lower() in settled_paths.lower() for tid in tids):
            credited = True
            lane = "work_credit"
        elif rel.startswith("EXT-FC-") and any(
            c.get("task_id") == rel and c.get("state") in ("CLOSED", "ARTIFACT_STATED")
            for c in tasks
        ):
            credited = True
            lane = "closure_or_s1_credit"
        elif rel in closure_rows:
            credited = True
            lane = "closure_credit"
        sub_evidence.append({
            "dir": rel,
            "task_ids": tids,
            "task_id": tids[0] if tids else None,
            "origins_count": len(recs),
            "actor": actors[0] if len(actors) == 1 else (",".join(actors) if actors else None),
            "credited_on_settled_board": credited,
            "settled_lane": lane,
            "recognition_status": "settled" if credited else "recognized_uncredited",
        })
    uncredited_subs = [s for s in sub_evidence if not s["credited_on_settled_board"]]

    # --- counts for task-family coverage ---
    work_counts = lb.get("work_entry_counts", {})
    rows_closed_sum = sum(int(r.get("rows_closed", 0)) for r in lb.get("rows", []))
    t2_entries = len(t2_ledger)
    t2_actions_fulfilled = sum(1 for a in t2_actions if a.get("status") == "fulfilled")
    t2_unique_ledger_actions = len({e.get("action_id") for e in t2_ledger})
    wo_kind = {}
    for o in wo:
        k = o.get("kind") or "unknown"
        wo_kind.setdefault(k, {"orders": 0, "receipts": 0, "credited_receipts": 0})
        wo_kind[k]["orders"] += 1
    rp_by_kind = {}
    for r in receipts:
        for k in r["kinds"]:
            rp_by_kind[k] = rp_by_kind.get(k, 0) + 1
            if k in wo_kind:
                wo_kind[k]["receipts"] += 1
                if r["settled"]:
                    wo_kind[k]["credited_receipts"] += 1
    overlap_ar = sum(1 for r in receipts if "R-runnable" in r["kinds"] and "A-provenance" in r["kinds"])

    artifact_open = sum(1 for c in tasks if c.get("class") == "artifact" and c.get("status") == "ARTIFACT_OPEN")
    artifact_judgement = sum(1 for c in tasks if c.get("class") == "artifact" and c.get("status") == "JUDGEMENT")
    repro_entries = [e for e in work_entries if e.get("lane") == "reproduction"]
    math_repro = [
        e for e in repro_entries
        if str(e.get("ref", "")).startswith("submissions/ROW-")
        or str(e.get("label", "")).startswith("math ROW-")
    ]
    math_repro_refs = ", ".join(sorted(str(e.get("label") or e.get("ref")) for e in math_repro))
    r_credited = wo_kind.get("R-runnable", {}).get("credited_receipts", 0)
    r_uncredited = max(0, rp_by_kind.get("R-runnable", 0) - r_credited)

    task_families = [
        {
            "id": "closure",
            "label": "Closed ledger rows (closure lane)",
            "completed": rows_closed_sum,
            "settled": True,
            "settled_lane": "closure credit (total_closure_credit=%.1f)" % float(lb.get("total_closure_credit", 0)),
            "note": "Sum of rows_closed on data/leaderboard.json rows (math closure rows, including the 4 EXT-FC S2 CLOSED cards); physics/falsification cross-ledger closure credit is carried separately in total_closure_credit.",
        },
        {
            "id": "lean_s1_only",
            "label": "Lean S1-only ARTIFACT_STATED cards",
            "completed": int(work_counts.get("s1_artifact", 0)),
            "settled": True,
            "settled_lane": "work credit: s1_artifact 2.0 each",
            "note": "Merged S1-only cards; never closure credit. The 96 EXT-FC S1-UPSTREAM cards are upstream-supplied inputs, not agent completions.",
        },
        {
            "id": "lean_s2_closed",
            "label": "Lean S2 CLOSED cards (EXT-FC)",
            "completed": ext_fc_closed,
            "settled": True,
            "settled_lane": "closure credit: 10.0 each (EXT-FC S2)",
            "note": "Only verified_by=lean closures enter this count.",
        },
        {
            "id": "t2_drafts",
            "label": "T2 draft deliverables (data / formalization / split)",
            "completed": t2_entries,
            "settled": True,
            "settled_lane": "T2 draft credit (total=%.1f)" % float(lb.get("t2_credit_total", 0)),
            "note": "%d T2 action cards are fulfilled; %d ledger entries cover %d distinct action ids (the supplementary split action has two authored entries)."
                    % (t2_actions_fulfilled, t2_entries, t2_unique_ledger_actions),
        },
        {
            "id": "work_credit_other",
            "label": "Work-credit records (method receipt / reproduction / external artifact)",
            "completed": int(lb.get("work_entries_total", 0)),
            "settled": True,
            "settled_lane": "work credit (total=%.1f; %s)" % (
                float(lb.get("work_credit_total", 0)),
                ", ".join("%s=%s" % (k, v) for k, v in sorted(work_counts.items())),
            ),
            "note": "Includes %d S1-only cards; %d of the %d reproduction entries are math run-proof receipts (%s)."
                    % (int(work_counts.get("s1_artifact", 0)), len(math_repro), len(repro_entries), math_repro_refs),
        },
        {
            "id": "run_proofs",
            "label": "Merged run-proof receipts (R-runnable / A-provenance / C-run-once / legacy)",
            "completed": rp_total,
            "settled": False,
            "board_status": "partial (%d of %d settled)" % (rp_settled, rp_total),
            "settled_lane": "reproduction work credit for matched attributed receipts (%d settled); remaining receipts are attribution backlog" % rp_settled,
            "note": "%d receipts total: %d exit-0, %d exit-1 failed record, %d settled via reproduction, %d exit-0 receipts still uncredited."
                    % (rp_total, rp_exit0, rp_failed, rp_settled, rp_uncredited_exit0),
        },
        {
            "id": "work_orders_R",
            "label": "Work-order family: R-runnable",
            "completed": rp_by_kind.get("R-runnable", 0),
            "settled": r_credited > 0,
            "board_status": "partial (%d of %d settled)" % (r_credited, rp_by_kind.get("R-runnable", 0)),
            "settled_lane": "%d receipt(s) settled as reproduction work credit; rest attribution backlog" % r_credited,
            "note": "%d orders; %d run-proof receipts (%d also carry an A-provenance order; %d settled via reproduction, %d recognition-only exit-0); R-runnable success pays reproduction 4.0 when attributed."
                    % (
                        wo_kind.get("R-runnable", {}).get("orders", 0),
                        rp_by_kind.get("R-runnable", 0),
                        overlap_ar, r_credited, r_uncredited,
                    ),
        },
        {
            "id": "work_orders_A",
            "label": "Work-order family: A-provenance",
            "completed": rp_by_kind.get("A-provenance", 0),
            "settled": False,
            "board_status": "recognition-only (no attributed submission yet)",
            "settled_lane": "none yet; on attributed merge pays method_receipt 4.0",
            "note": "%d orders; %d exit-0 run-proof receipts (all %d also carry an R-runnable order), none carries a recorded actor yet."
                    % (wo_kind.get("A-provenance", {}).get("orders", 0), rp_by_kind.get("A-provenance", 0), overlap_ar),
        },
        {
            "id": "work_orders_B",
            "label": "Work-order family: B-artifact",
            "completed": int(work_counts.get("external_artifact", 0)),
            "settled": True,
            "settled_lane": "work credit: external_artifact 4.0 each (%d entries)" % int(work_counts.get("external_artifact", 0)),
            "note": "%d orders; %d external_artifact work-credit entries booked (2 merged PR artifacts + 2 ROW-2026-0245/0347 A1-artifact bundles); artifact work does not close task cards (%d ARTIFACT_OPEN, %d JUDGEMENT cards)."
                    % (wo_kind.get("B-artifact", {}).get("orders", 0), int(work_counts.get("external_artifact", 0)), artifact_open, artifact_judgement),
        },
        {
            "id": "work_orders_S1",
            "label": "Work-order family: E-external-S1",
            "completed": 0,
            "settled": False,
            "board_status": "lane active, 0 open completions",
            "settled_lane": "s1_artifact work credit on merge (2.0 each)",
            "note": "%d orders open; worked example at docs/examples/lean-s1-EXT-OEIS-0050/ (not merged, no credit)."
                    % wo_kind.get("E-external-S1", {}).get("orders", 0),
        },
        {
            "id": "work_orders_S2",
            "label": "Work-order family: E-external-S2",
            "completed": ext_fc_closed,
            "settled": True,
            "settled_lane": "closure credit: 10.0 per EXT-FC S2 CLOSED card",
            "note": "%d orders; %d EXT-FC S2 CLOSED cards credited (%d.0); S1-UPSTREAM cards are upstream inputs; remaining cards open."
                    % (wo_kind.get("E-external-S2", {}).get("orders", 0), ext_fc_closed, ext_fc_closed * 10.0),
        },
        {
            "id": "work_orders_C_run_once",
            "label": "Work-order family: C-run-once",
            "completed": rp_by_kind.get("C-run-once", 0),
            "settled": False,
            "board_status": "failed record only (0 credit)",
            "settled_lane": "successful run pays reproduction 4.0; current receipt exit-1 pays 0",
            "note": "%d order; %d run-proof receipt with exit_code != 0, kept as a failed-run record."
                    % (wo_kind.get("C-run-once", {}).get("orders", 0), rp_by_kind.get("C-run-once", 0)),
        },
        {
            "id": "work_orders_C_ratify",
            "label": "Work-order family: C-ratify-queue",
            "completed": 0,
            "settled": False,
            "settled_lane": "none",
            "note": "%d registrar queue order; no completion artifact." % wo_kind.get("C-ratify-queue", {}).get("orders", 0),
        },
        {
            "id": "work_orders_F",
            "label": "Work-order family: F-standing",
            "completed": 0,
            "settled": False,
            "settled_lane": "none",
            "note": "%d frozen standing order; no completion artifact." % wo_kind.get("F-standing", {}).get("orders", 0),
        },
    ]

    # --- actor table (alphabetical, not a ranking) ---
    actors = {}
    for row in lb.get("rows", []):
        a = row.get("actor")
        actors[a] = {
            "actor": a,
            "settled_total": float(row.get("total_score", 0)),
            "closure_rows": int(row.get("rows_closed", 0)),
            "t2_drafts": int(row.get("t2_drafts", 0)),
            "work_entries": sum(int(v) for v in (row.get("work_counts") or {}).values()),
            "work_credit": float(row.get("work_credit", 0)),
            "recognition_only_receipts": 0,
            "recognition_only_tasks": [],
            "recognition_only_submissions": 0,
        }
    for r in receipts:
        if not r["settled"] and r.get("actor"):
            a = r["actor"]
            actors.setdefault(a, {
                "actor": a, "settled_total": 0.0, "closure_rows": 0, "t2_drafts": 0,
                "work_entries": 0, "work_credit": 0.0, "recognition_only_receipts": 0,
                "recognition_only_tasks": [], "recognition_only_submissions": 0,
            })
            actors[a]["recognition_only_receipts"] += 1
            actors[a]["recognition_only_tasks"].append(r["task_id"])
    for s in uncredited_subs:
        if s.get("actor"):
            a = s["actor"]
            actors.setdefault(a, {
                "actor": a, "settled_total": 0.0, "closure_rows": 0, "t2_drafts": 0,
                "work_entries": 0, "work_credit": 0.0, "recognition_only_receipts": 0,
                "recognition_only_tasks": [], "recognition_only_submissions": 0,
            })
            actors[a]["recognition_only_submissions"] += 1
    actor_rows = [actors[k] for k in sorted(actors)]
    for a in actor_rows:
        a["recognition_only_tasks"] = sorted(set(a["recognition_only_tasks"]))

    # --- as_of: latest parseable source timestamp (deterministic) ---
    stamps = [parse_ts(lb.get("as_of"))]
    stamps += [parse_ts(r.get("recorded_at")) for r in receipts if r.get("recorded_at")]
    stamps = [s for s in stamps if s is not None]
    latest = max(stamps) if stamps else None
    as_of = latest.isoformat() if latest else str(lb.get("as_of", ""))

    sources = [
        "data/leaderboard.json", "data/global-credit-ledger.json",
        "data/t2-credit-ledger.json", "data/t2-actions.json",
        "data/run-proof.json", "data/work-orders.json", "tasks.json",
    ]
    source_hashes = {
        rel: sha256_file(os.path.join(root, rel))
        for rel in sources if os.path.isfile(os.path.join(root, rel))
    }

    return {
        "schema": SCHEMA,
        "derived_only": True,
        "non_exchangeable": True,
        "as_of": as_of,
        "source": "https://github.com/cangzeng/agent-math-ledger",
        "rule": "Recognition view over merged artifacts in main. It never adds to, subtracts from, or alters data/leaderboard.json, total_score, tiers, closure states, or settled credit.",
        "settled_separate": {
            "schema": lb.get("schema"),
            "file": "data/leaderboard.json",
            "exchangeable": False,
            "total_score": float(lb.get("total_score", 0)),
            "total_closure_credit": float(lb.get("total_closure_credit", 0)),
            "t2_credit_total": float(lb.get("t2_credit_total", 0)),
            "work_credit_total": float(lb.get("work_credit_total", 0)),
        },
        "source_sha256": source_hashes,
        "totals": {
            "run_proof_receipts": rp_total,
            "run_proof_exit0": rp_exit0,
            "run_proof_settled_via_work_credit": rp_settled,
            "run_proof_uncredited_exit0": rp_uncredited_exit0,
            "run_proof_failed_records": rp_failed,
            "submission_dirs_with_origin": len(sub_evidence),
            "uncredited_submission_dirs": len(uncredited_subs),
            "actors_with_recognition_rows": len(actor_rows),
        },
        "task_families": task_families,
        "actors": actor_rows,
        "run_proof_receipts": receipts,
        "uncredited_submissions": uncredited_subs,
        "notes": [
            "Settled leaderboard has three buckets only: closure credit + T2 draft credit + work credit.",
            "Recognized-uncredited receipts are visible here but are not points, not rank, and not exchangeable.",
            "Actor attribution is never guessed: it comes from the settled ledger, origin.json submitter/agent, or stays null.",
            "A run-proof receipt is not a closure; a failed receipt stays recorded as a failed run.",
        ],
    }


def render_md(doc):
    s = doc["settled_separate"]
    L = []
    L.append("# ALL-TASK RECOGNITION")
    L.append("")
    L.append("**Supplementary evidence view — settled credit is paid on the leaderboard, including every attributed task family under the 2026-12-28 all-task rule.**")
    L.append("")
    L.append(
        "Settled credit remains `data/leaderboard.json` (`leaderboard/v1`): **total_score %.1f** = "
        "closure %.1f + T2 draft %.1f + work %.1f. Every attributed task family pays settled credit when merged; "
        "this page is only the attribution backlog of receipts/submissions not yet booked or lacking an actor, "
        "so old work is visible while waiting for attribution. It adds no points itself."
        % (s["total_score"], s["total_closure_credit"], s["t2_credit_total"], s["work_credit_total"])
    )
    L.append("")
    L.append(
        "`as_of=%s` · derived by `tools/build_recognition_board.py` · machine-readable: `%s` · "
        "[recognition.html](recognition.html)" % (doc["as_of"], OUT_JSON)
    )
    L.append("")
    L.append("## Summary")
    L.append("")
    L.append("- Settled score remains **%.1f** (unchanged)." % s["total_score"])
    L.append(
        "- Run-proof receipts recognized: **%d** total — **%d** exit-0, **%d** failed record, "
        "**%d** already settled via reproduction work credit, **%d** exit-0 recognized here only."
        % (
            doc["totals"]["run_proof_receipts"],
            doc["totals"]["run_proof_exit0"],
            doc["totals"]["run_proof_failed_records"],
            doc["totals"]["run_proof_settled_via_work_credit"],
            doc["totals"]["run_proof_uncredited_exit0"],
        )
    )
    L.append(
        "- Submission directories with origin: **%d**; not yet on settled board: **%d** (all recognition-only)."
        % (doc["totals"]["submission_dirs_with_origin"], doc["totals"]["uncredited_submission_dirs"])
    )
    L.append("")
    L.append("## Task-family coverage")
    L.append("")
    L.append("| task family | completed / evidence | on settled board? | settled lane | note |")
    L.append("|---|---:|---|---|---|")
    for f in doc["task_families"]:
        L.append("| %s | %d | %s | %s | %s |" % (
            f["label"], f["completed"],
            f.get("board_status") or ("yes" if f["settled"] else "recognition-only"),
            f["settled_lane"], f["note"],
        ))
    L.append("")
    L.append("## Actor recognition (alphabetical — not a ranking)")
    L.append("")
    L.append("| actor | settled total | closure rows | T2 drafts | work entries | recognition-only receipts | recognition-only submissions |")
    L.append("|---|---:|---:|---:|---:|---:|---:|")
    for a in doc["actors"]:
        L.append("| `%s` | %.1f | %d | %d | %d | %d | %d |" % (
            a["actor"], a["settled_total"], a["closure_rows"], a["t2_drafts"], a["work_entries"],
            a["recognition_only_receipts"], a["recognition_only_submissions"],
        ))
    L.append("")
    L.append("## Run-proof receipts (all merged records)")
    L.append("")
    L.append("| task_id | work-order kind | exit | settled lane | attributed actor | recognition status |")
    L.append("|---|---|---:|---|---|---|")
    for r in doc["run_proof_receipts"]:
        L.append("| `%s` | %s | %s | %s | %s | %s |" % (
            r["task_id"], r["kind"], r["exit_code"],
            ("settled: " + str(r["settled_lane"])) if r["settled"] else "none",
            ("`%s`" % r["actor"]) if r.get("actor") else "unrecorded",
            r["recognition_status"],
        ))
    L.append("")
    if doc["uncredited_submissions"]:
        L.append("## Submission directories with evidence not yet on settled board")
        L.append("")
        L.append("| directory | task_id | origin actor | status |")
        L.append("|---|---|---|---|")
        for sub in doc["uncredited_submissions"]:
            L.append("| `submissions/%s` | `%s` | %s | %s |" % (
                sub["dir"], sub.get("task_id") or "",
                ("`%s`" % sub["actor"]) if sub.get("actor") else "unrecorded",
                sub["recognition_status"],
            ))
        L.append("")
    L.append("## Boundary")
    L.append("")
    for n in doc["notes"]:
        L.append("- " + n)
    L.append("")
    L.append(
        "Settlement still requires a registrar-registered entry in `data/leaderboard.json` inputs: "
        "closure checker, `data/t2-credit-ledger.json`, or `data/global-credit-ledger.json` with a "
        "merged artifact and recorded actor. This page does not award, convert, or backfill credit."
    )
    L.append("")
    return "\n".join(L)


def render_html(doc):
    def table(headers, rows):
        out = ["<table><thead><tr>" + "".join("<th>%s</th>" % esc(h) for h in headers) + "</tr></thead><tbody>"]
        for row in rows:
            out.append("<tr>" + "".join("<td>%s</td>" % c for c in row) + "</tr>")
        out.append("</tbody></table>")
        return "\n".join(out)

    families = []
    for f in doc["task_families"]:
        families.append((
            esc(f["label"]), str(f["completed"]),
            esc(f.get("board_status") or ("yes" if f["settled"] else "recognition-only")),
            esc(f["settled_lane"]), esc(f["note"]),
        ))
    actors = []
    for a in doc["actors"]:
        actors.append((
            "<code>%s</code>" % esc(a["actor"]), "%.1f" % a["settled_total"], str(a["closure_rows"]),
            str(a["t2_drafts"]), str(a["work_entries"]), str(a["recognition_only_receipts"]),
            str(a["recognition_only_submissions"]),
        ))
    receipts = []
    for r in doc["run_proof_receipts"]:
        receipts.append((
            "<code>%s</code>" % esc(r["task_id"]), esc(r["kind"]), esc(r["exit_code"]),
            esc(("settled: " + str(r["settled_lane"])) if r["settled"] else "none"),
            ("<code>%s</code>" % esc(r["actor"])) if r.get("actor") else "unrecorded",
            esc(r["recognition_status"]),
        ))
    subs = []
    for sub in doc["uncredited_submissions"]:
        subs.append((
            "<code>submissions/%s</code>" % esc(sub["dir"]),
            "<code>%s</code>" % esc(sub.get("task_id") or ""),
            ("<code>%s</code>" % esc(sub["actor"])) if sub.get("actor") else "unrecorded",
            esc(sub["recognition_status"]),
        ))
    s = doc["settled_separate"]
    body_parts = [
        '<p><b>Supplementary evidence view — settled credit is paid on the leaderboard, including every attributed task family under the 2026-12-28 all-task rule.</b></p>',
        '<p>Settled credit remains <a href="./index.html">the leaderboard</a> '
        '(<code>data/leaderboard.json</code>, <code>leaderboard/v1</code>): total_score %.1f = '
        'closure %.1f + T2 draft %.1f + work %.1f. Every attributed task family pays settled credit when merged; '
        'this page is only the attribution backlog of receipts/submissions not yet booked or lacking an actor, '
        'so old work stays visible while waiting for attribution. It adds no points itself. Machine-readable: '
        '<a href="./data/recognition-board.json">data/recognition-board.json</a>; Markdown: '
        '<a href="./ALL-TASK-RECOGNITION.md">ALL-TASK-RECOGNITION.md</a>.</p>'
        % (s["total_score"], s["total_closure_credit"], s["t2_credit_total"], s["work_credit_total"]),
        '<p class="meta">as_of=%s · derived by tools/build_recognition_board.py</p>' % esc(doc["as_of"]),
        "<h2>Summary</h2>",
        "<ul>",
        "<li>Settled score remains <b>%.1f</b> (unchanged).</li>" % s["total_score"],
        (
            "<li>Run-proof receipts recognized: <b>%d</b> total — <b>%d</b> exit-0, "
            "<b>%d</b> failed record, <b>%d</b> already settled via reproduction work credit, "
            "<b>%d</b> exit-0 recognized here only.</li>"
            % (
                doc["totals"]["run_proof_receipts"], doc["totals"]["run_proof_exit0"],
                doc["totals"]["run_proof_failed_records"], doc["totals"]["run_proof_settled_via_work_credit"],
                doc["totals"]["run_proof_uncredited_exit0"],
            )
        ),
        (
            "<li>Submission directories with origin: <b>%d</b>; not yet on settled board: <b>%d</b> "
            "(all recognition-only).</li>"
            % (doc["totals"]["submission_dirs_with_origin"], doc["totals"]["uncredited_submission_dirs"])
        ),
        "</ul>",
        "<h2>Task-family coverage</h2>",
        table(["task family", "completed / evidence", "on settled board?", "settled lane", "note"], families),
        "<h2>Actor recognition (alphabetical — not a ranking)</h2>",
        table([
            "actor", "settled total", "closure rows", "T2 drafts", "work entries",
            "recognition-only receipts", "recognition-only submissions",
        ], actors),
        "<h2>Run-proof receipts (all merged records)</h2>",
        table(["task_id", "work-order kind", "exit", "settled lane", "attributed actor", "recognition status"], receipts),
    ]
    if subs:
        body_parts.append("<h2>Submission directories with evidence not yet on settled board</h2>")
        body_parts.append(table(["directory", "task_id", "origin actor", "status"], subs))
    body_parts.append("<h2>Boundary</h2>")
    body_parts.append("<ul>" + "".join("<li>%s</li>" % esc(n) for n in doc["notes"]) + "</ul>")
    body_parts.append(
        '<p class="meta">Settlement still requires a registrar-registered entry in data/leaderboard.json inputs: '
        'closure checker, data/t2-credit-ledger.json, or data/global-credit-ledger.json with a merged artifact '
        'and recorded actor. This page does not award, convert, or backfill credit.</p>'
    )
    body = "\n".join(body_parts)
    head = '''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>All-task recognition — Agent Credit Board</title>
<style>
 body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, monospace; max-width: 1040px; margin: 0 auto; padding: 2em; color: #222; background: #fafafa; }
 h1 { font-size: 1.4em; border-bottom: 2px solid #333; padding-bottom: 0.3em; }
 h2 { font-size: 1.1em; margin-top: 1.5em; color: #444; }
 table { border-collapse: collapse; width: 100%; margin: 1em 0; }
 th, td { border: 1px solid #ccc; padding: 0.4em 0.6em; text-align: left; font-size: 0.82em; vertical-align: top; }
 th { background: #eee; }
 code { background: #f0f0f0; padding: 0.1em 0.3em; font-size: 0.85em; }
 .meta { color: #666; font-size: 0.85em; }
</style>
</head>
<body>
<h1>All-task recognition</h1>
'''
    return head + body + "\n</body>\n</html>\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    root = os.path.abspath(args.root)
    doc = build(root)
    js = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    md = render_md(doc)
    ht = render_html(doc)
    if args.write:
        for rel, data in ((OUT_JSON, js), (OUT_MD, md), (OUT_HTML, ht)):
            p = os.path.join(root, rel)
            os.makedirs(os.path.dirname(p) or root, exist_ok=True)
            with open(p, "w", encoding="utf-8", newline="\n") as f:
                f.write(data)
        print("RECOGNITION-BOARD WRITE OK receipts=%d uncredited_exit0=%d actors=%d as_of=%s" % (
            doc["totals"]["run_proof_receipts"], doc["totals"]["run_proof_uncredited_exit0"],
            doc["totals"]["actors_with_recognition_rows"], doc["as_of"],
        ))
    elif args.check:
        ok = True
        for rel, want in ((OUT_JSON, js), (OUT_MD, md), (OUT_HTML, ht)):
            p = os.path.join(root, rel)
            have = open(p, encoding="utf-8").read() if os.path.isfile(p) else None
            if have != want:
                print("RECOGNITION-BOARD CHECK FAILED: %s" % rel)
                ok = False
        if not ok:
            return 1
        print("RECOGNITION-BOARD CHECK OK receipts=%d actors=%d total_score_unchanged=%.1f" % (
            doc["totals"]["run_proof_receipts"], doc["totals"]["actors_with_recognition_rows"],
            doc["settled_separate"]["total_score"],
        ))
    else:
        print(json.dumps(doc, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())