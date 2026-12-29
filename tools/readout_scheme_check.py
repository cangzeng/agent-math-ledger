#!/usr/bin/env python3
"""Check the readout-scheme registry for the public front-door status.

Theory anchor (Info Coarse-Graining O, 2026-10-14; Constraint Language M,
2026-10-16; Ladder of Truncation P, 2026-10-25): a reading is an object plus a
readout scheme; the scheme (including decision window and verdict vocabulary)
is fixed before the reading is interpreted.  A failed precondition must read
NOT_EXECUTABLE/UNMEASURED, never FAIL-as-false, and an unregistered coarse
reading is not auditable.

Scope note: this tool checks the STRUCTURE and exact fine-source recount of
readout metadata.  It does not certify the semantic truth of the underlying
claim.  Its verdict vocabulary is orthogonal to aml-judge-verdict/v4
(PASS/FAIL/UNDETERMINED); neither vocabulary substitutes for the other.

Run:
  python tools/readout_scheme_check.py --root . --check
  python tools/readout_scheme_check.py --root . --check --base origin/main
  python tools/readout_scheme_check.py --selftest
"""
import argparse
import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

SCHEMA = "aml-readout-schemes/v1"
REL = "data/readout-schemes.json"
STATUS_REL = "data/status.json"
VERDICTS = ("PASS", "FAIL", "NOT_EXECUTABLE", "UNVERIFIED", "UNMEASURED")
JUDGE_VERDICT_SCHEMA = "aml-judge-verdict/v4"


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def resolve_path(obj, path):
    cur = obj
    for part in str(path).split("."):
        if not isinstance(cur, dict) or part not in cur:
            return False, None
        cur = cur[part]
    return True, cur


def valid_date_or_datetime(text):
    if not isinstance(text, str) or not text.strip():
        return False
    s = text.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        datetime.date.fromisoformat(s[:10])
        return True
    except Exception:
        return False


def parse_guide(guide_text):
    m = re.search(r"^##\s*[^\n]*判例[^\n]*\n(.*?)(?=^##\s|\Z)",
                  guide_text, re.S | re.M)
    case_law = len(re.findall(r"^\s*\d+\.\s+\*\*", m.group(1), re.M)) if m else 0
    i = guide_text.find("外部批评史")
    if i < 0:
        return {"case_law": case_law, "critics_total": 0,
                "critics_closed": 0, "critics_closure_rate": "UNMEASURED (<10 events)"}
    seg = guide_text[i:]
    entries = re.findall(r"^\*\*([^*—]+)—[^\n]*\*\*", seg, re.M)
    statuses = re.findall(r"^- status：\s*`?\s*(\w+)", seg, re.M)
    total = len(entries)
    closed = sum(1 for s in statuses if s == "closed")
    rate = ("UNMEASURED (<10 events)" if total < 10
            else round(closed / total, 4))
    return {"case_law": case_law, "critics_total": total,
            "critics_closed": closed, "critics_closure_rate": rate}


def compute_fine(root, source, status_doc, entry):
    root = Path(root)
    if source == "workflow:-name-count":
        p = root / ".github" / "workflows" / "backend-gate.yml"
        if not p.exists():
            raise ValueError("workflow source missing: %s" % p)
        return len(re.findall(r"^\s+- name:", p.read_text(encoding="utf-8", errors="replace"), re.M))
    if source == "guide:case-law-count":
        p = root / "docs" / "OUTSIDER-GUIDE.md"
        if not p.exists():
            raise ValueError("guide source missing")
        return parse_guide(p.read_text(encoding="utf-8", errors="replace"))["case_law"]
    if source == "guide:critics-total":
        p = root / "docs" / "OUTSIDER-GUIDE.md"
        if not p.exists():
            raise ValueError("guide source missing")
        return parse_guide(p.read_text(encoding="utf-8", errors="replace"))["critics_total"]
    if source == "guide:critics-closed":
        p = root / "docs" / "OUTSIDER-GUIDE.md"
        if not p.exists():
            raise ValueError("guide source missing")
        return parse_guide(p.read_text(encoding="utf-8", errors="replace"))["critics_closed"]
    if source == "guide:critics-closure-rate":
        p = root / "docs" / "OUTSIDER-GUIDE.md"
        if not p.exists():
            raise ValueError("guide source missing")
        return parse_guide(p.read_text(encoding="utf-8", errors="replace"))["critics_closure_rate"]
    if source == "tools:schema-mentions":
        vers = {}
        for p in sorted((root / "tools").glob("*.py")):
            t = p.read_text(encoding="utf-8", errors="replace")
            for m in re.finditer(r"aml-[a-z0-9-]+/v\d+", t):
                vers[m.group(0)] = vers.get(m.group(0), 0) + 1
        return dict(sorted(vers.items()))
    raise ValueError("unknown fine_source %r" % source)


def evaluate_window(entry, status_doc):
    """Return (ok, error_or_None). ok is True/False/None (none-kind)."""
    win = entry.get("decision_window")
    if not isinstance(win, dict):
        return False, "decision_window must be an object"
    kind = win.get("kind")
    if kind == "none":
        return None, None
    if kind == "minimum_denominator":
        threshold = win.get("threshold")
        if isinstance(threshold, bool) or not isinstance(threshold, int) or threshold < 0:
            return False, "minimum_denominator threshold must be a non-negative integer"
        dpath = win.get("denominator_path")
        if not isinstance(dpath, str) or not dpath:
            return False, "minimum_denominator requires denominator_path"
        found, den = resolve_path(status_doc, dpath)
        if not found or isinstance(den, bool) or not isinstance(den, (int, float)):
            return False, "denominator_path %r does not resolve to a number" % dpath
        return (den >= threshold), None
    return False, "unknown decision_window kind %r" % kind


def validate_document(root, doc, status_doc, base_doc=None):
    errs = []
    if not isinstance(doc, dict):
        return {"pass": False, "errors": ["top-level document must be an object"], "summary": {}}
    if doc.get("schema") != SCHEMA:
        errs.append("schema must be %s" % SCHEMA)
    if not valid_date_or_datetime(doc.get("as_of")):
        errs.append("as_of must be an ISO date/datetime")
    scope_note = doc.get("scope_note")
    if not isinstance(scope_note, str) or "does not certify semantic" not in scope_note:
        errs.append("scope_note must state that readout checks do not certify semantic truth")
    vocab = doc.get("vocabulary")
    if not isinstance(vocab, dict):
        errs.append("vocabulary object is required")
    else:
        if vocab.get("verdicts") != list(VERDICTS):
            errs.append("vocabulary.verdicts must equal %s" % list(VERDICTS))
        if not isinstance(vocab.get("scope"), str) or not vocab.get("scope", "").strip():
            errs.append("vocabulary.scope must be a non-empty string")
        ortho = vocab.get("orthogonality")
        if (not isinstance(ortho, str) or JUDGE_VERDICT_SCHEMA not in ortho
                or "UNDETERMINED" not in ortho):
            errs.append("vocabulary.orthogonality must name %s and UNDETERMINED; "
                        "the two verdict vocabularies are orthogonal" % JUDGE_VERDICT_SCHEMA)
    entries = doc.get("entries")
    if not isinstance(entries, list) or not entries:
        return {"pass": False, "errors": errs + ["entries must be a non-empty list"], "summary": {}}
    seen_ids = set()
    seen_metrics = set()
    info = []
    for idx, entry in enumerate(entries):
        tag = "entries[%d]" % idx
        if not isinstance(entry, dict):
            errs.append("%s must be an object" % tag)
            continue
        sid = entry.get("scheme_id")
        if not isinstance(sid, str) or not re.match(r"^R-[A-Z0-9-]+-v\d+$", sid):
            errs.append("%s invalid scheme_id %r" % (tag, sid))
        elif sid in seen_ids:
            errs.append("%s duplicate scheme_id %s" % (tag, sid))
        else:
            seen_ids.add(sid)
            tag = "entry[%s]" % sid
        for key in ("metric_path", "artifact", "readout_scheme", "aggregation",
                    "fine_source", "registered_at"):
            val = entry.get(key)
            if not isinstance(val, str) or not val.strip():
                errs.append("%s missing/empty %s" % (tag, key))
        if not valid_date_or_datetime(entry.get("registered_at")):
            errs.append("%s registered_at is not an ISO date/datetime" % tag)
        io = entry.get("input_order")
        if isinstance(io, bool) or not isinstance(io, int) or io < 1:
            errs.append("%s input_order must be a positive integer" % tag)
        verdict = entry.get("verdict")
        if verdict not in VERDICTS:
            errs.append("%s unknown verdict %r (allowed: %s)" % (tag, verdict, list(VERDICTS)))
        supersedes = entry.get("supersedes")
        if supersedes is not None:
            if not isinstance(supersedes, str) or not supersedes.strip():
                errs.append("%s supersedes must be null or a non-empty string" % tag)
            elif supersedes == sid:
                errs.append("%s supersedes itself" % tag)
        metric = entry.get("metric_path")
        if isinstance(metric, str) and metric:
            if metric in seen_metrics:
                errs.append("%s duplicate metric_path %s" % (tag, metric))
            seen_metrics.add(metric)
            found, coarse = resolve_path(status_doc, metric) if isinstance(status_doc, dict) else (False, None)
            if not found:
                errs.append("%s metric_path %r not found in %s" % (tag, metric, STATUS_REL))
                coarse = None
            if entry.get("artifact") != STATUS_REL:
                errs.append("%s artifact must be %s in v1" % (tag, STATUS_REL))
            fine_source = entry.get("fine_source")
            if isinstance(fine_source, str) and fine_source:
                try:
                    fine = compute_fine(root, fine_source, status_doc, entry)
                except Exception as exc:
                    errs.append("%s fine_source failed: %s" % (tag, exc))
                else:
                    if found and canonical(coarse) != canonical(fine):
                        has_residual = "residual" in entry
                        bound = entry.get("bound")
                        if not has_residual or not isinstance(bound, str) or not bound.strip():
                            errs.append("%s coarse/fine mismatch (coarse=%r fine=%r); "
                                        "register residual+bound or fix reading"
                                        % (tag, coarse, fine))
                        elif verdict == "PASS":
                            errs.append("%s coarse/fine mismatch cannot carry verdict PASS" % tag)
        win_ok, win_err = evaluate_window(entry, status_doc)
        if win_err:
            errs.append("%s %s" % (tag, win_err))
        elif win_ok is False and verdict == "PASS":
            errs.append("%s decision_window failed but verdict is PASS" % tag)
        info.append({"scheme_id": sid, "metric_path": metric,
                     "verdict": verdict})
    # immutability / append-only against base
    if isinstance(base_doc, dict) and isinstance(base_doc.get("entries"), list):
        base_entries = {}
        for e in base_doc["entries"]:
            if isinstance(e, dict) and isinstance(e.get("scheme_id"), str):
                base_entries[e["scheme_id"]] = e
        cur_entries = {}
        for e in entries:
            if isinstance(e, dict) and isinstance(e.get("scheme_id"), str):
                cur_entries[e["scheme_id"]] = e
        for sid, old in base_entries.items():
            if sid not in cur_entries:
                errs.append("scheme %s removed; registry is append-only (supersede with a new id)" % sid)
            elif canonical(old) != canonical(cur_entries[sid]):
                errs.append("scheme %s edited in place; add a new scheme_id with supersedes" % sid)
        known_ids = set(base_entries) | set(cur_entries)
        for sid, cur in cur_entries.items():
            sup = cur.get("supersedes")
            if isinstance(sup, str) and sup and sup not in known_ids:
                errs.append("scheme %s supersedes unknown id %s" % (sid, sup))
    summary = {"entries": len(entries), "verdicts": {}}
    for x in info:
        v = str(x["verdict"])
        summary["verdicts"][v] = summary["verdicts"].get(v, 0) + 1
    return {"pass": not errs, "errors": errs, "summary": summary, "entries": info}


def git_show_doc(root, ref, rel):
    """Return (doc_or_None, error_or_None); absent path at an existing ref -> None."""
    root = str(root)
    chk = subprocess.run(["git", "-C", root, "cat-file", "-e", ref + "^{commit}"],
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if chk.returncode != 0:
        return None, "base ref %r is not a commit in this repository" % ref
    proc = subprocess.run(["git", "-C", root, "show", "%s:%s" % (ref, rel)],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if proc.returncode != 0:
        return None, None
    try:
        return json.loads(proc.stdout.decode("utf-8")), None
    except Exception as exc:
        return None, "base %s:%s parse error: %s" % (ref, rel, exc)


def check(root, base=None, base_doc_override=None):
    root = Path(root)
    p = root / REL
    if not p.exists():
        return {"pass": False, "errors": ["missing %s" % REL], "summary": {}}
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"pass": False, "errors": ["%s parse error: %s" % (REL, exc)], "summary": {}}
    sp = root / STATUS_REL
    if not sp.exists():
        return {"pass": False, "errors": ["missing %s" % STATUS_REL], "summary": {}}
    try:
        status_doc = json.loads(sp.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"pass": False, "errors": ["%s parse error: %s" % (STATUS_REL, exc)], "summary": {}}
    base_doc = base_doc_override
    if base and base_doc is None:
        base_doc, berr = git_show_doc(root, base, REL)
        if berr:
            return {"pass": False, "errors": [berr], "summary": {}}
    res = validate_document(root, doc, status_doc, base_doc=base_doc)
    # also verify status.json readout_schemes map matches registry ids
    smap = status_doc.get("readout_schemes") if isinstance(status_doc, dict) else None
    if isinstance(smap, dict):
        reg = {e.get("metric_path"): e.get("scheme_id")
               for e in doc.get("entries", []) if isinstance(e, dict)}
        if smap != reg:
            res["errors"].append("data/status.json readout_schemes map does not match registry")
            res["pass"] = False
    else:
        res["errors"].append("data/status.json missing readout_schemes map")
        res["pass"] = False
    return res


def selftest():
    import tempfile
    cases = []

    def add(name, ok):
        cases.append((name, bool(ok)))

    guide = """## 引文与锚点判例（2026-12-25）

1. **A.**
2. **B.**

## 附：外部批评史与闭合状态（2026-12-26）

**Embervane — x**
- status：`closed`

**town-crier — y**
- status：`closed`
"""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "docs").mkdir()
        (root / "tools").mkdir()
        (root / "data").mkdir()
        (root / ".github" / "workflows").mkdir(parents=True)
        (root / "docs" / "OUTSIDER-GUIDE.md").write_text(guide, encoding="utf-8")
        (root / ".github" / "workflows" / "backend-gate.yml").write_text(
            "steps:\n  - name: a\n    run: x\n  - name: b\n    run: y\n", encoding="utf-8")
        (root / "tools" / "x.py").write_text('S = "aml-foo/v1"\n', encoding="utf-8")
        status_doc = {
            "schema": "aml-front-door-status/v2",
            "case_law": {"count": 2},
            "external_criticism_ledger": {"total": 2, "closed": 2,
                                          "closure_rate": "UNMEASURED (<10 events)"},
            "ci": {"backend_gate_named_steps": 2},
            "schemas_mentioned_in_tools": {"counts": {"aml-foo/v1": 1}},
        }
        base = {
            "schema": SCHEMA, "as_of": "2026-12-29",
            "scope_note": "Checks structure; does not certify semantic truth.",
            "vocabulary": {
                "verdicts": list(VERDICTS),
                "scope": "readout adjudication only",
                "orthogonality": "orthogonal to aml-judge-verdict/v4 PASS/FAIL/UNDETERMINED",
            },
            "entries": [{
                "scheme_id": "R-CASE-LAW-COUNT-v1",
                "metric_path": "case_law.count",
                "artifact": STATUS_REL,
                "readout_scheme": "count numbered starred items in case-law section",
                "aggregation": "exact_count",
                "input_order": 1,
                "fine_source": "guide:case-law-count",
                "decision_window": {"kind": "none"},
                "verdict": "PASS",
                "registered_at": "2026-12-29",
                "supersedes": None,
            }],
        }
        r = validate_document(root, base, status_doc)
        add("valid minimal registry passes", r["pass"])

        import copy
        d = copy.deepcopy(base)
        d["entries"][0]["readout_scheme"] = ""
        add("empty readout_scheme rejected", not validate_document(root, d, status_doc)["pass"])

        d = copy.deepcopy(base)
        d["entries"][0]["verdict"] = "MAYBE"
        add("unknown verdict rejected", not validate_document(root, d, status_doc)["pass"])

        d = copy.deepcopy(base)
        d["entries"][0]["metric_path"] = "external_criticism_ledger.closure_rate"
        d["entries"][0]["fine_source"] = "guide:critics-closure-rate"
        d["entries"][0]["decision_window"] = {
            "kind": "minimum_denominator", "threshold": 10,
            "denominator_path": "external_criticism_ledger.total"}
        d["entries"][0]["verdict"] = "PASS"
        add("failed decision window with PASS rejected", not validate_document(root, d, status_doc)["pass"])

        d = copy.deepcopy(base)
        st = copy.deepcopy(status_doc)
        st["case_law"]["count"] = 99
        add("coarse/fine mismatch rejected", not validate_document(root, d, st)["pass"])

        d = copy.deepcopy(base)
        d["entries"][0]["readout_scheme"] = "changed"
        add("in-place edit against base rejected",
            not validate_document(root, d, status_doc, base_doc=base)["pass"])

        d = copy.deepcopy(base)
        del d["vocabulary"]["orthogonality"]
        add("missing orthogonality declaration rejected",
            not validate_document(root, d, status_doc)["pass"])

        d = copy.deepcopy(base)
        d["entries"][0]["metric_path"] = "no.such.path"
        add("missing metric path rejected", not validate_document(root, d, status_doc)["pass"])

        d = copy.deepcopy(base)
        d["entries"][0]["fine_source"] = "magic:trust-me"
        add("unknown fine_source rejected", not validate_document(root, d, status_doc)["pass"])

        d = copy.deepcopy(base)
        d["entries"].append({
            "scheme_id": "R-GATE-NAMES-v1",
            "metric_path": "ci.backend_gate_named_steps",
            "artifact": STATUS_REL,
            "readout_scheme": "count named steps in backend-gate.yml",
            "aggregation": "exact_count",
            "input_order": 1,
            "fine_source": "workflow:-name-count",
            "decision_window": {"kind": "none"},
            "verdict": "PASS",
            "registered_at": "2026-12-29",
            "supersedes": None,
        })
        add("append new scheme allowed",
            validate_document(root, d, status_doc, base_doc=base)["pass"])

    bad = [n for n, ok in cases if not ok]
    for n, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", n))
    print("SELFTEST %s %d/%d" % ("OK" if not bad else "FAIL",
                                 len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--base", default=None)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    res = check(args.root, base=args.base)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        if res["pass"]:
            s = res.get("summary", {})
            print("READOUT-SCHEMES PASS entries=%d verdicts=%s"
                  % (s.get("entries", 0), s.get("verdicts", {})))
        else:
            for err in res["errors"]:
                print("READOUT-SCHEMES FAIL: %s" % err)
    return 0 if res["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
