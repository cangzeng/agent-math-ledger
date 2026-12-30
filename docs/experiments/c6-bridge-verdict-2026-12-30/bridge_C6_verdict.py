#!/usr/bin/env python3
# bridge_C6_verdict.py — C6 桥式判决公式 v2 执行器（stdlib-only, fail-closed）
# 输入全部来自预注册包，输出逐日表、日对表、闭门证据审计与判决。
# 用法：
#   python bridge_C6_verdict.py --prereg prereg.json --out verdict_out/
#   python bridge_C6_verdict.py --selftest
#   python bridge_C6_verdict.py --poison
# 环境变量 GITHUB_TOKEN / GH_TOKEN 可选（建议设置以避免匿名限流）。
import argparse
import hashlib
import json
import math
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation

API = "https://api.github.com"
PLACEHOLDER_PATTERNS = ("<<", "填：", "YYYY-MM-DD", "待填", "TBD", "TODO")
LOGIN_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]{0,38}$")
REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")
CHANNEL_RE = re.compile(r"^[A-Za-z0-9_-]+$")
UTC = timezone.utc
VERDICT_WINDOW_BEFORE = timedelta(hours=24)
VERDICT_WINDOW_AFTER = timedelta(hours=1)


class PreregError(ValueError):
    """预注册包不合法。"""


class DataFetchError(RuntimeError):
    """取数或证据不完整；fail-closed，不得用猜测值继续。"""


def parse_date(s, field):
    if not isinstance(s, str):
        raise PreregError(f"{field} 必须是 YYYY-MM-DD 字符串")
    try:
        return date.fromisoformat(s)
    except ValueError as ex:
        raise PreregError(f"{field} 不是合法日期：{s!r}") from ex


def parse_ts(s, field="timestamp"):
    if not isinstance(s, str) or not s:
        raise DataFetchError(f"{field} 缺失或不是字符串")
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError as ex:
        raise DataFetchError(f"{field} 不是合法 ISO 时间：{s!r}") from ex
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def day_of(s):
    return parse_ts(s, "GitHub timestamp").date()


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _dec(v):
    try:
        return Decimal(str(v))
    except (InvalidOperation, ValueError) as ex:
        raise PreregError(f"无法转成十进制数：{v!r}") from ex


def _scan_placeholders(obj, path="root", errors=None):
    if errors is None:
        errors = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            _scan_placeholders(v, f"{path}.{k}", errors)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            _scan_placeholders(v, f"{path}[{i}]", errors)
    elif isinstance(obj, str):
        for token in PLACEHOLDER_PATTERNS:
            if token in obj:
                errors.append(f"{path} 含未填占位符 {token!r}")
                break
    return errors


def _check_login_list(v, field, allow_empty):
    if not isinstance(v, list):
        raise PreregError(f"{field} 必须是字符串数组")
    if not allow_empty and not v:
        raise PreregError(f"{field} 不能为空")
    out = []
    for x in v:
        if not isinstance(x, str) or not x.strip():
            raise PreregError(f"{field} 的每一项必须是非空 GitHub 登录名")
        if "/" in x or x.startswith("@"):
            raise PreregError(f"{field} 只允许具体 GitHub 登录名，禁止 team/org 写法：{x!r}")
        if not LOGIN_RE.match(x):
            raise PreregError(f"{field} 含不合法 GitHub 登录名：{x!r}")
        if x in out:
            raise PreregError(f"{field} 有重复登录名：{x!r}")
        out.append(x)
    return out


def validate_prereg(pr):
    """在调用任何网络 API 前完整校验预注册包。"""
    if not isinstance(pr, dict):
        raise PreregError("预注册包顶层必须是 JSON object")
    errors = _scan_placeholders(pr)
    if errors:
        raise PreregError("预注册包含占位符：" + "；".join(errors[:8]))

    required = [
        "repo", "commit", "as_of", "t0", "t1", "date_basis",
        "registrar_logins", "h_roster", "h_roster_evidence",
        "r_rate", "tau_days", "channels", "channel_loss_events",
        "independent_offline_copy",
    ]
    missing = [k for k in required if k not in pr]
    if missing:
        raise PreregError("预注册包缺字段：" + ", ".join(missing))

    if pr.get("schema") not in (None, "c6-prereg/v2"):
        raise PreregError("schema 若不是缺省则必须为 c6-prereg/v2")
    if not isinstance(pr["repo"], str) or not REPO_RE.match(pr["repo"]):
        raise PreregError("repo 必须为 owner/name")
    if not isinstance(pr["commit"], str) or not COMMIT_RE.match(pr["commit"]):
        raise PreregError("commit 必须是 40 位小写十六进制 hash")
    if pr["date_basis"] != "UTC":
        raise PreregError("date_basis 必须钉死为 UTC（与 GitHub API 时间戳切日一致）")

    as_of = parse_date(pr["as_of"], "as_of")
    t0 = parse_date(pr["t0"], "t0")
    t1 = parse_date(pr["t1"], "t1")
    if t0 > t1:
        raise PreregError("t0 不能晚于 t1")
    if t1 > as_of:
        raise PreregError("t1 不能晚于 as_of")

    _check_login_list(pr["registrar_logins"], "registrar_logins", allow_empty=False)
    _check_login_list(pr["h_roster"], "h_roster", allow_empty=True)
    if not isinstance(pr["h_roster_evidence"], str) or not pr["h_roster_evidence"].strip():
        raise PreregError("h_roster_evidence 必须是非空字符串")

    if not _is_number(pr["r_rate"]) or _dec(pr["r_rate"]) <= 0:
        raise PreregError("r_rate 必须是有限正数")
    if not _is_number(pr["tau_days"]) or _dec(pr["tau_days"]) <= 0:
        raise PreregError("tau_days 必须是有限正数")

    iop = pr["independent_offline_copy"]
    if not isinstance(iop, dict):
        raise PreregError("independent_offline_copy 必须是对象")
    if not isinstance(iop.get("verified"), bool):
        raise PreregError("independent_offline_copy.verified 必须是布尔值")
    if not isinstance(iop.get("evidence"), str) or not iop["evidence"].strip():
        raise PreregError("independent_offline_copy.evidence 必须是非空字符串")

    channels = pr["channels"]
    if not isinstance(channels, list) or not channels:
        raise PreregError("channels 必须是非空数组")
    seen = {}
    for i, c in enumerate(channels):
        if not isinstance(c, dict):
            raise PreregError(f"channels[{i}] 必须是对象")
        cid = c.get("id")
        if not isinstance(cid, str) or not CHANNEL_RE.match(cid):
            raise PreregError(f"channels[{i}].id 不合法")
        if cid in seen:
            raise PreregError(f"channels 有重复 id：{cid}")
        for f in ("content", "evidence"):
            if not isinstance(c.get(f), str) or not c.get(f, "").strip():
                raise PreregError(f"{cid}.{f} 必须是非空字符串")
        if not isinstance(c.get("humdep_declared"), bool):
            raise PreregError(f"{cid}.humdep_declared 必须是布尔值")
        if not _is_number(c.get("delta")) or _dec(c["delta"]) <= 0:
            raise PreregError(f"{cid}.delta 必须是有限正数（Δ 权重表）")
        seen[cid] = c

    losses = pr["channel_loss_events"]
    if not isinstance(losses, list):
        raise PreregError("channel_loss_events 必须是数组")
    lost_once = set()
    for i, e in enumerate(losses):
        if not isinstance(e, dict):
            raise PreregError(f"channel_loss_events[{i}] 必须是对象")
        d = parse_date(e.get("date"), f"channel_loss_events[{i}].date")
        if not (t0 <= d <= t1):
            raise PreregError(f"channel_loss_events[{i}].date 超出账期")
        cid = e.get("channel")
        if cid not in seen:
            raise PreregError(f"channel_loss_events[{i}].channel 引用未知通道：{cid!r}")
        if cid in lost_once:
            raise PreregError(f"channel_loss_events 对同一通道重复登记失效：{cid}")
        lost_once.add(cid)
        if not _is_number(e.get("delta_used")) or _dec(e["delta_used"]) <= 0:
            raise PreregError(f"channel_loss_events[{i}].delta_used 必须是有限正数")
        if _dec(e["delta_used"]) != _dec(seen[cid]["delta"]):
            raise PreregError(
                f"channel_loss_events[{i}].delta_used 与 channels[{cid}].delta 不一致"
            )
        if not isinstance(e.get("evidence"), str) or not e["evidence"].strip():
            raise PreregError(f"channel_loss_events[{i}].evidence 必须是非空字符串")
    return pr


def load_prereg(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            pr = json.load(f)
    except (OSError, json.JSONDecodeError) as ex:
        raise PreregError(f"无法读取预注册 JSON：{ex}") from ex
    return validate_prereg(pr)


class GitHubAPI:
    """GitHub REST 只读客户端；错误重试后仍失败即抛 DataFetchError。"""

    def __init__(self, token=""):
        self.token = token or os.environ.get("GITHUB_TOKEN", "") or os.environ.get("GH_TOKEN", "")
        self._cache = {}
        self._lock = threading.Lock()

    def _request(self, path):
        req = urllib.request.Request(
            API + path,
            headers={
                "Accept": "application/vnd.github+json",
                "User-Agent": "bridge-C6-verdict-v2-fail-closed",
                "X-GitHub-Api-Version": "2022-11-28",
                **({"Authorization": "Bearer " + self.token} if self.token else {}),
            },
        )
        last = None
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    return json.loads(r.read().decode("utf-8"))
            except urllib.error.HTTPError as ex:
                last = ex
                if ex.code not in (429, 500, 502, 503, 504):
                    body = ""
                    try:
                        body = ex.read().decode("utf-8", "replace")[:200]
                    except Exception:
                        pass
                    raise DataFetchError(f"GitHub API HTTP {ex.code} on {path}: {body}") from ex
            except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as ex:
                last = ex
            except json.JSONDecodeError as ex:
                raise DataFetchError(f"GitHub API 返回非 JSON on {path}") from ex
            if attempt < 2:
                time.sleep(2 ** attempt)
        raise DataFetchError(f"GitHub API 请求失败 on {path}: {last}")

    def get(self, path):
        with self._lock:
            if path in self._cache:
                return self._cache[path]
        data = self._request(path)
        with self._lock:
            self._cache[path] = data
        return data

    def all(self, path):
        return gh_all_with(self.get, path)


def gh_all_with(get_func, path):
    out, page = [], 1
    sep = "&" if "?" in path else "?"
    while True:
        batch = get_func(f"{path}{sep}per_page=100&page={page}")
        if not isinstance(batch, list):
            raise DataFetchError(f"GitHub 分页返回非数组：{path} page={page}")
        if not batch:
            break
        out.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return out


def _safe_login(obj):
    if isinstance(obj, dict):
        user = obj.get("user") or obj.get("actor") or {}
        if isinstance(user, dict):
            login = user.get("login")
            return login if isinstance(login, str) and login else None
    return None


def _review_or_comment_has_verdict(closer, close_dt, comments, reviews, review_comments):
    """关闭附判词：closer 本人于关闭时刻 [-24h,+1h] 内留下的非空 issue/review 评论。"""
    evidence = []
    lo, hi = close_dt - VERDICT_WINDOW_BEFORE, close_dt + VERDICT_WINDOW_AFTER

    def check(items, user_key, ts_key, kind):
        for item in items:
            if not isinstance(item, dict):
                continue
            u = item.get(user_key)
            if isinstance(u, dict):
                u = u.get("login")
            if u != closer:
                continue
            body = item.get("body")
            if not isinstance(body, str) or not body.strip():
                continue
            ts = item.get(ts_key)
            if not ts:
                continue
            try:
                t = parse_ts(ts, f"{kind} timestamp")
            except DataFetchError:
                raise
            if lo <= t <= hi:
                evidence.append({
                    "kind": kind,
                    "id": item.get("id"),
                    "timestamp": ts,
                    "body_sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
                })
    check(comments, "user", "created_at", "issue_comment")
    check(reviews, "user", "submitted_at", "review")
    check(review_comments, "user", "created_at", "review_comment")
    return evidence


def _merged_by_for(api, owner, repo, pr):
    n = pr.get("number")
    if not isinstance(n, int):
        raise DataFetchError(f"PR 缺少合法 number：{n!r}")
    merged_by = None
    mb = pr.get("merged_by")
    if isinstance(mb, dict):
        merged_by = mb.get("login")
    if isinstance(merged_by, str) and merged_by:
        return merged_by
    detail = api.get(f"/repos/{owner}/{repo}/pulls/{n}")
    if not isinstance(detail, dict):
        raise DataFetchError(f"PR#{n} detail 返回非对象")
    if detail.get("merged") is False:
        raise DataFetchError(f"PR#{n} 有 merged_at 但 detail.merged=false")
    mb = detail.get("merged_by")
    if not isinstance(mb, dict) or not isinstance(mb.get("login"), str) or not mb.get("login"):
        raise DataFetchError(f"PR#{n} 已合并但 merged_by 为空，拒绝猜测归因")
    return mb["login"]


def _closed_by_for(api, owner, repo, pr, closed_at):
    n = pr.get("number")
    timeline = api.all(f"/repos/{owner}/{repo}/issues/{n}/timeline")
    closed_events = []
    for e in timeline:
        if not isinstance(e, dict) or e.get("event") != "closed":
            continue
        actor = (e.get("actor") or {}).get("login") if isinstance(e.get("actor"), dict) else None
        ts = e.get("created_at")
        if not isinstance(actor, str) or not actor:
            raise DataFetchError(f"PR#{n} timeline 的 closed 事件缺 actor")
        dt = parse_ts(ts, f"PR#{n} closed event")
        closed_events.append((dt, actor))
    if not closed_events:
        raise DataFetchError(f"PR#{n} 已关闭但 timeline 中没有 closed 事件")
    closed_events.sort(key=lambda x: x[0])
    target = parse_ts(closed_at, f"PR#{n} closed_at")
    # 若多次 close/reopen，取与当前 closed_at 最接近且不晚于它的最后一条；否则取最后一条。
    candidates = [x for x in closed_events if x[0] <= target + timedelta(seconds=5)]
    dt, actor = candidates[-1] if candidates else closed_events[-1]
    return actor, timeline


def collect_evaluation(pr, api):
    """纯执行层：拉数并计算。任何关键证据缺失均抛 DataFetchError。"""
    validate_prereg(pr)
    owner, repo = pr["repo"].split("/", 1)
    t0 = parse_date(pr["t0"], "t0")
    t1 = parse_date(pr["t1"], "t1")
    registrars = set(pr["registrar_logins"])
    channels = pr["channels"]
    losses = pr["channel_loss_events"]
    kill_budget = _dec(pr["r_rate"]) * _dec(pr["tau_days"])

    humdep_by_ch = {c["id"]: bool(c["humdep_declared"]) for c in channels}
    humdep_false = [cid for cid, v in humdep_by_ch.items() if not v]

    pulls = api.all(f"/repos/{owner}/{repo}/pulls?state=all")
    if not isinstance(pulls, list):
        raise DataFetchError("pull list 返回非数组")

    days = {}
    d = t0
    while d <= t1:
        days[d] = {"g": 0, "v_h": 0}
        d += timedelta(days=1)

    # 先筛出窗口内 PR；g 直接计数，v_h 需要补充 merged_by / timeline / 判词证据。
    in_window_created = []
    closed_unmerged_in_window = []
    merged_in_window = []
    for p in pulls:
        if not isinstance(p, dict):
            raise DataFetchError("pull list 含非对象项")
        author = _safe_login(p)
        if not author:
            raise DataFetchError(f"PR 缺 author login：{p.get('number')}")
        n = p.get("number")
        created_at = p.get("created_at")
        if not created_at:
            raise DataFetchError(f"PR#{n} 缺 created_at")
        cd = day_of(created_at)
        if t0 <= cd <= t1:
            in_window_created.append((p, author, cd))
            if author not in registrars:
                days[cd]["g"] += 1
        closed_at = p.get("closed_at")
        if not closed_at:
            continue
        cl = day_of(closed_at)
        if not (t0 <= cl <= t1):
            continue
        if p.get("merged_at") is not None:
            merged_in_window.append((p, cl))
        else:
            closed_unmerged_in_window.append((p, cl))

    # 已合并 PR：列表端点可能不给 merged_by（实际实测为 null），并行拉 detail。
    need_detail = []
    for p, cl in merged_in_window:
        mb = p.get("merged_by")
        login = mb.get("login") if isinstance(mb, dict) else None
        if not (isinstance(login, str) and login):
            need_detail.append(p)

    detail_logins = {}
    if need_detail:
        def fetch_detail(p):
            return p["number"], _merged_by_for(api, owner, repo, p)

        with ThreadPoolExecutor(max_workers=8) as ex:
            for n, login in ex.map(fetch_detail, need_detail):
                detail_logins[n] = login

    registration_merges = 0
    for p, cl in merged_in_window:
        mb = p.get("merged_by")
        login = mb.get("login") if isinstance(mb, dict) else None
        if not (isinstance(login, str) and login):
            login = detail_logins.get(p["number"])
        if not login:
            raise DataFetchError(f"PR#{p.get('number')} 已合并但 merged_by 为空")
        if login in registrars:
            days[cl]["v_h"] += 1
            registration_merges += 1

    audit = []
    for p, cl in closed_unmerged_in_window:
        n = p.get("number")
        closed_at = p.get("closed_at")
        closer, _ = _closed_by_for(api, owner, repo, p, closed_at)
        entry = {
            "number": n,
            "closed_at": closed_at,
            "closer": closer,
            "counted": False,
            "reason": None,
            "verdict_evidence": [],
        }
        if closer not in registrars:
            entry["reason"] = "closer_not_registrar"
            audit.append(entry)
            continue
        comments = api.all(f"/repos/{owner}/{repo}/issues/{n}/comments")
        reviews = api.all(f"/repos/{owner}/{repo}/pulls/{n}/reviews")
        review_comments = api.all(f"/repos/{owner}/{repo}/pulls/{n}/comments")
        evidence = _review_or_comment_has_verdict(
            closer, parse_ts(closed_at, f"PR#{n} closed_at"), comments, reviews, review_comments
        )
        entry["verdict_evidence"] = evidence
        if evidence:
            entry["counted"] = True
            entry["reason"] = "registrar_closed_with_verdict_comment"
            days[cl]["v_h"] += 1
        else:
            entry["reason"] = "registrar_closed_without_verdict_comment"
        audit.append(entry)

    # 逐日通道集与 b
    loss_by_day = {}
    for e in losses:
        loss_by_day.setdefault(parse_date(e["date"], "loss date"), []).append(e)
    ch_alive = {c["id"]: True for c in channels}
    table, d = [], t0
    while d <= t1:
        for e in loss_by_day.get(d, []):
            ch_alive[e["channel"]] = False
        table.append({
            "date": d.isoformat(),
            **days[d],
            "b": sum(1 for v in ch_alive.values() if v),
        })
        d += timedelta(days=1)

    # 日对判定
    pairs, n_pos, dead = [], 0, None
    loss_dec = {parse_date(e["date"], "loss date"): e for e in losses}
    for i in range(len(table) - 1):
        a, b2 = table[i], table[i + 1]
        gi, vi, gj, vj = a["g"], a["v_h"], b2["g"], b2["v_h"]
        eligible = (gi, vi) != (0, 0) and (gj, vj) != (0, 0)
        rise = eligible and vi >= 1 and (vj == 0 or gj * vi > gi * vj)
        d2 = date.fromisoformat(b2["date"])
        kill = False
        if d2 in loss_dec:
            kill = _dec(loss_dec[d2]["delta_used"]) > kill_budget
        fall = b2["b"] < a["b"] or kill
        rec = {
            "pair": [a["date"], b2["date"]],
            "eligible": eligible,
            "rise": rise,
            "kill": kill,
            "fall": fall,
            "g": [gi, gj],
            "v": [vi, vj],
            "b": [a["b"], b2["b"]],
        }
        if rise and not humdep_false:
            n_pos += 1
        if rise and not humdep_false and b2["b"] >= a["b"] and not kill and dead is None:
            dead = rec
        pairs.append(rec)

    if humdep_false:
        verdict = "SPECIMEN_NOT_IN_SCENARIO"
        reason = "humdep 假：不经 H 的通道 " + ",".join(humdep_false)
    elif n_pos == 0:
        verdict = "INCONCLUSIVE"
        reason = f"N_pos=0，正例门槛未达（合格日对数 {sum(1 for p in pairs if p['eligible'])}）"
    elif dead:
        verdict = "L_DEAD"
        reason = f"判死日对 {dead['pair']}"
    else:
        verdict = "L_ALIVE"
        reason = f"N_pos={n_pos}，全部合格日对通过"

    return {
        "schema": "c6-verdict/v2",
        "verdict": verdict,
        "reason": reason,
        "repo": pr["repo"],
        "commit": pr["commit"],
        "as_of": pr["as_of"],
        "t0": pr["t0"],
        "t1": pr["t1"],
        "date_basis": "UTC",
        "registrar_logins": pr["registrar_logins"],
        "h_roster": pr["h_roster"],
        "h_roster_evidence": pr["h_roster_evidence"],
        "r_rate": pr["r_rate"],
        "tau_days": pr["tau_days"],
        "kill_budget": str(kill_budget),
        "independence_premise": pr["independent_offline_copy"],
        "n_pos": n_pos,
        "humdep_false_channels": humdep_false,
        "daily": table,
        "pairs": pairs,
        "channels": channels,
        "losses": losses,
        "closed_unmerged_audit": audit,
        "source_counts": {
            "pulls_total": len(pulls),
            "pulls_created_in_window": len(in_window_created),
            "merged_closed_in_window": len(merged_in_window),
            "unmerged_closed_in_window": len(closed_unmerged_in_window),
            "registrar_merges_in_window": registration_merges,
        },
    }


def evaluate_with_file_hash(pr, api, prereg_path):
    res = collect_evaluation(pr, api)
    res["inputs_sha256"] = sha256_file(prereg_path)
    return res


# ----------------------------- selftest / poison -----------------------------

def _base_prereg(**over):
    pr = {
        "schema": "c6-prereg/v2",
        "repo": "owner/repo",
        "commit": "0" * 40,
        "as_of": "2026-01-02",
        "t0": "2026-01-01",
        "t1": "2026-01-02",
        "date_basis": "UTC",
        "registrar_logins": ["reg"],
        "h_roster": ["reviewer"],
        "h_roster_evidence": "selftest-config",
        "r_rate": 1.0,
        "tau_days": 10.0,
        "channels": [
            {"id": "ch1", "content": "a", "delta": 1.0, "humdep_declared": True, "evidence": "selftest"},
            {"id": "ch2", "content": "b", "delta": 2.0, "humdep_declared": True, "evidence": "selftest"},
        ],
        "channel_loss_events": [],
        "independent_offline_copy": {"verified": True, "evidence": "selftest"},
    }
    pr.update(over)
    return pr


class FakeAPI:
    def __init__(self, pulls=None, details=None, timelines=None, comments=None, reviews=None, review_comments=None, fail_paths=None):
        self.pulls = pulls or []
        self.details = details or {}
        self.timelines = timelines or {}
        self.comments = comments or {}
        self.reviews = reviews or {}
        self.review_comments = review_comments or {}
        self.fail_paths = fail_paths or set()

    def get(self, path):
        for needle in self.fail_paths:
            if needle in path:
                raise DataFetchError("injected API failure: " + path)
        if path.startswith("/repos/owner/repo/pulls?"):
            return self.pulls
        m = re.search(r"/pulls/(\d+)$", path)
        if m:
            n = int(m.group(1))
            if n not in self.details:
                raise DataFetchError(f"detail missing for PR#{n}")
            return self.details[n]
        raise DataFetchError("unexpected fake GET " + path)

    def all(self, path):
        for needle in self.fail_paths:
            if needle in path:
                raise DataFetchError("injected API failure: " + path)
        m = re.search(r"/issues/(\d+)/timeline$", path)
        if m:
            n = int(m.group(1))
            if n not in self.timelines:
                raise DataFetchError(f"timeline missing for PR#{n}")
            return self.timelines[n]
        m = re.search(r"/issues/(\d+)/comments$", path)
        if m:
            return self.comments.get(int(m.group(1)), [])
        m = re.search(r"/pulls/(\d+)/reviews$", path)
        if m:
            return self.reviews.get(int(m.group(1)), [])
        m = re.search(r"/pulls/(\d+)/comments$", path)
        if m:
            return self.review_comments.get(int(m.group(1)), [])
        if path.startswith("/repos/owner/repo/pulls?"):
            return self.pulls
        raise DataFetchError("unexpected fake ALL " + path)


def _mk_pr(n, author, created, merged=False, merged_at=None, closed_at=None, merged_by=None):
    return {
        "number": n,
        "user": {"login": author},
        "created_at": created,
        "closed_at": closed_at,
        "merged_at": merged_at if merged else None,
        "merged_by": merged_by,
        "title": f"selftest #{n}",
    }


def _mk_detail(n, login):
    return {"number": n, "merged": login is not None, "merged_by": ({"login": login} if login else None)}


def selftest():
    cases = []

    def run(name, fn):
        try:
            fn()
            cases.append((name, True, ""))
        except Exception as ex:
            cases.append((name, False, f"{type(ex).__name__}: {ex}"))

    # 1) placeholder validation
    def t_placeholder():
        pr = _base_prereg()
        pr["channels"][0]["evidence"] = "<<填：证据>>"
        try:
            validate_prereg(pr)
        except PreregError:
            return
        raise AssertionError("placeholder accepted")

    # 2) SPECIMEN_NOT_IN_SCENARIO
    def t_specimen():
        pr = _base_prereg()
        pr["channels"][0]["humdep_declared"] = False
        api = FakeAPI(pulls=[])
        r = collect_evaluation(pr, api)
        assert r["verdict"] == "SPECIMEN_NOT_IN_SCENARIO", r["verdict"]

    # 3) INCONCLUSIVE (no positive pair)
    def t_inconclusive():
        api = FakeAPI(pulls=[])
        r = collect_evaluation(_base_prereg(), api)
        assert r["verdict"] == "INCONCLUSIVE", r["verdict"]
        assert r["n_pos"] == 0

    # 4) L_DEAD: day1 g=2,v=1; day2 g=1,v=0 => rise, b unchanged, kill false
    def t_dead():
        pulls = [
            _mk_pr(1, "out", "2026-01-01T01:00:00Z", merged=True, merged_at="2026-01-01T02:00:00Z", closed_at="2026-01-01T02:00:00Z"),
            _mk_pr(2, "out", "2026-01-01T03:00:00Z"),
            _mk_pr(3, "out", "2026-01-02T03:00:00Z"),
        ]
        details = {1: _mk_detail(1, "reg")}
        r = collect_evaluation(_base_prereg(), FakeAPI(pulls=pulls, details=details))
        assert r["verdict"] == "L_DEAD", (r["verdict"], r["pairs"])
        assert r["n_pos"] == 1

    # 5) L_ALIVE: same but channel loss on day2 makes b drop
    def t_alive():
        pulls = [
            _mk_pr(1, "out", "2026-01-01T01:00:00Z", merged=True, merged_at="2026-01-01T02:00:00Z", closed_at="2026-01-01T02:00:00Z"),
            _mk_pr(2, "out", "2026-01-01T03:00:00Z"),
            _mk_pr(3, "out", "2026-01-02T03:00:00Z"),
        ]
        details = {1: _mk_detail(1, "reg")}
        pr = _base_prereg(channel_loss_events=[
            {"date": "2026-01-02", "channel": "ch2", "delta_used": 2.0, "evidence": "selftest loss"}
        ])
        r = collect_evaluation(pr, FakeAPI(pulls=pulls, details=details))
        assert r["verdict"] == "L_ALIVE", (r["verdict"], r["pairs"])
        assert r["n_pos"] == 1

    # 6) timeline error -> fail-closed
    def t_timeline_fail_closed():
        pulls = [_mk_pr(10, "out", "2026-01-01T01:00:00Z", merged=False, closed_at="2026-01-01T02:00:00Z")]
        api = FakeAPI(pulls=pulls, fail_paths={"/issues/10/timeline"})
        try:
            collect_evaluation(_base_prereg(), api)
        except DataFetchError:
            return
        raise AssertionError("timeline failure did not fail closed")

    # 7) merged_by null -> clean DataFetchError, not TypeError
    def t_merged_by_null():
        pulls = [_mk_pr(11, "out", "2026-01-01T01:00:00Z", merged=True, merged_at="2026-01-01T02:00:00Z", closed_at="2026-01-01T02:00:00Z")]
        api = FakeAPI(pulls=pulls, details={11: _mk_detail(11, None)})
        try:
            collect_evaluation(_base_prereg(), api)
        except DataFetchError:
            return
        except TypeError as ex:
            raise AssertionError(f"raw TypeError leaked: {ex}")
        raise AssertionError("null merged_by did not fail closed")

    # 8) unmerged close without verdict comment does not count; with comment counts
    def t_close_verdict():
        pulls = [
            _mk_pr(20, "out", "2026-01-01T01:00:00Z", closed_at="2026-01-01T02:00:00Z"),
            _mk_pr(21, "out", "2026-01-01T03:00:00Z", closed_at="2026-01-01T04:00:00Z"),
        ]
        timelines = {
            20: [{"event": "closed", "actor": {"login": "reg"}, "created_at": "2026-01-01T02:00:00Z"}],
            21: [{"event": "closed", "actor": {"login": "reg"}, "created_at": "2026-01-01T04:00:00Z"}],
        }
        comments = {
            20: [],
            21: [{"id": 1, "user": {"login": "reg"}, "created_at": "2026-01-01T04:00:00Z", "body": "判词：退回"}],
        }
        r = collect_evaluation(_base_prereg(), FakeAPI(pulls=pulls, timelines=timelines, comments=comments))
        day1 = [x for x in r["daily"] if x["date"] == "2026-01-01"][0]
        assert day1["g"] == 2 and day1["v_h"] == 1, day1
        aud = {x["number"]: x for x in r["closed_unmerged_audit"]}
        assert aud[20]["counted"] is False and aud[21]["counted"] is True

    # 9) h_roster separate from registrar_logins
    def t_roster_separation():
        pulls = [
            _mk_pr(30, "reviewer", "2026-01-01T01:00:00Z", merged=True, merged_at="2026-01-01T02:00:00Z", closed_at="2026-01-01T02:00:00Z"),
        ]
        details = {30: _mk_detail(30, "reg")}
        r = collect_evaluation(_base_prereg(), FakeAPI(pulls=pulls, details=details))
        day1 = [x for x in r["daily"] if x["date"] == "2026-01-01"][0]
        assert day1["g"] == 1 and day1["v_h"] == 1, day1

    # 10) pagination helper gets all pages
    def t_pagination():
        pages = {1: [{"i": i} for i in range(100)], 2: [{"i": 100}]}
        calls = []
        def get_func(path):
            calls.append(path)
            page = int(path.rsplit("page=", 1)[1])
            return pages.get(page, [])
        out = gh_all_with(get_func, "/x?state=all")
        assert len(out) == 101 and len(calls) == 2

    for name, fn in [
        ("placeholder_validation", t_placeholder),
        ("specimen_not_in_scenario", t_specimen),
        ("inconclusive", t_inconclusive),
        ("l_dead", t_dead),
        ("l_alive", t_alive),
        ("timeline_fail_closed", t_timeline_fail_closed),
        ("merged_by_null_fail_closed", t_merged_by_null),
        ("close_verdict_rule", t_close_verdict),
        ("h_roster_separation", t_roster_separation),
        ("pagination", t_pagination),
    ]:
        run(name, fn)

    failed = [c for c in cases if not c[1]]
    for name, ok, msg in cases:
        print(("PASS " if ok else "FAIL ") + name + ("" if ok else " :: " + msg))
    if failed:
        raise SystemExit(f"SELFTEST FAILED: {len(failed)}/{len(cases)}")
    print(f"SELFTEST OK ({len(cases)}/{len(cases)})")


def poison():
    checks = []

    def expect_prereg_error(label, mutator):
        pr = _base_prereg()
        mutator(pr)
        try:
            validate_prereg(pr)
        except PreregError:
            checks.append((label, True, ""))
        except Exception as ex:
            checks.append((label, False, f"wrong exception {type(ex).__name__}: {ex}"))
        else:
            checks.append((label, False, "accepted poison"))

    expect_prereg_error("placeholder", lambda p: p.__setitem__("h_roster_evidence", "TBD later"))
    expect_prereg_error("placeholder_evidence", lambda p: p["channels"][0].__setitem__("evidence", "<<填：x>>"))
    expect_prereg_error("team_slug_h_roster", lambda p: p.__setitem__("h_roster", ["org/team"]))
    expect_prereg_error("unknown_loss_channel", lambda p: p.__setitem__("channel_loss_events", [{"date": "2026-01-02", "channel": "nope", "delta_used": 1.0, "evidence": "x"}]))
    expect_prereg_error("loss_out_of_window", lambda p: p.__setitem__("channel_loss_events", [{"date": "2026-01-03", "channel": "ch1", "delta_used": 1.0, "evidence": "x"}]))
    expect_prereg_error("loss_delta_mismatch", lambda p: p.__setitem__("channel_loss_events", [{"date": "2026-01-02", "channel": "ch1", "delta_used": 9.0, "evidence": "x"}]))
    expect_prereg_error("duplicate_loss", lambda p: p.__setitem__("channel_loss_events", [
        {"date": "2026-01-01", "channel": "ch1", "delta_used": 1.0, "evidence": "x"},
        {"date": "2026-01-02", "channel": "ch1", "delta_used": 1.0, "evidence": "x"},
    ]))
    expect_prereg_error("missing_independence", lambda p: p.pop("independent_offline_copy"))
    expect_prereg_error("nonpositive_budget_rate", lambda p: p.__setitem__("r_rate", 0))
    expect_prereg_error("t1_after_as_of", lambda p: p.__setitem__("t1", "2026-01-03"))

    # data-level poison must raise DataFetchError, not silently continue
    def expect_data_error(label, fn):
        try:
            fn()
        except DataFetchError:
            checks.append((label, True, ""))
        except Exception as ex:
            checks.append((label, False, f"wrong exception {type(ex).__name__}: {ex}"))
        else:
            checks.append((label, False, "did not fail"))

    def p_timeline_raise():
        pulls = [_mk_pr(1, "out", "2026-01-01T01:00:00Z", closed_at="2026-01-01T02:00:00Z")]
        collect_evaluation(_base_prereg(), FakeAPI(pulls=pulls, fail_paths={"/issues/1/timeline"}))

    def p_merged_by_none():
        pulls = [_mk_pr(2, "out", "2026-01-01T01:00:00Z", merged=True, merged_at="2026-01-01T02:00:00Z", closed_at="2026-01-01T02:00:00Z")]
        collect_evaluation(_base_prereg(), FakeAPI(pulls=pulls, details={2: _mk_detail(2, None)}))

    def p_closed_without_timeline():
        pulls = [_mk_pr(3, "out", "2026-01-01T01:00:00Z", closed_at="2026-01-01T02:00:00Z")]
        collect_evaluation(_base_prereg(), FakeAPI(pulls=pulls, timelines={3: []}))

    expect_data_error("timeline_api_error", p_timeline_raise)
    expect_data_error("merged_by_null", p_merged_by_none)
    expect_data_error("close_missing_event", p_closed_without_timeline)

    failed = [c for c in checks if not c[1]]
    for label, ok, msg in checks:
        print(("PASS " if ok else "FAIL ") + label + ("" if ok else " :: " + msg))
    if failed:
        raise SystemExit(f"POISON FAILED: {len(failed)}/{len(checks)}")
    print(f"POISON OK ({len(checks)}/{len(checks)})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prereg", help="预注册包 JSON")
    ap.add_argument("--out", help="输出目录")
    ap.add_argument("--selftest", action="store_true", help="运行离线自测")
    ap.add_argument("--poison", action="store_true", help="运行毒化/拒收用例")
    args = ap.parse_args()

    if args.selftest:
        selftest()
        return
    if args.poison:
        poison()
        return
    if not args.prereg or not args.out:
        ap.error("--prereg 与 --out 必须同时给出（或使用 --selftest / --poison）")

    pr = load_prereg(args.prereg)
    token = os.environ.get("GITHUB_TOKEN", "") or os.environ.get("GH_TOKEN", "")
    api = GitHubAPI(token)
    result = evaluate_with_file_hash(pr, api, args.prereg)

    os.makedirs(args.out, exist_ok=True)
    outp = os.path.join(args.out, "C6_verdict_result.json")
    with open(outp, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    summary = {
        "verdict": result["verdict"],
        "reason": result["reason"],
        "n_pos": result["n_pos"],
        "result": outp,
        "inputs_sha256": result["inputs_sha256"],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()