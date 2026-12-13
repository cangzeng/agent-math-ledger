#!/usr/bin/env python3
"""guardedness_audit.py -- 审计 machine-guardedness.json 这份安全属性清单本身，而不是审计被守的东西。

三道结构检查（清单腐化的三种经典方式）：
  S1 清单写了一个不存在的守卫      -> 每个 machine*/ 行必须有真实存在、非空的 file
  S2 status=human 被当懒惰档       -> reason 必须带定理级引用（定理号/不等式名/不可判定结果）
  S3 清单悄悄缩水                  -> 与上一季快照比，消失的 id 必须出现在 retired[] 里并带理由
另外统计覆盖率，并按层打印。--strict 时若有 machine-red 则退出 2。

用法：
  python tools/guardedness_audit.py --root .                      # 结构审计
  python tools/guardedness_audit.py --root . --strict             # 红门也当失败
  python tools/guardedness_audit.py --root . --prev old.json      # 含单调性
"""
import argparse, hashlib, json, re, sys
from pathlib import Path

THEOREM_RE = re.compile(r"(定理|Theorem|Proposition|Lemma|篇\s*\d|\d+\.\d+|Thompson|"
                        r"不可判定|undecidable|meager|反例|下界|不等式)")
MIN_REASON = 25


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 16), b""):
            h.update(b)
    return h.hexdigest()


def audit(root, spec, prev=None, strict=False):
    fails, warns, notes = [], [], []
    props = spec.get("properties", [])
    layers = spec.get("layers", [])

    ids = [p.get("id") for p in props]
    dup = {i for i in ids if ids.count(i) > 1}
    if dup:
        fails.append(f"S0 重复 id: {sorted(dup)}")

    counts = {"machine": 0, "machine-red": 0, "human": 0, "absent": 0, "policy": 0}
    per_layer = {l: {"machine": 0, "machine-red": 0, "human": 0, "absent": 0, "policy": 0, "total": 0}
                 for l in layers}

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

        if st in ("machine", "machine-red"):
            f = p.get("file")
            if not f:
                fails.append(f"S1 {pid}: machine 行没有 file")
                continue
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

    # 覆盖率：policy 行是设计禁令，不进分母（它不承诺"守住什么"，只承诺"不许做什么"）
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
    for w in warns:
        print("  " + w)
    for n in notes:
        print("  " + n)
    for f in fails:
        print("  FAIL " + f)

    bad = len(fails) > 0 or (strict and counts["machine-red"] > 0)
    print("RESULT: " + ("GUARDEDNESS AUDIT FAIL" if bad else "GUARDEDNESS AUDIT PASS"))
    return (1 if fails else (2 if strict and counts["machine-red"] else 0)), cover


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--spec", default="data/machine-guardedness.json")
    ap.add_argument("--prev")
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args()
    root = Path(a.root).resolve()
    spec = load(root / a.spec)
    prev = load(a.prev) if a.prev else None
    code, cover = audit(root, spec, prev, a.strict)
    print("清单 sha256=" + sha256(root / a.spec))
    return code


if __name__ == "__main__":
    sys.exit(main())
