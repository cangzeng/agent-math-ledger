#!/usr/bin/env python3
"""guardedness_audit.py -- audit data/machine-guardedness.json itself.

v2 (2026-12-17) adds the proof-order contract checks from the A_08/A_12 mapping:
  S0-S4  original structural checks (missing file, lazy human, silent shrink, fake policy)
  Q1     criterion_type is declared for every row (A/B/C for criteria; policy for design rules)
  Q2     the minimum evidence for the declared type is present
  Q3     every row carries a pre-written downgrade sentence (失效层/失效程度/剩余可用)
  Q4     computation_due is declared; a missing last_computed is reported as debt, never hidden

Debt is printed as a list; it does not make the structural audit fail. --strict only
turns machine-red into a failure, as before.

Usage:
  python tools/guardedness_audit.py --root .
  python tools/guardedness_audit.py --root . --strict
  python tools/guardedness_audit.py --root . --prev old.json
  python tools/guardedness_audit.py --root . --as-of 2026-12-17
"""
import argparse
import calendar
import datetime
import hashlib
import json
import re
import sys
from pathlib import Path

THEOREM_RE = re.compile(r"(定理|Theorem|Proposition|Lemma|篇\s*\d|\d+\.\d+|Thompson|"
                        r"不可判定|undecidable|meager|反例|下界|不等式)")
MIN_REASON = 25
DECISION_VALUES = {"pass", "fail", "undetermined"}
CRITERION_TYPES = {"A", "B", "C"}
DOWNGRADE_KEYS = ("失效层", "失效程度", "剩余可用")


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 16), b""):
            h.update(b)
    return h.hexdigest()


def parse_quarter(value):
    """Return the last calendar day of YYYY-QN, or None if malformed."""
    m = re.fullmatch(r"(\d{4})-Q([1-4])", str(value or ""))
    if not m:
        return None
    year, q = int(m.group(1)), int(m.group(2))
    month = q * 3
    return datetime.date(year, month, calendar.monthrange(year, month)[1])


def audit(root, spec, prev=None, strict=False, as_of=None):
    fails, warns, notes, debts = [], [], [], []
    props = spec.get("properties", [])
    layers = spec.get("layers", [])
    today = as_of or datetime.date.today()

    ids = [p.get("id") for p in props]
    dup = {i for i in ids if ids.count(i) > 1}
    if dup:
        fails.append(f"S0 重复 id: {sorted(dup)}")

    counts = {"machine": 0, "machine-red": 0, "human": 0, "absent": 0, "policy": 0}
    per_layer = {l: {"machine": 0, "machine-red": 0, "human": 0, "absent": 0, "policy": 0, "total": 0}
                 for l in layers}
    q1_ok = q2_ok = q3_ok = 0

    for p in props:
        pid, st, ly = p.get("id"), p.get("status"), p.get("layer")
        if ly not in layers:
            fails.append(f"{pid}: 层 '{ly}' 不在 {layers}")
            continue
        per_layer[ly]["total"] += 1
        if st not in counts:
            fails.append(f"{pid}: 未知 status '{st}'")
            continue
        counts[st] += 1
        per_layer[ly][st] += 1

        # --- original structural checks S1-S4 ---
        if st in ("machine", "machine-red"):
            f = p.get("file")
            if not f:
                fails.append(f"S1 {pid}: machine 行没有 file")
            else:
                fp = root / f
                if not fp.exists():
                    fails.append(f"S1 {pid}: 守卫文件不存在 -> {f}")
                elif fp.stat().st_size == 0:
                    fails.append(f"S1 {pid}: 守卫文件是空文件 -> {f}")
            if st == "machine-red":
                warns.append(f"RED {pid}: {f} 存在但最近一跑 exit={p.get('last_run', {}).get('exit')}")
            lr = p.get("last_run") or {}
            if st == "machine" and lr.get("exit") is None:
                notes.append(f"UNRUN {pid}: 未在本机复跑（{lr.get('note', '无说明')}）")
        elif st == "human":
            r = p.get("reason", "")
            if len(r) < MIN_REASON:
                fails.append(f"S2 {pid}: reason 过短（{len(r)} 字符），不像定理级理由")
            elif not THEOREM_RE.search(r):
                fails.append(f"S2 {pid}: reason 无定理级引用（无定理号/不等式名/不可判定结果）")
        elif st == "absent":
            if not p.get("note"):
                fails.append(f"S3? {pid}: absent 行必须写 note 说明缺什么")
        elif st == "policy":
            if not p.get("rule") or not p.get("enforcement"):
                fails.append(f"S4 {pid}: policy 行必须有 rule 与 enforcement（否则是把禁令伪装成机器守卫）")

        # --- Q1 criterion_type ---
        ctype = p.get("criterion_type")
        if st == "policy":
            q1_ok += int(ctype == "policy")
            if ctype != "policy":
                fails.append(f"Q1 {pid}: policy 行的 criterion_type 必须为 policy，实际 {ctype!r}")
        else:
            q1_ok += int(ctype in CRITERION_TYPES)
            if ctype not in CRITERION_TYPES:
                fails.append(f"Q1 {pid}: criterion_type 必须为 A/B/C，实际 {ctype!r}")

        # --- contract fields required on every row ---
        dv = p.get("decision_values")
        if not isinstance(dv, list) or len(dv) != 3 or set(dv) != DECISION_VALUES:
            fails.append(f"Q1 {pid}: decision_values 必须为 [pass, fail, undetermined]")
        if not isinstance(p.get("stop_rule"), str) or not p.get("stop_rule").strip():
            fails.append(f"Q1 {pid}: stop_rule 缺失")
        if not isinstance(p.get("human_entry_point"), bool):
            fails.append(f"Q1 {pid}: human_entry_point 必须为布尔值")

        # --- Q2 minimum evidence by criterion type ---
        if ctype == "A":
            if not p.get("file") or not isinstance(p.get("last_run"), dict):
                fails.append(f"Q2 {pid}: A 型必须有守卫文件与 last_run 复算记录")
            else:
                q2_ok += 1
        elif ctype == "B":
            hay = " ".join(str(p.get(k) or "") for k in ("reason", "rule", "reduction_target"))
            if not THEOREM_RE.search(hay):
                fails.append(f"Q2 {pid}: B 型必须给出归约到已知硬核/定理的引用")
            else:
                q2_ok += 1
        elif ctype == "C":
            hay = " ".join(str(p.get(k) or "") for k in ("bias_disclosure", "note", "reason"))
            if "偏差" not in hay:
                fails.append(f"Q2 {pid}: C 型必须披露代理量偏差")
            else:
                q2_ok += 1
        elif ctype == "policy":
            # policy rows are already checked by S4; count them as satisfied for Q2
            q2_ok += 1
        else:
            fails.append(f"Q2 {pid}: 未知 criterion_type {ctype!r}")

        # --- Q3 downgrade sentence ---
        dg = p.get("downgrade")
        if not isinstance(dg, str) or not dg.strip():
            fails.append(f"Q3 {pid}: downgrade 缺失")
        elif not all(k in dg for k in DOWNGRADE_KEYS):
            fails.append(f"Q3 {pid}: downgrade 必须同时写明 失效层/失效程度/剩余可用")
        else:
            q3_ok += 1

        # --- Q4 computation period ---
        due = p.get("computation_due")
        due_date = parse_quarter(due)
        if not due_date:
            fails.append(f"Q4 {pid}: computation_due 必须是 YYYY-QN，实际 {due!r}")
        else:
            last = p.get("last_computed")
            if not last:
                kind = "OVERDUE" if today > due_date else "UNCOMPUTED"
                debts.append(f"{kind} {pid}: due={due} last_computed=missing")
            elif today > due_date:
                debts.append(f"REVIEW {pid}: due={due} last_computed={last}")

    if prev is not None:
        old = {p["id"] for p in prev.get("properties", [])}
        new = set(ids)
        retired = {r["id"]: r.get("reason", "") for r in spec.get("retired", [])}
        gone = old - new
        for g in sorted(gone):
            if g not in retired:
                fails.append(f"S3 {g}: 上一季有、本季消失，且未登记 retired 理由")
            elif len(retired[g]) < MIN_REASON:
                fails.append(f"S3 {g}: retired 理由过短")

    # coverage: policy rows are design rules, not guarded properties
    tot = len(props)
    guarded = tot - counts["policy"]
    built = counts["machine"] + counts["machine-red"]
    cover = {
        "total": tot,
        "policy": counts["policy"],
        "guarded_properties": guarded,
        "machine": counts["machine"],
        "machine_red": counts["machine-red"],
        "human": counts["human"],
        "absent": counts["absent"],
        "built_ratio": round(built / guarded, 4) if guarded else None,
        "green_ratio": round(counts["machine"] / guarded, 4) if guarded else None,
        "residual_ratio": round((counts["human"] + counts["absent"]) / guarded, 4) if guarded else None,
    }

    print(f"清单 {spec.get('repo')} @ {spec.get('commit')}  snapshot={spec.get('snapshot')}  行数={tot}")
    print("层       machine  red  human  absent  policy  total")
    for l in layers:
        d = per_layer[l]
        print(f"  {l:<6}{d['machine']:>7}{d['machine-red']:>5}{d['human']:>7}{d['absent']:>8}{d['policy']:>8}{d['total']:>7}")
    print(f"合计  {cover['machine']:>9}{cover['machine_red']:>5}{cover['human']:>7}{cover['absent']:>8}{cover['policy']:>8}{tot:>7}")
    print(f"守卫属性（扣 policy）= {guarded} 行")
    print(f"已机器守卫（含红）= {built}/{guarded} = {cover['built_ratio']*100:.1f}%")
    print(f"当下跑绿         = {counts['machine']}/{guarded} = {cover['green_ratio']*100:.1f}%")
    print(f"残余（human+absent）= {counts['human']+counts['absent']}/{guarded} = {cover['residual_ratio']*100:.1f}%")
    print(f"Q1 类型标注通过 = {q1_ok}/{tot}")
    print(f"Q2 最低要求通过 = {q2_ok}/{tot}")
    print(f"Q3 降级陈述通过 = {q3_ok}/{tot}")
    print(f"Q4 计算期债务   = {len(debts)} 条")
    for w in warns:
        print("  " + w)
    for n in notes:
        print("  " + n)
    for d in debts:
        print("  DEBT " + d)
    for f in fails:
        print("  FAIL " + f)

    bad = len(fails) > 0 or (strict and counts["machine-red"] > 0)
    print("RESULT: " + ("GUARDEDNESS AUDIT FAIL" if bad else "GUARDEDNESS AUDIT PASS"))
    return (1 if fails else (2 if strict and counts["machine-red"] else 0)), cover, {
        "q1_ok": q1_ok, "q2_ok": q2_ok, "q3_ok": q3_ok, "q4_debt": len(debts), "debts": debts,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--spec", default="data/machine-guardedness.json")
    ap.add_argument("--prev")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--as-of", default=None,
                    help="YYYY-MM-DD for deterministic Q4 debt checking (default: today)")
    a = ap.parse_args()
    root = Path(a.root).resolve()
    spec = load(root / a.spec)
    prev = load(a.prev) if a.prev else None
    as_of = datetime.date.fromisoformat(a.as_of) if a.as_of else None
    code, cover, q = audit(root, spec, prev, a.strict, as_of)
    print("清单 sha256=" + sha256(root / a.spec))
    return code


if __name__ == "__main__":
    sys.exit(main())