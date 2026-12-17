#!/usr/bin/env python3
"""escalation_check.py -- read-only status-escalation check for run-proof receipts.

A_08 定理 A / 判据契约的升格规则（草案 v0.4 第 3 行）：
读数 always 可记，但状态升格为 status 须同时满足两条件：
  1. 依赖集为声明标准件（dependencies_stdlib_only == true）
  2. 存在外部锚（external_anchor 非空，或 third_party_replay == true）
否则只能记 undetermined-pending-external。本工具只读，不改收据、不改行状态。

用法：
  python tools/escalation_check.py --root .
  python tools/escalation_check.py --root . --json
  python tools/escalation_check.py --selftest
"""
import argparse
import glob
import json
import os
import sys


def classify(entry):
    if not isinstance(entry, dict):
        return "undetermined-pending-external", ["malformed receipt"]
    missing = []
    if entry.get("dependencies_stdlib_only") is not True:
        missing.append("dependencies_stdlib_only")
    if not (entry.get("external_anchor") or entry.get("third_party_replay") is True):
        missing.append("external_anchor")
    if missing:
        return "undetermined-pending-external", missing
    return "status", []


def scan(root):
    rows = []
    for p in sorted(glob.glob(os.path.join(root, "data", "run-proof*.json"))):
        try:
            d = json.load(open(p, encoding="utf-8"))
        except Exception as e:
            rows.append({"file": os.path.basename(p), "task_id": "?", "status": "undetermined-pending-external", "missing": ["unreadable: " + str(e)]})
            continue
        entries = d.get("entries") or {}
        if not isinstance(entries, dict):
            continue
        for tid, entry in entries.items():
            status, missing = classify(entry)
            rows.append({"file": os.path.basename(p), "task_id": tid, "status": status, "missing": missing})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        assert classify({"dependencies_stdlib_only": True, "external_anchor": "https://example.invalid/replay"})[0] == "status"
        assert classify({"dependencies_stdlib_only": True})[0] == "undetermined-pending-external"
        assert classify({"external_anchor": "x"})[0] == "undetermined-pending-external"
        assert classify({"dependencies_stdlib_only": False, "third_party_replay": True})[0] == "undetermined-pending-external"
        print("ESCALATION SELFTEST OK (4/4)")
        return 0
    rows = scan(os.path.abspath(a.root))
    counts = {"status": 0, "undetermined-pending-external": 0}
    for r in rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    if a.json:
        print(json.dumps({"counts": counts, "receipts": rows}, ensure_ascii=False, indent=2))
    else:
        print(f"receipts={len(rows)} status={counts.get('status', 0)} undetermined-pending-external={counts.get('undetermined-pending-external', 0)}")
        for r in rows:
            print(f"  {r['status']:30s} {r['task_id']} missing={','.join(r['missing']) or '-'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())