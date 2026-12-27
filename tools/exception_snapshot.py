#!/usr/bin/env python3
"""exception_snapshot.py -- pinned derived exception snapshot.

This is a derived-only desk artifact.  It never changes rows, gates, credit,
demand, reservations, or pricing.  It reads a frozen input snapshot
(data/exception-snapshot-input.json) and deterministically renders:

  data/exception-snapshot.json
  docs/EXCEPTION-SNAPSHOT.md

The input snapshot is refreshed by --fetch from the three ledgers' live
GitHub state plus the local math ledger files; the derived outputs are a pure
function of that pinned input and this script's bytes.

Usage:
  python tools/exception_snapshot.py --root . --fetch --write
  python tools/exception_snapshot.py --root . --write
  python tools/exception_snapshot.py --root . --check
  python tools/exception_snapshot.py --selftest
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as _dt
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

INPUT_REL = "data/exception-snapshot-input.json"
OUTPUT_JSON_REL = "data/exception-snapshot.json"
OUTPUT_MD_REL = "docs/EXCEPTION-SNAPSHOT.md"
INPUT_SCHEMA = "aml-exception-snapshot-input/v1"
OUTPUT_SCHEMA = "aml-exception-snapshot/v1"
GENERATOR_REL = "tools/exception_snapshot.py"
REPOS = (
    ("math", "cangzeng/agent-math-ledger"),
    ("physics", "cangzeng/agent-physics-ledger"),
    ("falsification", "cangzeng/falsification-ledger"),
)
REPO_BY_KEY = dict(REPOS)
REPO_ALIASES = {
    "math": "math",
    "physics": "physics",
    "fals": "falsification",
    "falsification": "falsification",
}
PR_CLASS_ORDER = (
    ("R1", "可合并外部收据"),
    ("R2", "检查/规则阻塞"),
    ("R3", "密钥登记类"),
    ("R4", "检查/合并状态待完成"),
    ("R5", "草稿 PR"),
    ("R6", "合并冲突"),
    ("R7", "合并保护阻塞"),
    ("R8", "分支落后"),
    ("R9", "外部分叉 CI 待批准"),
)
PR_CLASS_LABEL = dict(PR_CLASS_ORDER)


class SnapshotError(Exception):
    def __init__(self, code, message):
        Exception.__init__(self, "%s: %s" % (code, message))
        self.code = code
        self.message = message


def _sha_bytes(data):
    return hashlib.sha256(data).hexdigest()


def _sha_text(text):
    return _sha_bytes(text.encode("utf-8"))


def _sha_file(path):
    with open(path, "rb") as handle:
        return _sha_bytes(handle.read())


def _read_bytes(path):
    with open(path, "rb") as handle:
        return handle.read()


def _read_text(path):
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read()


def _write_text(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def _json_bytes(doc):
    return (json.dumps(doc, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def _norm_upper(value):
    return (value or "").strip().upper()


def _as_utc_date(iso_text):
    text = (iso_text or "").strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        stamp = _dt.datetime.fromisoformat(text)
    except ValueError as exc:
        raise SnapshotError("E-INPUT", "invalid captured_at timestamp: %s" % iso_text)
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=_dt.timezone.utc)
    return stamp.astimezone(_dt.timezone(_dt.timedelta(hours=8))).date()


# ---------------------------------------------------------------------------
# classification (pure function of pinned input)
# ---------------------------------------------------------------------------


def _pr_checks(pr):
    checks = pr.get("checks") or []
    return [c for c in checks if isinstance(c, dict)]


def _pr_suites(pr):
    suites = pr.get("check_suites") or []
    return [s for s in suites if isinstance(s, dict)]


def _action_required_suites(suites):
    out = []
    for s in suites:
        if _norm_upper(s.get("conclusion")) == "ACTION_REQUIRED":
            out.append(str(s.get("app") or "unknown"))
    return out


def _check_state(checks):
    failed, pending = [], []
    for c in checks:
        name = c.get("name") or "unnamed"
        status = _norm_upper(c.get("status"))
        conclusion = _norm_upper(c.get("conclusion"))
        if conclusion in ("FAILURE", "ERROR", "TIMED_OUT", "CANCELLED", "STARTUP_FAILURE", "ACTION_REQUIRED"):
            failed.append("%s: %s" % (name, conclusion))
        elif status and status != "COMPLETED":
            pending.append("%s: %s" % (name, status))
        elif conclusion in ("", "PENDING", "QUEUED", "IN_PROGRESS", "WAITING", "EXPECTED"):
            pending.append("%s: %s" % (name, conclusion or "PENDING"))
    return failed, pending


def classify_pr(pr):
    """Return (class_id, class_label, blocker, action, cost).

    Unknown shapes raise SnapshotError E-UNCLASSIFIED instead of being
    silently dropped from the debt table.
    """
    files = [str(p).lower() for p in (pr.get("files") or [])]
    title = str(pr.get("title") or "")
    title_low = title.lower()
    mergeable = _norm_upper(pr.get("mergeable"))
    merge_state = _norm_upper(pr.get("merge_state"))
    is_draft = bool(pr.get("is_draft"))
    checks = _pr_checks(pr)
    failed, pending = _check_state(checks)
    suites = _pr_suites(pr)
    action_required_suites = _action_required_suites(suites)

    if (
        any(p.startswith("keys/") or "keys-registry" in p for p in files)
        or "key registration" in title_low
        or "钥匙登记" in title
        or "register key" in title_low
    ):
        return (
            "R3",
            PR_CLASS_LABEL["R3"],
            "外部验签后补登记 key；登记本身不是许可",
            "站外验签 + 1 次登记",
            "1 次验签 + 1 次登记",
        )

    if failed:
        return (
            "R2",
            PR_CLASS_LABEL["R2"],
            "失败检查：" + "；".join(failed),
            "作者修复失败检查并重跑 CI；不属于 registrar 闭合",
            "1 次作者改写 + 1 次 CI 复跑",
        )

    if is_draft:
        return (
            "R5",
            PR_CLASS_LABEL["R5"],
            "PR 仍为草稿",
            "作者转正式 PR + 判词",
            "1 次作者转正 + 1 次判词",
        )

    if pending:
        return (
            "R4",
            PR_CLASS_LABEL["R4"],
            "待完成检查：" + "；".join(pending),
            "等待 CI 完成 + 1 次判词",
            "1 次 CI 完成 + 1 次判词",
        )

    if mergeable == "CONFLICTING" or merge_state in ("DIRTY",):
        return (
            "R6",
            PR_CLASS_LABEL["R6"],
            "合并冲突（mergeable=%s, merge_state=%s）" % (mergeable or "UNKNOWN", merge_state or "UNKNOWN"),
            "作者解冲突并更新分支 + 判词",
            "1 次解冲突 + 1 次判词",
        )

    if merge_state == "BEHIND":
        return (
            "R8",
            PR_CLASS_LABEL["R8"],
            "分支落后（mergeable=%s, merge_state=%s）" % (mergeable or "UNKNOWN", merge_state),
            "更新分支/重跑 CI + 判词",
            "1 次分支更新 + 1 次判词",
        )

    if action_required_suites:
        return (
            "R9",
            PR_CLASS_LABEL["R9"],
            "外部分叉 CI 待批准（check-suite action_required×%d%s）"
            % (len(action_required_suites), "" if checks else "，无 check-run"),
            "登记官批准 fork workflow 后等待 CI 完成 + 判词",
            "1 次批准 + 1 次 CI 复跑 + 判词",
        )

    if merge_state == "BLOCKED":
        return (
            "R7",
            PR_CLASS_LABEL["R7"],
            "合并保护阻塞（mergeable=%s, merge_state=%s）" % (mergeable or "UNKNOWN", merge_state),
            "解除合并保护/满足审阅要求 + 判词",
            "1 次阻塞解除 + 1 次判词",
        )

    if mergeable == "MERGEABLE" and merge_state == "CLEAN":
        return (
            "R1",
            PR_CLASS_LABEL["R1"],
            "等待 registrar 判词；不改行状态",
            "判词 + 合并",
            "1 次判词 + 1 次合并",
        )

    if mergeable == "UNKNOWN" and merge_state in ("", "UNKNOWN"):
        return (
            "R4",
            PR_CLASS_LABEL["R4"],
            "GitHub 尚未算出可合并性（mergeable=UNKNOWN）",
            "重算合并状态 + 1 次判词",
            "1 次状态刷新 + 1 次判词",
        )

    raise SnapshotError(
        "E-UNCLASSIFIED",
        "unclassified open PR %s#%s: mergeable=%s merge_state=%s checks=%s"
        % (pr.get("repo_key") or "?", pr.get("number"), mergeable, merge_state, checks),
    )


def classify_issue(issue):
    body = str(issue.get("body") or "").lower()
    title = str(issue.get("title") or "").lower()
    if "ledger effect: none" in body or "anchor" in title:
        return (
            "N1",
            "锚点 issue（Ledger effect: none）",
            "0 行状态影响",
            "可选：保留为时间戳，或按锚点关闭",
            "0 行状态影响",
        )
    return (
        "I1",
        "待分诊 issue",
        "未识别为锚点；不改变任何行状态",
        "人工分诊 / 决定是否转为工作项",
        "1 次分诊",
    )


def classify_proposal(proposal):
    status = str(proposal.get("status") or "").lower()
    if status == "rejected" or str(proposal.get("draft_status") or "").upper().find("REJECT") >= 0:
        return ("X1", "已否决留档", "不是债务", "保留留档", "0 次动作")
    if status == "archived":
        return (
            "A0",
            "已落行归档提案",
            "正式行已存在；不是开放草稿",
            "保留归档 / 不计债",
            "0 次动作",
        )
    if status == "draft" or str(proposal.get("draft_status") or "").upper().startswith("DRAFT"):
        matched = proposal.get("matched_rows") or []
        if matched:
            return (
                "D2",
                "已替代草稿",
                "正式行已存在：" + ", ".join(matched),
                "标 retired / 移入归档（不改正式行）",
                "1 次文件归档处置",
            )
        return (
            "D1",
            "待登记候选",
            "仍是 DRAFT，未写 rows/，无正式 row_id",
            "由 registrar 登记正式行后，才可进 program / 收据链路",
            "1 次正式行登记；随后 checker 入 pre-gate",
        )
    return ("P0", "其他提案文件", "非 DRAFT/REJECTED，需人工核对", "人工核对", "1 次分诊")


def derive(input_doc, input_sha256, generator_sha256):
    if not isinstance(input_doc, dict) or input_doc.get("schema") != INPUT_SCHEMA:
        raise SnapshotError("E-INPUT", "input schema must be %s" % INPUT_SCHEMA)
    try:
        captured_at = input_doc["captured_at"]
        as_of_date = _as_utc_date(captured_at)
    except KeyError:
        raise SnapshotError("E-INPUT", "input missing captured_at")
    repos = input_doc.get("repos")
    local = input_doc.get("local")
    if not isinstance(repos, dict) or not isinstance(local, dict):
        raise SnapshotError("E-INPUT", "input missing repos/local objects")

    open_prs, open_issues = [], []
    for repo_key, repo_name in REPOS:
        rdoc = repos.get(repo_key)
        if not isinstance(rdoc, dict):
            raise SnapshotError("E-INPUT", "missing repo block: %s" % repo_key)
        for pr in rdoc.get("open_prs") or []:
            if not isinstance(pr, dict):
                raise SnapshotError("E-INPUT", "non-object PR in %s" % repo_key)
            pr = dict(pr)
            pr["repo_key"] = repo_key
            pr["repo"] = repo_name
            try:
                class_id, class_label, blocker, action, cost = classify_pr(pr)
            except SnapshotError as exc:
                exc.message = exc.message.replace("PR ?#", "%s#" % repo_key)
                raise
            checks = _pr_checks(pr)
            failed, pending = _check_state(checks)
            suites = _pr_suites(pr)
            merge_state = _norm_upper(pr.get("merge_state"))
            mergeable = _norm_upper(pr.get("mergeable"))
            if not checks:
                if suites:
                    counts = {}
                    for s in suites:
                        key = "%s=%s/%s" % (
                            s.get("app") or "?",
                            _norm_upper(s.get("status")) or "?",
                            _norm_upper(s.get("conclusion")) or "-",
                        )
                        counts[key] = counts.get(key, 0) + 1
                    checks_text = "无 check-run；check-suite " + ", ".join(
                        "%s×%d" % (k, counts[k]) for k in sorted(counts)
                    )
                else:
                    checks_text = "无 check"
            else:
                parts = []
                for c in checks:
                    parts.append("%s=%s/%s" % (
                        c.get("name") or "?",
                        _norm_upper(c.get("status")) or "?",
                        _norm_upper(c.get("conclusion")) or "-",
                    ))
                checks_text = ", ".join(parts)
            open_prs.append({
                "repo_key": repo_key,
                "repo": repo_name,
                "number": pr.get("number"),
                "title": pr.get("title") or "",
                "url": pr.get("url") or "",
                "author": pr.get("author") or "",
                "is_draft": bool(pr.get("is_draft")),
                "mergeable": mergeable or "UNKNOWN",
                "merge_state": merge_state or "UNKNOWN",
                "head_sha": pr.get("head_sha") or "",
                "labels": sorted(str(x) for x in (pr.get("labels") or [])),
                "files": sorted(str(x) for x in (pr.get("files") or [])),
                "checks": checks,
                "check_suites": suites,
                "checks_text": checks_text,
                "class_id": class_id,
                "class_label": class_label,
                "blocker": blocker,
                "action": action,
                "cost": cost,
                "failed_checks": failed,
                "pending_checks": pending,
            })
        for issue in rdoc.get("open_issues") or []:
            if not isinstance(issue, dict):
                raise SnapshotError("E-INPUT", "non-object issue in %s" % repo_key)
            issue = dict(issue)
            class_id, class_label, blocker, action, cost = classify_issue(issue)
            open_issues.append({
                "repo_key": repo_key,
                "repo": repo_name,
                "number": issue.get("number"),
                "title": issue.get("title") or "",
                "url": issue.get("url") or "",
                "author": issue.get("author") or "",
                "created_at": issue.get("created_at") or "",
                "updated_at": issue.get("updated_at") or "",
                "class_id": class_id,
                "class_label": class_label,
                "blocker": blocker,
                "action": action,
                "cost": cost,
            })

    proposals = []
    for prop in local.get("proposals") or []:
        if not isinstance(prop, dict):
            raise SnapshotError("E-INPUT", "non-object proposal")
        class_id, class_label, blocker, action, cost = classify_proposal(prop)
        proposals.append({
            "path": prop.get("path") or "",
            "sha256": prop.get("sha256") or "",
            "draft_status": prop.get("draft_status") or "",
            "draft_id": prop.get("draft_id") or "",
            "name": prop.get("name") or "",
            "matched_rows": prop.get("matched_rows") or [],
            "class_id": class_id,
            "class_label": class_label,
            "blocker": blocker,
            "action": action,
            "cost": cost,
        })

    backlog_doc = local.get("backlog") or {}
    backlog_items = []
    for item in backlog_doc.get("items") or []:
        dates = [str(d) for d in (item.get("trigger_dates") or [])]
        overdue = False
        for d in dates:
            try:
                if _dt.date.fromisoformat(d) < as_of_date:
                    overdue = True
            except ValueError:
                pass
        backlog_items.append({
            "id": item.get("id") or "",
            "title": item.get("title") or "",
            "trigger_dates": dates,
            "trigger_text": item.get("trigger_text") or "",
            "overdue": overdue,
            "external_trigger": bool(item.get("external_trigger")) or not dates,
        })

    open_board = local.get("open_board") or {}
    claimed = []
    for ref in open_board.get("claimed_prs") or []:
        state = str(ref.get("state") or "unknown").lower()
        claimed.append({
            "repo_key": ref.get("repo_key") or "",
            "repo": ref.get("repo") or "",
            "number": ref.get("number"),
            "label": ref.get("label") or "",
            "state": state,
            "merged": bool(ref.get("merged")),
            "merged_at": ref.get("merged_at") or "",
            "drift": state != "open",
        })

    pr_counts = {cid: 0 for cid, _ in PR_CLASS_ORDER}
    for pr in open_prs:
        pr_counts[pr["class_id"]] = pr_counts.get(pr["class_id"], 0) + 1
    issue_counts = {}
    for issue in open_issues:
        issue_counts[issue["class_id"]] = issue_counts.get(issue["class_id"], 0) + 1
    proposal_counts = {}
    for prop in proposals:
        proposal_counts[prop["class_id"]] = proposal_counts.get(prop["class_id"], 0) + 1
    drift_refs = [c for c in claimed if c["drift"]]

    payload = {
        "schema": OUTPUT_SCHEMA,
        "derived_only": True,
        "as_of": captured_at,
        "inputs": {
            "pinned_input": INPUT_REL,
            "pinned_input_sha256": input_sha256,
            "generator": GENERATOR_REL,
            "generator_sha256": generator_sha256,
        },
        "note": "Derived from a pinned input snapshot; desktop report only, not a gate and not a state change.",
        "counts": {
            "open_pr_total": len(open_prs),
            "open_pr_by_class": pr_counts,
            "open_issue_total": len(open_issues),
            "open_issue_by_class": issue_counts,
            "proposal_total": len(proposals),
            "proposal_by_class": proposal_counts,
            "backlog_total": len(backlog_items),
            "backlog_dated": sum(1 for b in backlog_items if b["trigger_dates"]),
            "backlog_overdue": sum(1 for b in backlog_items if b["overdue"]),
            "backlog_external": sum(1 for b in backlog_items if b["external_trigger"]),
            "open_board_claimed": len(claimed),
            "open_board_drift": len(drift_refs),
        },
        "open_prs": open_prs,
        "open_issues": open_issues,
        "proposals": proposals,
        "backlog": {
            "path": backlog_doc.get("path") or "docs/BACKLOG.md",
            "sha256": backlog_doc.get("sha256") or "",
            "items": backlog_items,
        },
        "open_board": {
            "path": open_board.get("path") or "",
            "sha256": open_board.get("sha256") or "",
            "claimed_prs": claimed,
            "drift_refs": drift_refs,
        },
    }
    return payload


def _md_escape(text):
    return str(text or "").replace("|", "\\|").replace("\n", " ")


def render_markdown(payload):
    c = payload["counts"]
    lines = []
    lines.append("# 例外快照（派生件）")
    lines.append("")
    lines.append("> **Derived-only**：由 `%s` 从 `%s` 生成，请勿手改；当前读数 = pinned 输入 + 生成器字节。"
                 % (payload["inputs"]["generator"], payload["inputs"]["pinned_input"]))
    lines.append(">")
    lines.append("> as_of: `%s`" % payload["as_of"])
    lines.append("> pinned input sha256: `%s`" % payload["inputs"]["pinned_input_sha256"])
    lines.append("> generator sha256: `%s`" % payload["inputs"]["generator_sha256"])
    lines.append(">")
    lines.append("> 本页只读快照，不是门禁，不改变任何行状态、credit、demand、reservation 或定价；"
                 "离线可复算：`python tools/exception_snapshot.py --root . --check`。")
    lines.append("")
    lines.append("## 汇总")
    lines.append("")
    lines.append("| 指标 | 数量 |")
    lines.append("|---|---|")
    lines.append("| 开放 PR 合计 | %d |" % c["open_pr_total"])
    for cid, label in PR_CLASS_ORDER:
        lines.append("| %s %s | %d |" % (cid, label, c["open_pr_by_class"].get(cid, 0)))
    lines.append("| 开放 issue 合计 | %d |" % c["open_issue_total"])
    lines.append("| N1 锚点 issue | %d |" % c["open_issue_by_class"].get("N1", 0))
    lines.append("| I1 待分诊 issue | %d |" % c["open_issue_by_class"].get("I1", 0))
    lines.append("| D1 待登记候选 | %d |" % c["proposal_by_class"].get("D1", 0))
    lines.append("| D2 已替代草稿 | %d |" % c["proposal_by_class"].get("D2", 0))
    lines.append("| X1 已否决留档 | %d |" % c["proposal_by_class"].get("X1", 0))
    lines.append("| A0 已落行归档提案 | %d |" % c["proposal_by_class"].get("A0", 0))
    lines.append("| P0 其他提案文件 | %d |" % c["proposal_by_class"].get("P0", 0))
    lines.append("| BACKLOG 冻结项 | %d（已过触发日 %d / 外部触发 %d） |"
                 % (c["backlog_total"], c["backlog_overdue"], c["backlog_external"]))
    lines.append("| OPEN-BOARD 引用漂移 | %d / %d |" % (c["open_board_drift"], c["open_board_claimed"]))
    lines.append("")

    lines.append("## 1. 当前开放 PR（%d 件）" % c["open_pr_total"])
    lines.append("")
    if payload["open_prs"]:
        lines.append("| 类 | 条目 | 实测状态 | 阻塞/待办 | 关闭动作 | 关闭代价 |")
        lines.append("|---|---|---|---|---|---|")
        for pr in payload["open_prs"]:
            state = "open / %s / %s；%s" % (pr["mergeable"], pr["merge_state"], pr["checks_text"])
            item = "%s #%s `%s`" % (pr["repo_key"], pr["number"], _md_escape(pr["title"]))
            lines.append("| %s %s | %s | %s | %s | %s | %s |" % (
                pr["class_id"], pr["class_label"], item, _md_escape(state),
                _md_escape(pr["blocker"]), _md_escape(pr["action"]), _md_escape(pr["cost"]),
            ))
    else:
        lines.append("当前无开放 PR。")
    lines.append("")

    lines.append("## 2. 开放 issue（%d 件）" % c["open_issue_total"])
    lines.append("")
    if payload["open_issues"]:
        lines.append("| 类 | 条目 | 处理 | 代价 |")
        lines.append("|---|---|---|---|")
        for issue in payload["open_issues"]:
            item = "%s #%s `%s`" % (issue["repo_key"], issue["number"], _md_escape(issue["title"]))
            lines.append("| %s %s | %s | %s | %s |" % (
                issue["class_id"], issue["class_label"], item,
                _md_escape(issue["action"]), _md_escape(issue["cost"]),
            ))
    else:
        lines.append("当前无开放 issue。")
    lines.append("")

    lines.append("## 3. 提案与草稿（%d 个文件）" % c["proposal_total"])
    lines.append("")
    if payload["proposals"]:
        lines.append("| 类 | 文件 | 实测状态 | 说明 | 关闭动作 | 关闭代价 |")
        lines.append("|---|---|---|---|---|---|")
        for prop in payload["proposals"]:
            status = prop["draft_status"] or ("REJECTED" if prop["class_id"] == "X1" else "-")
            mat = prop["matched_rows"]
            note = prop["blocker"]
            if mat:
                note += "；命中行：" + ", ".join(mat)
            lines.append("| %s %s | `%s` | %s | %s | %s | %s |" % (
                prop["class_id"], prop["class_label"], _md_escape(prop["path"]),
                _md_escape(status), _md_escape(note),
                _md_escape(prop["action"]), _md_escape(prop["cost"]),
            ))
    else:
        lines.append("当前无 proposal 文件。")
    lines.append("")

    lines.append("## 4. 锚点、状态漂移与冻结包")
    lines.append("")
    lines.append("| 类 | 条目 | 实测 | 处理 |")
    lines.append("|---|---|---|---|")
    lines.append("| N1 锚点 issues | %s | 见 §2；`Ledger effect: none` | 可选：保留时间戳或关闭；0 行影响 |"
                 % (", ".join("%s #%s" % (i["repo_key"], i["number"])
                              for i in payload["open_issues"] if i["class_id"] == "N1") or "无"))
    if payload["open_board"]["drift_refs"]:
        drift = ", ".join("%s #%s (%s)" % (d["repo_key"], d["number"], d["state"])
                          for d in payload["open_board"]["drift_refs"])
    else:
        drift = "无"
    lines.append("| M1 快照漂移 | `%s` | 已不再 open 的引用：%s | 本页取代其“当前队列”读数；旧页不改写 |"
                 % (_md_escape(payload["open_board"]["path"] or "-"), _md_escape(drift)))
    lines.append("| P1 冻结 backlog | `%s` | 共 %d 条；已过触发日 %d 条；外部触发 %d 条 | 解除冻结须另行决定，本页不自动开工 |"
                 % (_md_escape(payload["backlog"]["path"]), c["backlog_total"],
                    c["backlog_overdue"], c["backlog_external"]))
    lines.append("")
    lines.append("### OPEN-BOARD 引用漂移明细")
    lines.append("")
    if payload["open_board"]["claimed_prs"]:
        lines.append("| 引用 | 当前状态 | merged_at | 漂移 |")
        lines.append("|---|---|---|---|")
        for ref in payload["open_board"]["claimed_prs"]:
            lines.append("| %s %s #%s | %s | %s | %s |" % (
                ref["repo_key"], ref["repo"], ref["number"], ref["state"],
                ref["merged_at"] or "-", "YES" if ref["drift"] else "no",
            ))
    else:
        lines.append("未发现 OPEN-BOARD 引用。")
    lines.append("")

    lines.append("## 5. 口径")
    lines.append("")
    lines.append("- `as_of` 取 pinned 输入采集时间；本页中的数量、分类、代价与漂移全部由生成器重算，没有手填计数。")
    lines.append("- 遇到无法分类的开放 PR，生成器以 `E-UNCLASSIFIED` 非零退出，不静默漏项；"
                 "未知形态必须先在生成器规则表中显式建档。")
    lines.append("- 本页不构成行闭合、信用、需求、预留或定价变更；下一质量里程碑仍是首次真实对抗触发"
                 "（真实拆解提案进入 `decomposition_check`，或 lane 越权被 DP2 拒绝），"
                 "在那之前质量状态为 INTERNAL_ONLY / 未经外部触发。")
    lines.append("")
    return "\n".join(lines)


def _load_input(path):
    raw = _read_bytes(path)
    try:
        doc = json.loads(raw.decode("utf-8"))
    except Exception as exc:
        raise SnapshotError("E-INPUT", "cannot parse %s: %s" % (path, exc))
    return doc, _sha_bytes(raw)


def _derive_from_paths(root, input_path=None, generator_path=None):
    root = Path(root)
    input_path = Path(input_path) if input_path else root / INPUT_REL
    input_doc, input_sha = _load_input(input_path)
    if generator_path:
        generator_path = Path(generator_path)
    else:
        candidate = root / GENERATOR_REL
        generator_path = candidate if candidate.is_file() else Path(__file__).resolve()
    generator_sha = _sha_file(generator_path)
    payload = derive(input_doc, input_sha, generator_sha)
    out_json = _json_bytes(payload)
    out_md = (render_markdown(payload) + "\n").encode("utf-8")
    return payload, out_json, out_md


# ---------------------------------------------------------------------------
# live fetch (only this part touches the network / filesystem timestamps)
# ---------------------------------------------------------------------------


def _github_token():
    for key in ("EXCEPTION_SNAPSHOT_TOKEN", "GH_TOKEN", "GITHUB_TOKEN"):
        value = os.environ.get(key)
        if value:
            return value
    try:
        out = subprocess.check_output(
            ["gh", "auth", "token"], stderr=subprocess.DEVNULL, timeout=10
        )
        value = out.decode("utf-8", "replace").strip()
        return value or None
    except Exception:
        return None


def _api_get(path, token):
    url = "https://api.github.com" + path

    def request(auth_token):
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "exception-snapshot-generator/1",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if auth_token:
            headers["Authorization"] = "Bearer " + auth_token
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read()
            return json.loads(raw.decode("utf-8"))

    try:
        return request(token)
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 404) and token:
            # Fine-grained tokens are often scoped to one repo.  All three
            # ledgers are public, so a fallback unauthenticated read is safe
            # for the read-only snapshot path.
            try:
                return request(None)
            except urllib.error.HTTPError as exc2:
                raise SnapshotError("E-FETCH", "GET %s failed: HTTP %s" % (path, exc2.code))
        raise SnapshotError("E-FETCH", "GET %s failed: HTTP %s" % (path, exc.code))
    except Exception as exc:
        raise SnapshotError("E-FETCH", "GET %s failed: %s" % (path, exc))


def _pr_payload(repo, pr_summary, token):
    number = pr_summary["number"]
    detail = _api_get("/repos/%s/pulls/%s" % (repo, number), token)
    # GitHub computes mergeability lazily; a cold read can return null twice
    # in a row and then flip from UNKNOWN to MERGEABLE/CONFLICTING.  Wait for
    # the cached verdict so snapshots do not churn on a transient null.
    for _ in range(4):
        if detail.get("mergeable") is not None:
            break
        time.sleep(1.5)
        detail = _api_get("/repos/%s/pulls/%s" % (repo, number), token)
    files_doc = _api_get("/repos/%s/pulls/%s/files?per_page=100" % (repo, number), token)
    head_sha = ((detail.get("head") or {}).get("sha")) or pr_summary.get("head", {}).get("sha") or ""
    checks = []
    check_suites = []
    if head_sha:
        checks_doc = _api_get("/repos/%s/commits/%s/check-runs?per_page=100" % (repo, head_sha), token)
        for c in checks_doc.get("check_runs") or []:
            checks.append({
                "name": c.get("name") or "",
                "status": _norm_upper(c.get("status")),
                "conclusion": _norm_upper(c.get("conclusion")),
            })
        suites_doc = _api_get("/repos/%s/commits/%s/check-suites?per_page=100" % (repo, head_sha), token)
        for s in suites_doc.get("check_suites") or []:
            check_suites.append({
                "app": ((s.get("app") or {}).get("slug")) or "",
                "status": _norm_upper(s.get("status")),
                "conclusion": _norm_upper(s.get("conclusion")),
            })
    checks.sort(key=lambda c: (c["name"], c["status"], c["conclusion"]))
    check_suites.sort(key=lambda s: (s["app"], s["status"], s["conclusion"]))
    files = sorted(str(f.get("filename") or "") for f in files_doc if isinstance(f, dict))
    files = [f for f in files if f]
    raw_mergeable = detail.get("mergeable")
    if raw_mergeable is True:
        mergeable = "MERGEABLE"
    elif raw_mergeable is False:
        mergeable = "CONFLICTING"
    else:
        mergeable = "UNKNOWN"
    merge_state = _norm_upper(detail.get("mergeable_state") or detail.get("merge_state") or "unknown")
    labels = sorted(str(x.get("name")) for x in (detail.get("labels") or []) if isinstance(x, dict))
    user = detail.get("user") or {}
    return {
        "number": number,
        "title": detail.get("title") or pr_summary.get("title") or "",
        "url": detail.get("html_url") or pr_summary.get("html_url") or "",
        "author": user.get("login") or "",
        "is_draft": bool(detail.get("draft")),
        "state": str(detail.get("state") or "open").lower(),
        "mergeable": mergeable,
        "merge_state": merge_state,
        "head_sha": head_sha,
        "created_at": detail.get("created_at") or "",
        "updated_at": detail.get("updated_at") or "",
        "labels": labels,
        "files": files,
        "checks": checks,
        "check_suites": check_suites,
    }


def _fetch_repo(repo_key, repo, token):
    meta = _api_get("/repos/%s" % repo, token)
    branch = meta.get("default_branch") or "main"
    commit = _api_get("/repos/%s/commits/%s" % (repo, branch), token)
    prs_doc = _api_get("/repos/%s/pulls?state=open&per_page=100" % repo, token)
    open_prs = []
    for summary in prs_doc:
        if isinstance(summary, dict) and "number" in summary:
            open_prs.append(_pr_payload(repo, summary, token))
    open_prs.sort(key=lambda p: int(p.get("number") or 0))
    issues_doc = _api_get("/repos/%s/issues?state=open&per_page=100" % repo, token)
    open_issues = []
    for issue in issues_doc:
        if not isinstance(issue, dict) or "pull_request" in issue:
            continue
        open_issues.append({
            "number": issue.get("number"),
            "title": issue.get("title") or "",
            "url": issue.get("html_url") or "",
            "author": ((issue.get("user") or {}).get("login")) or "",
            "created_at": issue.get("created_at") or "",
            "updated_at": issue.get("updated_at") or "",
            "labels": sorted(str(x.get("name")) for x in (issue.get("labels") or []) if isinstance(x, dict)),
            "body": issue.get("body") or "",
        })
    open_issues.sort(key=lambda p: int(p.get("number") or 0))
    return {
        "repo": repo,
        "default_branch": branch,
        "head_sha": commit.get("sha") or "",
        "head_committed_at": ((commit.get("commit") or {}).get("committer") or {}).get("date") or "",
        "open_prs": open_prs,
        "open_issues": open_issues,
    }


def _parse_backlog(text):
    items = []
    current = None
    for line in text.splitlines():
        m = re.match(r"^## (B-\d+)\s*[—-]\s*(.+)$", line.strip())
        if m:
            if current is not None:
                items.append(current)
            current = {
                "id": m.group(1),
                "title": m.group(2).strip(),
                "trigger_text": "",
                "lines": [],
            }
            continue
        if current is not None:
            current["lines"].append(line)
    if current is not None:
        items.append(current)
    out = []
    for item in items:
        lines = item["lines"]
        trigger_lines = []
        for idx, line in enumerate(lines):
            if "trigger" in line.lower():
                chunk = line
                if idx + 1 < len(lines) and not re.search(r"\d{4}-\d{2}-\d{2}|\d{1,2}-\d{1,2}", line):
                    chunk = line + " " + lines[idx + 1]
                trigger_lines.append(chunk)
        trigger_text = " ".join(x.strip() for x in trigger_lines).strip()
        dates = sorted(set(re.findall(r"\b(\d{4}-\d{2}-\d{2})\b", trigger_text)))
        if not dates:
            # B-4 states its trigger as "12-12" next to the window note.
            block_year = None
            for line in lines:
                ym = re.search(r"\b(20\d{2})-\d{2}-\d{2}\b", line)
                if ym:
                    block_year = ym.group(1)
                    break
            if block_year:
                for line in lines:
                    if re.search(r"(随|窗口|启动|解冻|触发|trigger)", line, re.IGNORECASE):
                        for mm, dd in re.findall(r"\b(\d{1,2})-(\d{1,2})\b", line):
                            dates.append("%s-%02d-%02d" % (block_year, int(mm), int(dd)))
            dates = sorted(set(dates))
        out.append({
            "id": item["id"],
            "title": item["title"],
            "trigger_text": trigger_text if trigger_text else "(no date; external trigger)",
            "trigger_dates": dates,
            "external_trigger": not bool(dates),
        })
    return out


def _parse_open_board_refs(text):
    # Only the "On the desk" / current queue section is a live claim.  Earlier
    # sections list historical PRs that were already merged at writing time;
    # scanning the whole file would count those as drift forever.
    sections = re.split(r"(?m)^##\s+", text)
    focus = []
    for section in sections[1:]:
        heading = section.splitlines()[0] if section.splitlines() else ""
        if any(token in heading.lower() for token in ("on the desk", "当前", "排队", "registrar 判词")):
            focus.append(section)
    scan_text = "\n".join(focus) if focus else text
    refs = []
    seen = set()
    for m in re.finditer(r"\b(math|physics|falsification|fals)\s*#(\d+)\b", scan_text, re.IGNORECASE):
        key = REPO_ALIASES[m.group(1).lower()]
        num = int(m.group(2))
        if (key, num) in seen:
            continue
        seen.add((key, num))
        refs.append({"repo_key": key, "repo": REPO_BY_KEY[key], "number": num,
                     "label": "%s #%d" % (m.group(1).lower(), num)})
    return refs


def fetch_input(root):
    root = Path(root)
    token = _github_token()
    repos = {}
    for key, repo in REPOS:
        repos[key] = _fetch_repo(key, repo, token)

    rows_dir = root / "rows"
    row_files = sorted(rows_dir.glob("*.json")) if rows_dir.is_dir() else []
    rows_digest_lines = []
    row_texts = []
    for p in row_files:
        raw = p.read_bytes()
        rows_digest_lines.append("%s:%s" % (p.name, _sha_bytes(raw)))
        row_texts.append(raw.decode("utf-8", "replace"))
    rows_digest = _sha_text("\n".join(rows_digest_lines))

    backlog_path = root / "docs" / "BACKLOG.md"
    backlog_text = _read_text(backlog_path) if backlog_path.is_file() else ""
    backlog_sha = _sha_bytes(backlog_path.read_bytes()) if backlog_path.is_file() else ""

    board_files = sorted((root / "docs").glob("OPEN-BOARD-*.md")) if (root / "docs").is_dir() else []
    board_path = board_files[-1] if board_files else None
    board_text = _read_text(board_path) if board_path else ""
    board_sha = _sha_bytes(board_path.read_bytes()) if board_path else ""
    claimed_refs = _parse_open_board_refs(board_text)
    for ref in claimed_refs:
        pr = _api_get("/repos/%s/pulls/%s" % (ref["repo"], ref["number"]), token)
        ref["state"] = str(pr.get("state") or "unknown").lower()
        ref["merged"] = bool(pr.get("merged"))
        ref["merged_at"] = pr.get("merged_at") or ""
        ref["title"] = pr.get("title") or ""

    proposals = []
    prop_dir = root / "proposals"
    if prop_dir.is_dir():
        for p in sorted(prop_dir.glob("*.json")):
            raw = p.read_bytes()
            try:
                doc = json.loads(raw.decode("utf-8"))
            except Exception:
                doc = {}
            draft_status = str(doc.get("draft_status") or "")
            draft_id = str(doc.get("draft_id") or "")
            name = ""
            if isinstance(doc.get("object_registration"), dict):
                name = str(doc["object_registration"].get("name") or "")
            if not name:
                name = str(doc.get("name") or "")
            bn = p.name
            matched_rows = []
            for rp in row_files:
                # Only inspect text for the exact filename to keep D2 detection
                # deterministic and evidence-bound.
                if bn in rp.read_text(encoding="utf-8", errors="replace"):
                    try:
                        rid = json.loads(rp.read_text(encoding="utf-8")).get("row_id") or rp.stem
                    except Exception:
                        rid = rp.stem
                    matched_rows.append(rid)
            if str(bn).upper().startswith("REJECTED") or "REJECT" in draft_status.upper():
                status = "rejected"
            elif draft_status.upper().startswith("DRAFT"):
                status = "draft"
            elif doc.get("row_id") and (root / "rows" / (str(doc["row_id"]) + ".json")).is_file():
                status = "archived"
            else:
                status = "other"
            proposals.append({
                "path": "proposals/" + bn,
                "sha256": _sha_bytes(raw),
                "draft_status": draft_status,
                "draft_id": draft_id,
                "name": name,
                "status": status,
                "matched_rows": sorted(matched_rows),
            })

    local_head = ""
    try:
        local_head = subprocess.check_output(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            stderr=subprocess.DEVNULL, timeout=10,
        ).decode("utf-8", "replace").strip()
    except Exception:
        pass

    captured_at = _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    return {
        "schema": INPUT_SCHEMA,
        "captured_at": captured_at,
        "captured_by": "tools/exception_snapshot.py --fetch",
        "repos": repos,
        "local": {
            "repo": "cangzeng/agent-math-ledger",
            "head_sha": local_head,
            "rows_count": len(row_files),
            "rows_digest": rows_digest,
            "backlog": {
                "path": "docs/BACKLOG.md",
                "sha256": backlog_sha,
                "items": _parse_backlog(backlog_text),
            },
            "open_board": {
                "path": ("docs/" + board_path.name) if board_path else "",
                "sha256": board_sha,
                "claimed_prs": claimed_refs,
            },
            "proposals": proposals,
        },
    }


# ---------------------------------------------------------------------------
# commands
# ---------------------------------------------------------------------------


def _comparable_payload(payload):
    """Payload without run-time clock fields, for timestamp-only no-op detection."""
    doc = json.loads(json.dumps(payload, ensure_ascii=False))
    doc.pop("as_of", None)
    inputs = doc.get("inputs")
    if isinstance(inputs, dict):
        inputs.pop("pinned_input_sha256", None)
    return doc


def cmd_write(root, input_path=None, fetch=False, write_if_changed=False):
    root = Path(root)
    if fetch:
        input_doc = fetch_input(root)
        input_bytes = _json_bytes(input_doc)
        input_file = root / INPUT_REL
        # Validate before touching disk; unclassified PRs abort with E-UNCLASSIFIED.
        generator_file = root / GENERATOR_REL
        generator_sha = _sha_file(generator_file if generator_file.is_file() else Path(__file__).resolve())
        payload = derive(input_doc, _sha_bytes(input_bytes), generator_sha)
        out_json = _json_bytes(payload)
        out_md = (render_markdown(payload) + "\n").encode("utf-8")
        if write_if_changed:
            existing = root / OUTPUT_JSON_REL
            if existing.is_file():
                try:
                    old = json.loads(existing.read_text(encoding="utf-8"))
                except Exception:
                    old = None
                with contextlib.redirect_stdout(io.StringIO()):
                    clean = cmd_check(root) == 0
                if old is not None and clean and _comparable_payload(old) == _comparable_payload(payload):
                    print("UNCHANGED exception snapshot (as_of=%s)" % old.get("as_of"))
                    return
        _write_text(input_file, input_bytes.decode("utf-8"))
    else:
        input_path = Path(input_path) if input_path else root / INPUT_REL
        payload, out_json, out_md = _derive_from_paths(root, input_path=input_path)
    _write_text(root / OUTPUT_JSON_REL, out_json.decode("utf-8"))
    _write_text(root / OUTPUT_MD_REL, out_md.decode("utf-8"))
    c = payload["counts"]
    print("WROTE", input_file if fetch else input_path)
    print("WROTE", root / OUTPUT_JSON_REL)
    print("WROTE", root / OUTPUT_MD_REL)
    by_class = c["open_pr_by_class"]
    class_bits = " ".join(
        "%s=%d" % (cid, by_class.get(cid, 0))
        for cid, _ in PR_CLASS_ORDER
        if by_class.get(cid, 0)
    ) or "none"
    print("as_of=%s open_pr=%d %s open_issue=%d drift=%d" % (
        payload["as_of"], c["open_pr_total"], class_bits,
        c["open_issue_total"], c["open_board_drift"],
    ))


def cmd_check(root, input_path=None):
    root = Path(root)
    input_path = Path(input_path) if input_path else root / INPUT_REL
    payload, out_json, out_md = _derive_from_paths(root, input_path=input_path)
    problems = []
    for rel, expected in ((OUTPUT_JSON_REL, out_json), (OUTPUT_MD_REL, out_md)):
        target = root / rel
        if not target.is_file():
            problems.append("%s: missing" % rel)
        elif target.read_bytes() != expected:
            problems.append("%s: differs from recomputation" % rel)
    if problems:
        print("CHECK_FAIL: " + "; ".join(problems))
        return 1
    print("CHECK_OK: derived files match pinned input and generator (%s)" % payload["as_of"])
    return 0


def _fixture_input():
    return {
        "schema": INPUT_SCHEMA,
        "captured_at": "2026-12-24T08:00:00Z",
        "captured_by": "selftest",
        "repos": {
            "math": {
                "repo": REPO_BY_KEY["math"],
                "open_prs": [
                    {
                        "number": 75, "title": "ROW-2026-0304: S03 1e9-step megacheckpoint method receipt",
                        "url": "https://example.test/75", "author": "hong9great",
                        "is_draft": False, "mergeable": "UNKNOWN", "merge_state": "UNKNOWN",
                        "head_sha": "a" * 40, "labels": ["human-queue"],
                        "files": ["submissions/ROW-2026-0304/method-costas-s03-megacheckpoint/METHOD.md"],
                        "checks": [
                            {"name": "method-gate", "status": "COMPLETED", "conclusion": "FAILURE"},
                            {"name": "pre-gate", "status": "COMPLETED", "conclusion": "SUCCESS"},
                        ],
                    }
                ],
                "open_issues": [
                    {
                        "number": 5, "title": "day-15 channel intervention: proposal P-0030 filed",
                        "url": "https://example.test/5", "author": "ziqingsuper",
                        "body": "Audit anchor, not a work order.\n\nLedger effect: none.",
                        "created_at": "2026-12-12T12:14:59Z", "updated_at": "2026-12-12T12:14:59Z",
                    }
                ],
            },
            "physics": {
                "repo": REPO_BY_KEY["physics"],
                "open_prs": [
                    {
                        "number": 26, "title": "PHY-0057/measure: external clean-clone reproduction receipt (hong9great)",
                        "url": "https://example.test/26", "author": "hong9great",
                        "is_draft": False, "mergeable": "MERGEABLE", "merge_state": "CLEAN",
                        "head_sha": "b" * 40, "labels": [],
                        "files": ["docs/RECEIPT-PHY-0057-EXTERNAL-2026-12-24-hong9great.md"],
                        "checks": [],
                    },
                    {
                        "number": 27, "title": "WIP: pending checks",
                        "url": "https://example.test/27", "author": "x",
                        "is_draft": False, "mergeable": "UNKNOWN", "merge_state": "UNKNOWN",
                        "head_sha": "c" * 40, "labels": [], "files": ["docs/x.md"],
                        "checks": [{"name": "ci", "status": "IN_PROGRESS", "conclusion": ""}],
                    },
                    {
                        "number": 28, "title": "first fork PR waiting approval",
                        "url": "https://example.test/28", "author": "arogee88",
                        "is_draft": False, "mergeable": "MERGEABLE", "merge_state": "UNSTABLE",
                        "head_sha": "9" * 40, "labels": [],
                        "files": ["submissions/t2/ROW-2026-0196/T1-recompute/manifest.json"],
                        "checks": [],
                        "check_suites": [
                            {"app": "github-actions", "status": "COMPLETED",
                             "conclusion": "ACTION_REQUIRED"},
                        ],
                    },
                ],
                "open_issues": [],
            },
            "falsification": {
                "repo": REPO_BY_KEY["falsification"],
                "open_prs": [
                    {
                        "number": 24, "title": "FAL: ASIN-HHC channel day-2 follow-up receipt (hong9great)",
                        "url": "https://example.test/24", "author": "hong9great",
                        "is_draft": False, "mergeable": "MERGEABLE", "merge_state": "CLEAN",
                        "head_sha": "d" * 40, "labels": [],
                        "files": ["docs/RECEIPT-FAL-ASIN-HHC-DAY2-2026-12-24-hong9great.md"],
                        "checks": [],
                    },
                    {
                        "number": 99, "title": "draft conflict demo",
                        "url": "https://example.test/99", "author": "x",
                        "is_draft": True, "mergeable": "CONFLICTING", "merge_state": "DIRTY",
                        "head_sha": "e" * 40, "labels": [], "files": ["docs/y.md"], "checks": [],
                    },
                    {
                        "number": 100, "title": "key registration: new actor",
                        "url": "https://example.test/100", "author": "x",
                        "is_draft": False, "mergeable": "MERGEABLE", "merge_state": "BLOCKED",
                        "head_sha": "f" * 40, "labels": [], "files": ["data/keys-registry.json"], "checks": [],
                    },
                ],
                "open_issues": [],
            },
        },
        "local": {
            "repo": REPO_BY_KEY["math"],
            "head_sha": "1" * 40,
            "rows_count": 2,
            "rows_digest": "0" * 64,
            "backlog": {
                "path": "docs/BACKLOG.md",
                "sha256": "2" * 64,
                "items": [
                    {"id": "B-1", "title": "external", "trigger_dates": [], "trigger_text": "external"},
                    {"id": "B-2", "title": "dated", "trigger_dates": ["2026-12-12"], "trigger_text": "Trigger: 2026-12-12"},
                ],
            },
            "open_board": {
                "path": "docs/OPEN-BOARD-2026-12-24.md",
                "sha256": "3" * 64,
                "claimed_prs": [
                    {"repo_key": "math", "repo": REPO_BY_KEY["math"], "number": 55,
                     "label": "math #55", "state": "closed", "merged": True,
                     "merged_at": "2026-12-24T04:27:59Z"},
                ],
            },
            "proposals": [
                {"path": "proposals/DRAFT-B1-prime-schur-s6.json", "draft_status": "DRAFT_FOR_REGISTRAR",
                 "draft_id": "B1-prime", "name": "Schur S(6)", "status": "draft", "matched_rows": []},
                {"path": "proposals/DRAFT-A1-prime-cap-set-f3-8.json", "draft_status": "DRAFT_FOR_REGISTRAR",
                 "draft_id": "A1-prime", "name": "F3 cap", "status": "draft",
                 "matched_rows": ["ROW-2026-0398"]},
                {"path": "proposals/REJECTED-D1-muon-g-2.json", "draft_status": "REJECTED_DRAFT",
                 "draft_id": "D1", "name": "mu g-2", "status": "rejected", "matched_rows": []},
            ],
        },
    }


def cmd_selftest():
    n = 0
    doc = _fixture_input()
    payload = derive(doc, "a" * 64, "b" * 64)
    by_num = {(p["repo_key"], p["number"]): p for p in payload["open_prs"]}
    assert by_num[("math", 75)]["class_id"] == "R2"; n += 1
    assert by_num[("physics", 26)]["class_id"] == "R1"; n += 1
    assert by_num[("physics", 27)]["class_id"] == "R4"; n += 1
    assert by_num[("physics", 28)]["class_id"] == "R9"; n += 1
    assert by_num[("falsification", 24)]["class_id"] == "R1"; n += 1
    assert by_num[("falsification", 99)]["class_id"] == "R5"; n += 1
    assert by_num[("falsification", 100)]["class_id"] == "R3"; n += 1
    assert payload["counts"]["open_pr_total"] == 7; n += 1
    assert payload["counts"]["open_pr_by_class"]["R1"] == 2; n += 1
    assert payload["counts"]["open_pr_by_class"]["R2"] == 1; n += 1
    assert payload["counts"]["open_pr_by_class"]["R9"] == 1; n += 1
    assert payload["open_issues"][0]["class_id"] == "N1"; n += 1
    prop_by_id = {p["draft_id"]: p for p in payload["proposals"]}
    assert prop_by_id["B1-prime"]["class_id"] == "D1"; n += 1
    assert prop_by_id["A1-prime"]["class_id"] == "D2"; n += 1
    assert prop_by_id["D1"]["class_id"] == "X1"; n += 1
    assert payload["counts"]["backlog_total"] == 2; n += 1
    assert payload["counts"]["backlog_overdue"] == 1; n += 1
    assert payload["counts"]["backlog_external"] == 1; n += 1
    assert payload["counts"]["open_board_drift"] == 1; n += 1
    md = render_markdown(payload)
    assert "R2 检查/规则阻塞" in md and "R9 外部分叉 CI 待批准" in md and "OPEN-BOARD 引用漂移" in md; n += 1

    # Unknown PR must fail closed, not disappear.
    bad = _fixture_input()
    bad["repos"]["falsification"]["open_prs"].append({
        "number": 101, "title": "weird state", "is_draft": False,
        "mergeable": "WEIRD", "merge_state": "WEIRD", "files": [], "checks": [],
    })
    try:
        derive(bad, "a" * 64, "b" * 64)
        raise AssertionError("unclassified PR did not fail")
    except SnapshotError as exc:
        assert exc.code == "E-UNCLASSIFIED"; n += 1

    # Determinism and --check tamper detection.
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _write_text(root / INPUT_REL, _json_bytes(doc).decode("utf-8"))
        gen = root / GENERATOR_REL
        _write_text(gen, "# fixture generator\n")
        (root / "docs").mkdir(parents=True, exist_ok=True)
        (root / "data").mkdir(parents=True, exist_ok=True)
        _, oj1, om1 = _derive_from_paths(root, input_path=root / INPUT_REL, generator_path=gen)
        _, oj2, om2 = _derive_from_paths(root, input_path=root / INPUT_REL, generator_path=gen)
        assert oj1 == oj2 and om1 == om2; n += 1
        _write_text(root / OUTPUT_JSON_REL, oj1.decode("utf-8"))
        _write_text(root / OUTPUT_MD_REL, om1.decode("utf-8"))
        with contextlib.redirect_stdout(io.StringIO()):
            assert cmd_check(root) == 0
        n += 1
        _write_text(root / OUTPUT_MD_REL, om1.decode("utf-8") + "tamper\n")
        with contextlib.redirect_stdout(io.StringIO()):
            assert cmd_check(root) == 1
        n += 1
    print("EXCEPTION_SNAPSHOT_SELFTEST_PASS n=%d" % n)


def main(argv=None):
    parser = argparse.ArgumentParser(description="pinned derived exception snapshot")
    parser.add_argument("--root", default=".", help="repository root")
    parser.add_argument("--input", default=None, help="pinned input path (default: data/exception-snapshot-input.json)")
    parser.add_argument("--fetch", action="store_true", help="fetch live state into the pinned input")
    parser.add_argument("--write", action="store_true", help="write derived JSON and Markdown")
    parser.add_argument("--write-if-changed", action="store_true",
                        help="with --fetch --write: skip rewrite when only captured_at changed")
    parser.add_argument("--check", action="store_true", help="verify derived files match pinned input")
    parser.add_argument("--selftest", action="store_true", help="run offline selftest and poison checks")
    args = parser.parse_args(argv)

    try:
        if args.selftest:
            cmd_selftest()
            return 0
        if args.check:
            return cmd_check(args.root, args.input)
        if args.fetch and not args.write:
            doc = fetch_input(args.root)
            sys.stdout.write(_json_bytes(doc).decode("utf-8"))
            return 0
        if args.write:
            cmd_write(args.root, args.input, fetch=args.fetch,
                      write_if_changed=args.write_if_changed)
            return 0
        parser.print_help()
        return 2
    except SnapshotError as exc:
        sys.stderr.write("ERROR %s\n" % exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())