#!/usr/bin/env python3
"""registrar_presence.py -- 把"注册员失联"从散文条款变成机器探针。

继任文档里写的是"若长期无活动，则由某人报警"。散文的问题不是写得不好，是没有人会去数。
这个探针只做一件事：数上次活动到现在的天数，超过阈值就把 registrar_status 置为 lapsed，
写进一个公开状态文件。它不判断"该不该换人"，只保证"该被看见的那一天会被看见"。

活动口径：`git log -1 --format=%cI`（本地克隆）；没有 .git 时退回到最近一次改动的文件 mtime。
`--as-of` 用来做反事实测试（模拟"三十天后"），不给参数就用今天。

用法：
  python tools/registrar_presence.py --root .                       # 只报，不写
  python tools/registrar_presence.py --root . --write data/registrar-status.json
  python tools/registrar_presence.py --root . --as-of 2027-01-20    # 模拟失联
  python tools/registrar_presence.py --selftest
"""
import argparse
import datetime as dt
import json
import os
import subprocess
import sys


def last_activity(root):
    try:
        out = subprocess.run(["git", "-C", root, "log", "-1", "--format=%cI"],
                             capture_output=True, text=True, timeout=20)
        s = out.stdout.strip()
        if s:
            return s, "git-log"
    except Exception:
        pass
    newest = None
    for dp, _, fs in os.walk(root):
        for f in fs:
            p = os.path.join(dp, f)
            try:
                m = os.path.getmtime(p)
            except OSError:
                continue
            if newest is None or m > newest:
                newest = m
    if newest is None:
        return None, "none"
    return dt.datetime.fromtimestamp(newest, dt.timezone.utc).isoformat(), "mtime"


def evaluate(root, as_of, max_idle):
    last, src = last_activity(root)
    if not last:
        return {"checked_at": as_of, "last_activity": None, "idle_days": None,
                "status": "unknown", "source": src}
    t_last = dt.datetime.fromisoformat(last.replace("Z", "+00:00"))
    t_now = dt.datetime.fromisoformat(as_of)
    if t_now.tzinfo is None:
        t_now = t_now.replace(tzinfo=dt.timezone.utc)
    idle = (t_now - t_last).total_seconds() / 86400.0
    status = "lapsed" if idle > max_idle else "present"
    return {"checked_at": as_of, "last_activity": last, "idle_days": round(idle, 2),
            "max_idle_days": max_idle, "status": status, "source": src}


def selftest():
    ok = True
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    far = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=40)).isoformat()
    # 现场判断：现在必然是 present（阈值 30 天）
    a = evaluate(".", now, 30)
    if a["status"] != "present":
        ok = False
        print("  FAIL live evaluation says %s (last=%s)" % (a["status"], a["last_activity"]))
    else:
        print("  PASS live evaluation -> present (idle %.2f days)" % a["idle_days"])
    # 反事实：把时钟拨到 40 天后，必须 lapsed
    b = evaluate(".", far, 30)
    if b["status"] != "lapsed":
        ok = False
        print("  FAIL simulated lapse not detected")
    else:
        print("  PASS simulated lapse -> lapsed (idle %.2f days)" % b["idle_days"])
    print("SELFTEST " + ("PASSED" if ok else "BROKEN"))
    return 0 if ok else 7


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--as-of", default=None)
    ap.add_argument("--max-idle-days", type=float, default=30.0)
    ap.add_argument("--write", default=None)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    as_of = a.as_of or dt.datetime.now(dt.timezone.utc).isoformat()
    r = evaluate(os.path.abspath(a.root), as_of, a.max_idle_days)
    print(json.dumps(r, ensure_ascii=False, indent=1))
    if a.write:
        p = a.write if os.path.isabs(a.write) else os.path.join(os.path.abspath(a.root), a.write)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        json.dump(r, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("written " + p)
    print("RESULT: REGISTRAR " + r["status"].upper())
    return 0 if r["status"] == "present" else (3 if r["status"] == "lapsed" else 1)


if __name__ == "__main__":
    sys.exit(main())
