#!/usr/bin/env python3
"""Debt knot-mass conservation check for explicit register debt.

Theory anchor (Self-Referential Fibration Snake 1, 2026-10-20): the explicit
debt count behaves like resolved knot mass under reorganisation; it may rise
(born debt must stay visible) and may fall only through a recorded `closed_by`
link to a fixing artifact.  An empty `closed_by` key is a shape error, not a
closure.  Items that were already closed before this checker existed are
grandfathered explicitly in data/debt-knot-baseline.json; new closures without
a link fail.

Run:
  python tools/debt_knot_check.py --root .
  python tools/debt_knot_check.py --root . --baseline data/debt-knot-baseline.json
  python tools/debt_knot_check.py --root . --write-baseline
  python tools/debt_knot_check.py --selftest
"""
import argparse
import datetime
import json
import subprocess
import sys
from pathlib import Path

SOURCE_REL = "data/halting-certificates.json"
DEFAULT_BASELINE_REL = "data/debt-knot-baseline.json"
BASELINE_SCHEMA = "aml-debt-knot-baseline/v1"


def _now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def _git(root, args):
    try:
        proc = subprocess.run(["git", "-C", str(root)] + args,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except Exception:
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout.decode("utf-8", errors="replace")


def _extract_items(doc):
    raw = doc.get("items")
    if raw is None:
        raw = doc.get("certificates")
    return raw if isinstance(raw, list) else None


def collect(root):
    """Return items and shape errors from the explicit debt source."""
    items = []
    errors = []
    p = Path(root) / SOURCE_REL
    if not p.exists():
        return items, ["%s missing" % SOURCE_REL]
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except Exception as exc:
        return items, ["%s parse error: %s" % (SOURCE_REL, exc)]
    raw = _extract_items(doc)
    if raw is None:
        return items, ["%s has no items/certificates list" % SOURCE_REL]
    for i, c in enumerate(raw):
        if not isinstance(c, dict):
            errors.append("%s[%d] is not an object" % (SOURCE_REL, i))
            continue
        item_id = c.get("target_id") or c.get("id") or "%s[%d]" % (SOURCE_REL, i)
        has_link = "closed_by" in c
        link_val = c.get("closed_by")
        if has_link and (not isinstance(link_val, str) or not link_val.strip()):
            errors.append("%s: closed_by present but empty/non-string" % item_id)
            link = None
        elif isinstance(link_val, str) and link_val.strip():
            link = link_val.strip()
        else:
            link = None
        closed_at = c.get("closed_at")
        closed = bool(link) or (isinstance(closed_at, str) and bool(closed_at.strip()))
        items.append({
            "source": SOURCE_REL,
            "kind": "halting-certificate",
            "index": i,
            "id": str(item_id),
            "closed": closed,
            "closed_by": link,
            "has_closed_by_key": has_link,
            "closed_at": closed_at if isinstance(closed_at, str) and closed_at.strip() else None,
        })
    return items, errors


def _load_baseline(path):
    p = Path(path)
    if not p.exists():
        return None, ["baseline missing: %s" % p]
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except Exception as exc:
        return None, ["baseline parse error: %s" % exc]
    errs = []
    if not isinstance(doc, dict) or doc.get("schema") != BASELINE_SCHEMA:
        errs.append("baseline schema must be %s" % BASELINE_SCHEMA)
        return None, errs
    items = doc.get("items")
    if not isinstance(items, list):
        errs.append("baseline items must be a list")
        return None, errs
    out = {}
    for i, item in enumerate(items):
        if not isinstance(item, dict) or not isinstance(item.get("id"), str):
            errs.append("baseline items[%d] invalid" % i)
            continue
        if item["id"] in out:
            errs.append("baseline duplicate id %s" % item["id"])
            continue
        out[item["id"]] = item
    return out, errs


def check(root, baseline_path=None):
    items, errors = collect(root)
    if baseline_path is None:
        default = Path(root) / DEFAULT_BASELINE_REL
        if default.exists():
            baseline_path = default
    current = {}
    for it in items:
        if it["id"] in current:
            errors.append("duplicate debt id %s" % it["id"])
        current[it["id"]] = it
    legacy_unlinked = sorted(it["id"] for it in items
                             if it["closed"] and not it["closed_by"])
    comparison = "none"
    baseline = None
    if baseline_path is not None:
        comparison = str(baseline_path)
        baseline, berrs = _load_baseline(baseline_path)
        errors.extend(berrs)
        if baseline is not None:
            for bid in baseline:
                if bid not in current:
                    errors.append("baseline debt item %s disappeared; removal requires an "
                                  "explicit closure record, not silent reorganisation" % bid)
            for bid, old in baseline.items():
                cur = current.get(bid)
                if cur is None:
                    continue
                old_closed = bool(old.get("closed"))
                old_link = isinstance(old.get("closed_by"), str) and old.get("closed_by").strip()
                if not old_closed and cur["closed"] and not cur["closed_by"]:
                    errors.append("%s closed without closed_by link" % bid)
                if old_closed and not old_link and cur["closed"] and not cur["closed_by"]:
                    # grandfathered legacy closure: record, do not fail
                    pass
            for cid, cur in current.items():
                if cid not in baseline and cur["closed"] and not cur["closed_by"]:
                    errors.append("new closed debt item %s has no closed_by link" % cid)
    else:
        for it in items:
            if it["closed"] and not it["closed_by"]:
                errors.append("%s closed without closed_by link (no baseline grandfather)"
                              % it["id"])
    open_n = sum(1 for it in items if not it["closed"])
    closed_n = sum(1 for it in items if it["closed"])
    linked_n = sum(1 for it in items if it["closed"] and it["closed_by"])
    result = {
        "pass": not errors,
        "errors": errors,
        "total_debt_items": len(items),
        "open": open_n,
        "closed_with_link": linked_n,
        "closed_total": closed_n,
        "legacy_unlinked_closed": legacy_unlinked,
        "baseline": comparison,
        "mass_invariant_rule": ("debt count may rise and stays visible; a decrease or "
                                "closure requires a non-empty closed_by link to a fixing "
                                "artifact; reorganisation must not change the count"),
        "items": [{"id": it["id"], "closed": it["closed"],
                   "closed_by": it["closed_by"]} for it in items],
    }
    return result


def _history(root):
    """Read-only born curve: item counts over commits touching the source."""
    log = _git(root, ["log", "--format=%H%x09%cI", "--", SOURCE_REL])
    if not log:
        return []
    out = []
    for line in log.splitlines():
        if "\t" not in line:
            continue
        sha, when = line.split("\t", 1)
        raw = _git(root, ["show", "%s:%s" % (sha, SOURCE_REL)])
        if raw is None:
            continue
        try:
            doc = json.loads(raw)
            arr = _extract_items(doc)
            count = len(arr) if isinstance(arr, list) else None
        except Exception:
            count = None
        out.append({"commit": sha, "date": when, "items": count})
    return out


def write_baseline(root, path=None):
    errors = []
    items, cerrs = collect(root)
    errors.extend(cerrs)
    # shape errors (empty closed_by etc.) must block baseline creation
    if errors:
        return {"pass": False, "errors": errors}
    target = Path(path) if path else Path(root) / DEFAULT_BASELINE_REL
    head = (_git(root, ["rev-parse", "HEAD"]) or "").strip() or None
    doc = {
        "schema": BASELINE_SCHEMA,
        "as_of": _now(),
        "head": head,
        "source": SOURCE_REL,
        "total_debt_items": len(items),
        "open": sum(1 for it in items if not it["closed"]),
        "closed_total": sum(1 for it in items if it["closed"]),
        "closed_with_link": sum(1 for it in items if it["closed"] and it["closed_by"]),
        "legacy_unlinked_closed": sorted(it["id"] for it in items
                                         if it["closed"] and not it["closed_by"]),
        "items": [{"id": it["id"], "closed": it["closed"],
                   "closed_by": it["closed_by"]} for it in items],
        "history": _history(root),
    }
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n",
                      encoding="utf-8", newline="\n")
    return {"pass": True, "written": str(target), "baseline": doc}


def selftest():
    import tempfile
    cases = []

    def add(name, ok):
        cases.append((name, bool(ok)))

    def mk(items):
        d = Path(tempfile.mkdtemp())
        (d / "data").mkdir()
        (d / "data" / "halting-certificates.json").write_text(
            json.dumps({"schema": "aml-halting-certificates/v1", "items": items}),
            encoding="utf-8")
        return d

    a = mk([{"target_id": "D1"}, {"target_id": "D2", "closed_by": "commit x"}])
    r = check(str(a))
    add("open + linked counts", r["pass"] and r["open"] == 1 and r["closed_with_link"] == 1)

    b = mk([{"target_id": "D1", "closed_by": ""}])
    r = check(str(b))
    add("empty closed_by refused", not r["pass"])

    legacy = mk([
        {"target_id": "D1"},
        {"target_id": "D2", "closed_at": "2026-12-29T07:26:00+08:00"},
    ])
    bp = legacy / "data" / "debt-knot-baseline.json"
    wr = write_baseline(str(legacy), str(bp))
    add("baseline write succeeds with legacy unlinked closure",
        wr["pass"] and wr["baseline"]["legacy_unlinked_closed"] == ["D2"])
    r = check(str(legacy), str(bp))
    add("legacy unlinked closure grandfathered", r["pass"])

    # closing an open item without closed_by must fail against baseline
    doc = json.loads((legacy / "data" / "halting-certificates.json").read_text(encoding="utf-8"))
    doc["items"][0]["closed_at"] = "2026-12-29T08:00:00+08:00"
    (legacy / "data" / "halting-certificates.json").write_text(
        json.dumps(doc), encoding="utf-8")
    r = check(str(legacy), str(bp))
    add("new closure without closed_by rejected", not r["pass"])

    # closing with a link passes
    doc["items"][0]["closed_by"] = "docs/FIX.md"
    (legacy / "data" / "halting-certificates.json").write_text(
        json.dumps(doc), encoding="utf-8")
    r = check(str(legacy), str(bp))
    add("closure with non-empty closed_by link accepted", r["pass"])

    # disappearing baseline item must fail
    doc = json.loads((legacy / "data" / "halting-certificates.json").read_text(encoding="utf-8"))
    doc["items"] = [doc["items"][0]]
    (legacy / "data" / "halting-certificates.json").write_text(
        json.dumps(doc), encoding="utf-8")
    r = check(str(legacy), str(bp))
    add("baseline item disappearance rejected", not r["pass"])

    # brand-new closed item without link must fail even without baseline
    c = mk([{"target_id": "N1", "closed_at": "2026-12-29T08:00:00+08:00"}])
    r = check(str(c))
    add("new closed item without closed_by rejected", not r["pass"])

    bad = [n for n, ok in cases if not ok]
    for n, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", n))
    print("SELFTEST %s %d/%d" % ("OK" if not bad else "FAIL",
                                 len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--baseline", default=None)
    ap.add_argument("--write-baseline", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    if args.write_baseline:
        res = write_baseline(args.root, args.baseline)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        elif res["pass"]:
            b = res["baseline"]
            print("DEBT-KNOT BASELINE WRITTEN path=%s total=%d open=%d closed=%d legacy_unlinked=%s"
                  % (res["written"], b["total_debt_items"], b["open"], b["closed_total"],
                     b["legacy_unlinked_closed"]))
        else:
            for err in res["errors"]:
                print("DEBT-KNOT BASELINE FAIL: %s" % err)
        return 0 if res["pass"] else 1
    res = check(args.root, args.baseline)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    elif res["pass"]:
        print("DEBT-KNOT PASS total=%d open=%d closed=%d closed_linked=%d legacy_unlinked=%d"
              % (res["total_debt_items"], res["open"], res["closed_total"],
                 res["closed_with_link"], len(res["legacy_unlinked_closed"])))
        print("RULE %s" % res["mass_invariant_rule"])
    else:
        for err in res["errors"]:
            print("DEBT-KNOT FAIL: %s" % err)
    return 0 if res["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())