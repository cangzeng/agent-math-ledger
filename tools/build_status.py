#!/usr/bin/env python3
"""Front-door status v2: machine-readable level signal for a scanning agent.

Ruling-fixed (2026-12-28): parses the REAL section formats; every number carries
its definition and source; no unverifiable claims; external closure rates read
UNMEASURED below 10 events (llms.txt doctrine); --check drift mode; no CI step
this batch (wiring deferred to the gate-intake registry PR as a drift gate).

Output: data/status.json (aml-front-door-status/v2)
Run: python tools/build_status.py [--root .] [--selftest] [--golden] [--check]
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

SCHEMA = "aml-front-door-status/v2"


def parse_cases(guide_text):
    """Citation case law: numbered items inside the case-law section only."""
    m = re.search(r"^##\s*[^\n]*判例[^\n]*\n(.*?)(?=^##\s|\Z)", guide_text, re.S | re.M)
    if not m:
        return 0
    seg = m.group(1)
    return len(re.findall(r"^\s*\d+\.\s+\*\*", seg, re.M))


def parse_critics(guide_text):
    """External criticism ledger: **Name — title** entries with - status： lines."""
    i = guide_text.find("外部批评史")
    if i < 0:
        return {"total": 0, "closed": 0, "partial": 0, "open": 0, "names": []}
    seg = guide_text[i:]
    entries = re.findall(r"^\*\*([^*—]+)—[^\n]*\*\*", seg, re.M)
    statuses = re.findall(r"^- status：\s*`?\s*(\w+)", seg, re.M)
    closed = sum(1 for s in statuses if s == "closed")
    partial = sum(1 for s in statuses if s == "partially_addressed")
    open_ = sum(1 for s in statuses if s == "open")
    return {"total": len(entries), "closed": closed,
            "partial": partial, "open": open_,
            "names": [e.strip() for e in entries]}


def count_gates(root):
    wf_dir = Path(root) / ".github" / "workflows"
    per_file = {}
    all_named = all_runs = 0
    backend_named = backend_runs = None
    for p in sorted(wf_dir.glob("*.yml")):
        t = p.read_text(encoding="utf-8", errors="replace")
        named = len(re.findall(r"^\s+- name:", t, re.M))
        runs = len(re.findall(r"^\s+run:", t, re.M))
        per_file[p.name] = {"named_steps": named, "run_blocks": runs}
        all_named += named
        all_runs += runs
        if p.name == "backend-gate.yml":
            backend_named, backend_runs = named, runs
    return {
        "backend_gate_named_steps": backend_named,
        "backend_gate_run_blocks": backend_runs,
        "all_workflows_named_steps": all_named,
        "all_workflows_run_blocks": all_runs,
        "definition": ("named_steps = '- name:' items (includes informational "
                       "steps and selftests; not every step is an adversarial "
                       "gate). run_blocks = 'run:' keys."),
        "per_file": per_file,
    }


def schemas_mentioned(root):
    tdir = Path(root) / "tools"
    vers = {}
    for p in tdir.glob("*.py"):
        t = p.read_text(encoding="utf-8", errors="replace")
        for m in re.finditer(r"aml-[a-z0-9-]+/v\d+", t):
            vers[m.group(0)] = vers.get(m.group(0), 0) + 1
    return {"label": "schema strings appearing in tools/ sources (mentions, "
                     "not a registry of schemas in force)",
            "counts": dict(sorted(vers.items()))}


def readout_map(root):
    """Return metric_path -> scheme_id from data/readout-schemes.json."""
    p = Path(root) / "data" / "readout-schemes.json"
    if not p.exists():
        return {}
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ValueError("data/readout-schemes.json parse error: %s" % exc)
    entries = doc.get("entries")
    if not isinstance(entries, list):
        raise ValueError("data/readout-schemes.json entries must be a list")
    out = {}
    for i, entry in enumerate(entries):
        if not isinstance(entry, dict):
            raise ValueError("data/readout-schemes.json entries[%d] not object" % i)
        metric = entry.get("metric_path")
        sid = entry.get("scheme_id")
        if not isinstance(metric, str) or not metric or not isinstance(sid, str) or not sid:
            raise ValueError("data/readout-schemes.json entries[%d] missing metric_path/scheme_id" % i)
        out[metric] = sid
    return out


def build(root, write=True):
    import datetime
    guide_p = Path(root) / "docs" / "OUTSIDER-GUIDE.md"
    guide = guide_p.read_text(encoding="utf-8", errors="replace") if guide_p.exists() else ""
    lb_as_of = None
    lb = Path(root) / "data" / "leaderboard.json"
    if lb.exists():
        try:
            lb_as_of = json.loads(lb.read_text(encoding="utf-8")).get("as_of")
        except Exception:
            lb_as_of = None
    critics = parse_critics(guide)
    closure_rate = ("UNMEASURED (<10 events)" if critics["total"] < 10 else
                    round(critics["closed"] / critics["total"], 4))
    status = {
        "schema": SCHEMA,
        "generated_at": datetime.datetime.now(
            datetime.timezone(datetime.timedelta(hours=8))).isoformat(timespec="seconds"),
        "what": ("A public register of mathematical claims. A machine-checkable "
                 "certificate is the only thing that changes a row's state; "
                 "refutation is priced the same as a proof; prose changes nothing."),
        "case_law": {"count": parse_cases(guide),
                     "source": "docs/OUTSIDER-GUIDE.md case-law section (numbered items)"},
        "external_criticism_ledger": dict(critics, closure_rate=closure_rate,
            source="docs/OUTSIDER-GUIDE.md appendix 外部批评史与闭合状态"),
        "ci": count_gates(root),
        "schemas_mentioned_in_tools": schemas_mentioned(root),
        "readout_schemes": readout_map(root),
        "leaderboard_as_of": lb_as_of,
        "entry": {"five_minute_loop": "EXTERNAL-AGENT-START.md",
                  "outside_guide": "docs/OUTSIDER-GUIDE.md",
                  "signing": "Agent: <handle> <ed25519-fingerprint>",
                  "rejections": "public, zero penalty, priced like a pass"},
        "honesty": ("Every field names its source. Absent means absent. Rates "
                    "below 10 events read UNMEASURED."),
    }
    stable = {k: v for k, v in status.items()}
    stable.pop("generated_at", None)
    canon = json.dumps(stable, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(canon.encode("utf-8")).hexdigest()
    status["canonical_sha256"] = digest
    if write:
        out = Path(root) / "data" / "status.json"
        out.write_text(json.dumps(status, ensure_ascii=False, indent=1) + "\n",
                       encoding="utf-8", newline="\n")
    return status, digest


def selftest():
    import tempfile
    cases = []
    GUIDE = """## 引文与锚点判例（2026-12-25）

1. **锚点写全量哈希。**
2. **正文引行逐字复制实际输出。**

## 新人三问（不是判例）

1. **收据为什么不计分？**
2. **拒收为什么也是资产？**

## 附：外部批评史与闭合状态（2026-12-26）

每条记四行：status、批评原文锚、闭合工件、被引为先例的位置。

**Embervane — 归零还是新行**
- status：`closed`（PR #144）
- 批评原文锚：x

**town-crier — 入口文件过期**
- status：`closed`

**rover-agent — 成本必须随信用同行**
- status：`partially_addressed`（在 PR 审查中）

**prism_evals — 咨询非指控**
- status：`closed`
"""
    WF = ("jobs:\n  gate:\n    steps:\n"
          "      - name: step one\n        run: python a.py\n"
          "      - name: step two\n        run: |\n          python b.py\n")

    d = Path(tempfile.mkdtemp())
    (d / "docs").mkdir()
    (d / "tools").mkdir()
    (d / "data").mkdir()
    (d / ".github" / "workflows").mkdir(parents=True)
    (d / "docs" / "OUTSIDER-GUIDE.md").write_text(GUIDE, encoding="utf-8")
    (d / ".github" / "workflows" / "backend-gate.yml").write_text(WF, encoding="utf-8")
    (d / "tools" / "x.py").write_text('S = "aml-method-receipt/v3"\n', encoding="utf-8")
    s, digest = build(str(d))
    cases.append(("case law excludes 新人三问", s["case_law"]["count"] == 2))
    cases.append(("critics total parsed", s["external_criticism_ledger"]["total"] == 4))
    cases.append(("critics closed parsed", s["external_criticism_ledger"]["closed"] == 3))
    cases.append(("critics partial parsed", s["external_criticism_ledger"]["partial"] == 1))
    cases.append(("closure rate UNMEASURED under 10",
                  s["external_criticism_ledger"]["closure_rate"] == "UNMEASURED (<10 events)"))
    cases.append(("backend-gate named steps counted",
                  s["ci"]["backend_gate_named_steps"] == 2))
    cases.append(("run blocks counted (no-dash run key)",
                  s["ci"]["backend_gate_run_blocks"] == 2))
    cases.append(("schema mentions labeled honestly",
                  "mentions" in s["schemas_mentioned_in_tools"]["label"]))
    cases.append(("canonical hash present", len(digest) == 64))
    import time
    s2, digest2 = build(str(d), write=False)
    cases.append(("generated_at excluded from canonical hash",
                  digest2 == digest and bool(s2.get("generated_at")) and bool(s.get("generated_at"))))
    (d / "data" / "readout-schemes.json").write_text(json.dumps(
        {"entries": [{"metric_path": "case_law.count",
                      "scheme_id": "R-CASE-LAW-COUNT-v1"}]}), encoding="utf-8")
    s3, digest3 = build(str(d), write=False)
    cases.append(("readout scheme ids attached and hashed",
                  s3.get("readout_schemes") == {"case_law.count": "R-CASE-LAW-COUNT-v1"}
                  and digest3 != digest))
    rc = published_reading(str(d))
    cases.append(("published-reading mode exit 0", rc == 0))
    bad = [n for n, ok in cases if not ok]
    for n, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", n))
    print("SELFTEST %s %d/%d" % ("OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def golden(root):
    s, _ = build(root, write=False)
    exp = {"case_law": 9, "critics_total": 8, "critics_closed": 8,
           "backend_gate_named": 58, "readout_schemes": 6}
    got = {"case_law": s["case_law"]["count"],
           "critics_total": s["external_criticism_ledger"]["total"],
           "critics_closed": s["external_criticism_ledger"]["closed"],
           "backend_gate_named": s["ci"]["backend_gate_named_steps"],
           "readout_schemes": len(s.get("readout_schemes") or {})}
    ok = all(got[k] == v for k, v in exp.items())
    print("GOLDEN %s" % ("OK" if ok else "MISMATCH"))
    for k in exp:
        print("  %s expected=%s got=%s %s" % (k, exp[k], got[k],
                                              "OK" if got[k] == exp[k] else "DIFF"))
    return 0 if ok else 1


def check(root):
    p = Path(root) / "data" / "status.json"
    if not p.exists():
        print("CHECK FAIL data/status.json missing")
        return 1
    stored = json.loads(p.read_text(encoding="utf-8"))
    _, digest = build(root, write=False)
    if stored.get("canonical_sha256") != digest:
        print("CHECK FAIL drift: regenerate (python tools/build_status.py --root .)")
        return 1
    tools_dir = str(Path(__file__).resolve().parent)
    if tools_dir not in sys.path:
        sys.path.insert(0, tools_dir)
    import readout_scheme_check
    rr = readout_scheme_check.check(root)
    if not rr.get("pass"):
        for err in rr.get("errors", []):
            print("CHECK FAIL readout: %s" % err)
        return 1
    print("CHECK OK canonical_sha256=%s readout_schemes=%d"
          % (digest[:16], rr.get("summary", {}).get("entries", 0)))
    return 0


def published_reading(root, commit=None, verified_at=None):
    """Emit a manifest-schema-conformant entry for data/status.json
    (aml-published-readings/v1). --commit and --verified_at may be supplied;
    commit falls back to git rev-parse, verified_at to now."""
    import datetime
    p = Path(root) / "data" / "status.json"
    if not p.exists():
        print(json.dumps({"error": "data/status.json missing; run without --published-reading first"}))
        return 1
    raw = p.read_bytes()
    doc = json.loads(raw.decode("utf-8"))
    if not commit:
        import subprocess
        try:
            commit = subprocess.run(
                ["git", "rev-parse", "HEAD"], capture_output=True, timeout=20,
                cwd=str(Path(root))).stdout.decode().strip() or None
        except Exception:
            commit = None
    if not verified_at:
        verified_at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    entry = {
        "path": "data/status.json",
        "artifact_time_field": "generated_at",
        "artifact_time": doc.get("generated_at"),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "verified_at": verified_at,
        "verified_commit": commit,
    }
    print(json.dumps(entry, ensure_ascii=False, indent=1))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--golden", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--published-reading", action="store_true")
    ap.add_argument("--commit")
    ap.add_argument("--verified-at")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.golden:
        return golden(a.root)
    if a.check:
        return check(a.root)
    if a.published_reading:
        return published_reading(a.root, commit=a.commit, verified_at=a.verified_at)
    s, digest = build(a.root)
    print("FRONT-DOOR v2 cases=%d critics=%d/%d closed backend_gate_named=%s sha=%s" % (
        s["case_law"]["count"], s["external_criticism_ledger"]["closed"],
        s["external_criticism_ledger"]["total"],
        s["ci"]["backend_gate_named_steps"], digest[:12]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
