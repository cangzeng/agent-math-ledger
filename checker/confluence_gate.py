#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""confluence_gate.py - uniqueness has to be a table, not an adjective.

Reads registry/confluence-scope.json and checks only the rows declared there. It does not
sweep all 200 rows on purpose: a gate that fails everything on day one is a decommission
notice, and RULEBOOK Art.18.5 already says a gate that cannot fail manufactures false green.
Registration is what lets this one both refuse and pass from the first day.

Three numbers it prints on every run:

    declared  N   rows that claim uniqueness and are in scope
    evidenced M   rows whose entry carries a recomputable critical-pair table
    missing   N-M debt: declared uniqueness with no table behind it

Per-entry rules:

  every entry     row exists; `basis_quote` occurs verbatim in that row (a quote is a
                  citation, not a paraphrase, same discipline as the provenance gate);
                  `claim` in the closed vocabulary
  status=open     nothing further. An open entry is debt, not a failure - it is counted.
  status=sealed   system.rules non-empty; system.rules_reference exists on disk;
                  critical_pairs.count > 0 and equals the enumerated list length;
                  enumeration_command non-empty (a table nobody can regenerate is prose);
                  witness.path exists and its sha256 equals the declared one;
                  no enumerated pair with joinable=false
  status=refuted  at least one enumerated pair with joinable=false (a refutation needs the
                  counterexample, not the word)

Exit 0 pass, 1 reject, 2 unmeasured (scope missing/unreadable: "we could not look" is not
"there is nothing").

Usage:
    python checker/confluence_gate.py --rows rows --scope registry/confluence-scope.json
    python checker/confluence_gate.py --selftest
"""
import argparse
import hashlib
import json
import os
import sys

CLAIMS = ("uniqueness", "canonical-form", "normal-form")
STATUSES = ("open", "sealed", "refuted")

EXIT_PASS, EXIT_REJECT, EXIT_UNMEASURED = 0, 1, 2


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_row_text(path):
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


def check(root, rows_dir, scope_path):
    """Returns (errors, stats). Never raises on bad data; bad data is the finding."""
    errors = []
    stats = {"declared": 0, "evidenced": 0, "missing": 0, "by_status": {}}

    if not os.path.exists(scope_path):
        return ["scope file missing: %s" % scope_path], None
    try:
        with open(scope_path, "r", encoding="utf-8") as fh:
            scope = json.load(fh)
    except (OSError, ValueError) as exc:
        return ["scope file unreadable: %s" % exc], None

    entries = scope.get("entries")
    if not isinstance(entries, list):
        return ["scope has no entries list"], None

    seen = set()
    for i, e in enumerate(entries):
        rid = e.get("row_id")
        tag = rid or "entries[%d]" % i
        claim = e.get("claim")
        status = e.get("status")

        if claim not in CLAIMS:
            errors.append("%s: claim %r not in %s" % (tag, claim, CLAIMS))
        if status not in STATUSES:
            errors.append("%s: status %r not in %s" % (tag, status, STATUSES))
            continue
        stats["declared"] += 1
        stats["by_status"][status] = stats["by_status"].get(status, 0) + 1

        if rid in seen:
            errors.append("%s: duplicate scope entry" % tag)
        seen.add(rid)

        row_path = os.path.join(rows_dir, "%s.json" % rid)
        if not os.path.exists(row_path):
            errors.append("%s: row file missing (%s)" % (tag, row_path))
            continue
        text = load_row_text(row_path)
        quote = (e.get("basis_quote") or "").strip()
        if not quote:
            errors.append("%s: no basis_quote" % tag)
        elif quote not in text:
            errors.append("%s: basis_quote does not occur verbatim in the row" % tag)

        system = e.get("system") or {}
        pairs = e.get("critical_pairs")
        witness = e.get("witness")
        has_table = bool(
            isinstance(pairs, dict)
            and pairs.get("count")
            and len(pairs.get("enumerated") or []) == pairs.get("count")
            and pairs.get("enumeration_command")
            and isinstance(witness, dict)
            and witness.get("path")
            and witness.get("sha256")
        )
        if has_table:
            stats["evidenced"] += 1

        if status == "open":
            continue

        if status == "sealed":
            if not (system.get("rules") or []):
                errors.append("%s: sealed but the rule set is empty" % tag)
            ref = system.get("rules_reference")
            if not ref:
                errors.append("%s: sealed but rules_reference is null" % tag)
            elif not os.path.exists(os.path.join(root, ref)):
                errors.append("%s: rules_reference does not exist: %s" % (tag, ref))
            if not has_table:
                errors.append("%s: sealed without a complete critical-pair table" % tag)
                continue
            for p in pairs.get("enumerated") or []:
                if p.get("joinable") is False:
                    errors.append("%s: sealed while pair %r does not join - that row is "
                                  "refuted, not sealed" % (tag, p.get("pair_id")))
            wpath = os.path.join(root, witness["path"])
            if not os.path.exists(wpath):
                errors.append("%s: witness file missing: %s" % (tag, witness["path"]))
            else:
                actual = sha256_of(wpath)
                if actual != witness["sha256"]:
                    errors.append("%s: witness sha256 mismatch (%s != declared %s)"
                                  % (tag, actual[:12], str(witness["sha256"])[:12]))

        if status == "refuted":
            bad = [p for p in (pairs or {}).get("enumerated") or [] if p.get("joinable") is False]
            if not bad:
                errors.append("%s: refuted without naming a non-joining pair" % tag)

    stats["missing"] = stats["declared"] - stats["evidenced"]
    return errors, stats


def selftest():
    """R5: the gate must be able to fail. Every case below is a copy, not the repo."""
    import shutil
    import tempfile

    ok = True
    tmp = tempfile.mkdtemp()
    try:
        rows = os.path.join(tmp, "rows")
        os.makedirs(rows)
        row = {
            "row_id": "ROW-2099-0001",
            "proposition_registration": {"text": "the minimum point is unique", "refutation_shape": "two chains"},
            "certificate_status": {"state": "SUSPENDED"},
            "history": [], "object_registration": {}, "protocol_slots": {}, "budget": {},
        }
        with open(os.path.join(rows, "ROW-2099-0001.json"), "w", encoding="utf-8") as fh:
            json.dump(row, fh, ensure_ascii=False, indent=1)
        with open(os.path.join(tmp, "rules.md"), "w", encoding="utf-8") as fh:
            fh.write("rule set\n")
        with open(os.path.join(tmp, "pairs.txt"), "w", encoding="utf-8") as fh:
            fh.write("pair table\n")
        good_witness = sha256_of(os.path.join(tmp, "pairs.txt"))

        base = {
            "row_id": "ROW-2099-0001",
            "claim": "uniqueness",
            "basis_quote": "the minimum point is unique",
            "system": {"symbols": "chains", "rules": ["no cycle"], "rules_reference": "rules.md"},
            "critical_pairs": {"count": 1, "enumerated": [{"pair_id": "p1", "joinable": True}],
                               "enumeration_command": "python tools/enumerate.py"},
            "witness": {"path": "pairs.txt", "sha256": good_witness},
            "status": "sealed",
            "registered_at": "2026-12-14",
        }

        def run(entry, scope_name):
            path = os.path.join(tmp, scope_name)
            with open(path, "w", encoding="utf-8") as fh:
                json.dump({"schema": "confluence-scope/v1", "entries": [entry]}, fh, ensure_ascii=False)
            errs, stats = check(tmp, rows, path)
            return errs, stats

        # 1. an honest sealed entry passes and counts as evidenced
        errs, stats = run(base, "s1.json")
        print("  sealed good      : errs=%d evidenced=%d" % (len(errs), stats["evidenced"]))
        ok &= not errs and stats["evidenced"] == 1

        # 2. open entry: no failure, but counted as missing
        e2 = dict(base, status="open", critical_pairs=None, witness=None)
        errs, stats = run(e2, "s2.json")
        print("  open entry       : errs=%d missing=%d" % (len(errs), stats["missing"]))
        ok &= not errs and stats["missing"] == 1

        # 3. sealed while a pair does not join -> reject
        e3 = json.loads(json.dumps(base))
        e3["critical_pairs"]["enumerated"] = [{"pair_id": "p1", "joinable": False}]
        errs, _ = run(e3, "s3.json")
        print("  sealed non-join  : errs=%d (%s)" % (len(errs), errs[0][:60] if errs else ""))
        ok &= bool(errs)

        # 4. witness sha256 does not match -> reject
        e4 = json.loads(json.dumps(base))
        e4["witness"]["sha256"] = "0" * 64
        errs, _ = run(e4, "s4.json")
        print("  witness mismatch : errs=%d" % len(errs))
        ok &= bool(errs)

        # 5. quote not in the row -> reject (a claim cannot be paraphrased into scope)
        e5 = dict(base, basis_quote="the maximum point is unique")
        errs, _ = run(e5, "s5.json")
        print("  quote absent     : errs=%d" % len(errs))
        ok &= bool(errs)

        # 6. sealed without an enumeration command -> not evidenced, and sealed fails
        e6 = json.loads(json.dumps(base))
        e6["critical_pairs"]["enumeration_command"] = ""
        errs, stats = run(e6, "s6.json")
        print("  no command       : errs=%d evidenced=%d" % (len(errs), stats["evidenced"]))
        ok &= bool(errs) and stats["evidenced"] == 0

        # 7. refuted needs the counterexample
        e7 = dict(base, status="refuted")
        errs, _ = run(e7, "s7.json")
        print("  refuted no pair  : errs=%d" % len(errs))
        ok &= bool(errs)

        # 8. missing scope file is UNMEASURED, never a pass
        errs, stats = check(tmp, rows, os.path.join(tmp, "nope.json"))
        print("  no scope file    : errs=%d stats=%s" % (len(errs), stats))
        ok &= bool(errs) and stats is None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print("RESULT: %s" % ("POISON PASS" if ok else "POISON FAIL"))
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="confluence gate over registry/confluence-scope.json")
    ap.add_argument("--rows", default="rows")
    ap.add_argument("--scope", default="registry/confluence-scope.json")
    ap.add_argument("--root", default=".")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)

    if a.selftest:
        return selftest()

    root = a.root
    errors, stats = check(root, os.path.join(root, a.rows) if not os.path.isabs(a.rows) else a.rows,
                          a.scope if os.path.isabs(a.scope) else os.path.join(root, a.scope))
    if stats is None:
        for e in errors:
            print("CONFLUENCE UNMEASURED: " + e)
        return EXIT_UNMEASURED

    print("CONFLUENCE SCOPE: declared=%d evidenced=%d missing=%d  statuses=%s"
          % (stats["declared"], stats["evidenced"], stats["missing"], stats["by_status"]))
    if errors:
        for e in errors:
            print("CONFLUENCE REJECT: " + e)
        return EXIT_REJECT
    print("CONFLUENCE GATE: PASS")
    return EXIT_PASS


if __name__ == "__main__":
    sys.exit(main())