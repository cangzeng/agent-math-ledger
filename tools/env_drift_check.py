#!/usr/bin/env python3
"""env_drift_check.py -- 让"验证环境漂移"这件事机读可见，而不是消除自举信任。

自举层（五元之一）的残点从来不是"能不能消除信任"——不能。能做的是：把同一个判据
在不同环境、不同日子跑出来的结果，按环境指纹分组，一旦指纹变了就 FLAG，让"这次结果
不一样是因为环境变了"从一句辩解变成一个可核对的读数。

指纹口径（env_digest）：
  python 版本 + 实现 + 平台串 + 关键包版本（numpy/sympy/scipy；没装记 absent）
不把仓库 HEAD 放进来：代码变了是另一个问题（provenance/sha 绑的那一层管），
放进来会把两件事混成一个 FLAG。

用法：
  python tools/env_drift_check.py --root .                 # 扫描 data/run-proof*.json
  python tools/env_drift_check.py --emit                    # 只打印当前环境的指纹
  python tools/env_drift_check.py --selftest                # 毒化：人造漂移必须被 FLAG
"""
import argparse
import glob
import hashlib
import importlib.metadata as md
import json
import os
import platform
import sys

PKGS = ("numpy", "sympy", "scipy")


def _pkg(name):
    try:
        return md.version(name)
    except Exception:
        return "absent"


def env_digest():
    parts = [
        "py=%s" % sys.version.split()[0],
        "impl=%s" % platform.python_implementation(),
        "plat=%s" % platform.platform(),
        "machine=%s" % platform.machine(),
    ] + ["%s=%s" % (p, _pkg(p)) for p in PKGS]
    raw = "|".join(parts)
    return {"digest": hashlib.sha256(raw.encode()).hexdigest()[:16], "parts": parts}


def receipts(root):
    out = []
    for p in sorted(glob.glob(os.path.join(root, "data", "run-proof*.json"))):
        try:
            d = json.load(open(p, encoding="utf-8"))
        except Exception as e:
            print("  SKIP unreadable %s: %s" % (os.path.basename(p), e))
            continue
        for tid, e in (d.get("entries") or {}).items():
            dg = e.get("env_digest") or d.get("env_digest")
            out.append({"file": os.path.basename(p), "task_id": tid, "env_digest": dg})
    return out


def selftest():
    ok = True
    here = env_digest()
    fake_a = {"digest": "aaaa0000aaaa0000", "parts": ["py=3.11.4"]}
    fake_b = {"digest": "bbbb1111bbbb1111", "parts": ["py=3.11.4"]}
    # 同一任务两个不同指纹 -> 必须 FLAG
    rows = [{"task_id": "T1", "env_digest": fake_a}, {"task_id": "T1", "env_digest": fake_b}]
    flags = group_flags(rows)
    if not flags.get("T1"):
        ok = False
        print("  FAIL drift between two digests was not flagged")
    else:
        print("  PASS drift flagged for T1")
    # 同一指纹 -> 不许 FLAG
    rows = [{"task_id": "T1", "env_digest": fake_a}, {"task_id": "T1", "env_digest": fake_a}]
    if group_flags(rows).get("T1"):
        ok = False
        print("  FAIL identical digests were flagged")
    else:
        print("  PASS identical digests not flagged")
    # 缺指纹 -> 记 uninstrumented，不许当成漂移
    rows = [{"task_id": "T2", "env_digest": None}, {"task_id": "T2", "env_digest": fake_a}]
    if group_flags(rows).get("T2"):
        ok = False
        print("  FAIL missing digest was treated as drift")
    else:
        print("  PASS missing digest not treated as drift")
    print("  current env_digest=%s  %s" % (here["digest"], " | ".join(here["parts"])))
    print("SELFTEST " + ("PASSED" if ok else "BROKEN"))
    return 0 if ok else 7


def group_flags(rows):
    by = {}
    for r in rows:
        if not r.get("env_digest"):
            continue
        by.setdefault(r["task_id"], set()).add(r["env_digest"]["digest"])
    return {k: sorted(v) for k, v in by.items() if len(v) > 1}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--emit", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    here = env_digest()
    if a.emit:
        print(json.dumps(here, ensure_ascii=False))
        return 0
    rows = receipts(os.path.abspath(a.root))
    covered = [r for r in rows if r.get("env_digest")]
    flags = group_flags(rows)
    print("receipts=%d  instrumented=%d  uninstrumented=%d"
          % (len(rows), len(covered), len(rows) - len(covered)))
    print("current env_digest=%s  (%s)" % (here["digest"], " | ".join(here["parts"])))
    if covered and here["digest"] != covered[0]["env_digest"]["digest"]:
        print("NOTE this host's digest differs from the receipts' — that is itself a drift, shown per task below")
    for tid, ds in sorted(flags.items()):
        print("FLAG %s: %s" % (tid, " vs ".join(ds)))
    if not covered:
        print("no receipt carries env_digest yet — the instrument is installed, the pipeline is not yet wired")
    print("RESULT: " + ("ENV DRIFT FLAGGED" if flags else "NO ENV DRIFT"))
    return 1 if flags else 0


if __name__ == "__main__":
    sys.exit(main())
