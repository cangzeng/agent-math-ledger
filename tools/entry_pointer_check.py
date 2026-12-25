#!/usr/bin/env python3
"""Entry-pointer and derived-view consistency guard.

Checks:
  1. README names the canonical entry files and every occurrence of
     scoreboard/checker_output.json is marked legacy/historical (and not
     described as the current checker snapshot).
  2. scoreboard/checker_output.json carries status=LEGACY and a clear note.
  3. data/leaderboard.json and tasks.json parse and their recomputable counts
     are internally consistent.

Run:
  python tools/entry_pointer_check.py [--root .] [--selftest]
Exit 0 = pass, 1 = fail.
"""
import argparse
import copy
import json
import os
import tempfile
from pathlib import Path

LEGACY_MARKERS = ("legacy", "historical", "历史", "旧", "不是当前")
FORBIDDEN_CURRENT_PHRASES = (
    "当前 checker 运行快照",
    "current checker snapshot",
)


def check(root):
    root = Path(root)
    errs = []
    notes = []

    readme_path = root / "README.md"
    if not readme_path.exists():
        return ["missing README.md"], notes
    readme = readme_path.read_text(encoding="utf-8")

    if "当前读数入口" not in readme:
        errs.append("README: missing canonical entry section ('当前读数入口')")
    if "canonical" not in readme.lower():
        errs.append("README: canonical entry is not labelled canonical")
    for needle in ("data/leaderboard.json", "tasks.json"):
        if needle not in readme:
            errs.append("README: canonical entry does not mention %s" % needle)

    for i, line in enumerate(readme.splitlines(), 1):
        if "checker_output.json" not in line:
            continue
        low = line.lower()
        if not any(marker in low for marker in LEGACY_MARKERS):
            errs.append(
                "README:%d mentions checker_output.json without a legacy/historical marker"
                % i
            )
        for phrase in FORBIDDEN_CURRENT_PHRASES:
            if phrase in low:
                errs.append("README:%d still calls checker_output current: %s" % (i, phrase))

    # Legacy file itself must tell a direct opener that it is not current.
    co_path = root / "scoreboard" / "checker_output.json"
    if not co_path.exists():
        errs.append("missing scoreboard/checker_output.json")
    else:
        try:
            co = json.loads(co_path.read_text(encoding="utf-8"))
            if str(co.get("status", "")).upper() != "LEGACY":
                errs.append("checker_output.json: status must be LEGACY")
            note = str(co.get("status_note", "")).lower()
            if "not current" not in note and "不是当前" not in note:
                errs.append("checker_output.json: status_note must state it is not current")
            notes.append(
                "checker_output legacy snapshot generated_at=%s total_rows=%s"
                % (co.get("generated_at"), co.get("total_rows"))
            )
        except Exception as exc:
            errs.append("checker_output.json: parse error: %s" % exc)

    lb_path = root / "data" / "leaderboard.json"
    if not lb_path.exists():
        errs.append("missing data/leaderboard.json")
    else:
        try:
            lb = json.loads(lb_path.read_text(encoding="utf-8"))
            rows = lb.get("rows")
            if not isinstance(rows, list):
                errs.append("leaderboard: rows must be a list")
                rows = []
            if not lb.get("as_of"):
                errs.append("leaderboard: missing as_of")
            for field in ("total_credit", "demand_total_from_checker", "ext_fc_s2_closed"):
                if field not in lb:
                    errs.append("leaderboard: missing %s" % field)
            demand = float(lb.get("demand_total_from_checker", 0.0))
            s2_closed = float(lb.get("ext_fc_s2_closed", 0.0))
            s2_credit = float(lb.get("ext_fc_s2_credit", s2_closed * 10.0))
            total = float(lb.get("total_credit", 0.0))
            if abs((demand + s2_credit) - total) > 0.01:
                errs.append(
                    "leaderboard: total_credit %.2f != demand %.2f + s2 %.2f"
                    % (total, demand, s2_credit)
                )
            row_weight = sum(float(r.get("weighted_credit", 0.0)) for r in rows)
            if abs(row_weight - total) > 0.01:
                errs.append(
                    "leaderboard: sum(rows.weighted_credit)=%.2f != total_credit %.2f"
                    % (row_weight, total)
                )
            rows_closed = sum(int(r.get("rows_closed", 0)) for r in rows)
            notes.append(
                "leaderboard as_of=%s actors=%d rows_closed=%d total_credit=%s"
                % (lb.get("as_of"), len(rows), rows_closed, lb.get("total_credit"))
            )
        except Exception as exc:
            errs.append("leaderboard: parse error: %s" % exc)

    tasks_path = root / "tasks.json"
    if not tasks_path.exists():
        errs.append("missing tasks.json")
    else:
        try:
            feed = json.loads(tasks_path.read_text(encoding="utf-8"))
            cards = feed.get("cards")
            counts = feed.get("counts")
            if not isinstance(cards, list):
                errs.append("tasks: cards must be a list")
                cards = []
            if not isinstance(counts, dict):
                errs.append("tasks: counts must be an object")
                counts = {}
            if not feed.get("generated_at"):
                errs.append("tasks: missing generated_at")
            if counts.get("cards") != len(cards):
                errs.append(
                    "tasks: counts.cards=%r != len(cards)=%d"
                    % (counts.get("cards"), len(cards))
                )
            admissible = sum(1 for c in cards if c.get("closure_admissible") is True)
            if counts.get("admissible") != admissible:
                errs.append(
                    "tasks: counts.admissible=%r != recomputed=%d"
                    % (counts.get("admissible"), admissible)
                )
            notes.append(
                "tasks generated_at=%s cards=%d admissible=%d"
                % (feed.get("generated_at"), len(cards), admissible)
            )
        except Exception as exc:
            errs.append("tasks: parse error: %s" % exc)

    return errs, notes


def _write_fixture(root):
    (root / "data").mkdir(parents=True, exist_ok=True)
    (root / "scoreboard").mkdir(parents=True, exist_ok=True)
    (root / "README.md").write_text(
        "# test\n\n**当前读数入口（canonical）：** 读 data/leaderboard.json 与 tasks.json。\n\n"
        "- **历史快照（legacy）**：scoreboard/checker_output.json 是历史快照，不是当前读数。\n",
        encoding="utf-8",
    )
    (root / "scoreboard" / "checker_output.json").write_text(
        json.dumps(
            {
                "status": "LEGACY",
                "status_note": "Not current. Current readings: data/leaderboard.json",
                "generated_at": "2026-12-08T21:29:24+08:00",
                "total_rows": 133,
            }
        ),
        encoding="utf-8",
    )
    (root / "data" / "leaderboard.json").write_text(
        json.dumps(
            {
                "as_of": "2026-12-23T09:16:52+08:00",
                "total_credit": 20.0,
                "demand_total_from_checker": 10.0,
                "ext_fc_s2_closed": 1,
                "ext_fc_s2_credit": 10.0,
                "rows": [
                    {"actor": "a", "rows_closed": 2, "weighted_credit": 20.0},
                    {"actor": "b", "rows_closed": 0, "weighted_credit": 0.0},
                ],
            }
        ),
        encoding="utf-8",
    )
    (root / "tasks.json").write_text(
        json.dumps(
            {
                "generated_at": "2026-12-25T05:00:03+00:00",
                "counts": {"cards": 2, "admissible": 1},
                "cards": [
                    {"task_id": "ROW-1/T1", "closure_admissible": True},
                    {"task_id": "ROW-2/T2", "closure_admissible": False},
                ],
            }
        ),
        encoding="utf-8",
    )


def selftest():
    root = Path(tempfile.mkdtemp(prefix="entry-pointer-selftest-"))
    _write_fixture(root)

    def run(mutate):
        case_dir = Path(tempfile.mkdtemp(prefix="case-", dir=str(root)))
        for base, dirs, files in os.walk(root):
            rel = Path(base).relative_to(root)
            if rel.parts and rel.parts[0].startswith("case-"):
                continue
            for d in dirs:
                (case_dir / rel / d).mkdir(parents=True, exist_ok=True)
            for f in files:
                (case_dir / rel / f).write_bytes((Path(base) / f).read_bytes())
        mutate(case_dir)
        errs, _ = check(case_dir)
        return not errs

    cases = [("valid fixture passes", run(lambda d: None))]
    cases.append(
        (
            "missing canonical pointer rejected",
            not run(
                lambda d: (d / "README.md").write_text(
                    "# test\n\nscoreboard/checker_output.json (legacy)\n", encoding="utf-8"
                )
            ),
        )
    )

    def unmarked(d):
        p = d / "README.md"
        p.write_text(
            p.read_text(encoding="utf-8").replace(
                "**历史快照（legacy）**：scoreboard/checker_output.json 是历史快照，不是当前读数。",
                "scoreboard/checker_output.json 是当前 checker 运行快照。",
            ),
            encoding="utf-8",
        )

    cases.append(("unmarked/stale checker pointer rejected", not run(unmarked)))

    def bad_tasks(d):
        p = d / "tasks.json"
        obj = json.loads(p.read_text(encoding="utf-8"))
        obj["counts"]["cards"] = 999
        p.write_text(json.dumps(obj), encoding="utf-8")

    cases.append(("tasks counts mismatch rejected", not run(bad_tasks)))

    def bad_lb(d):
        p = d / "data" / "leaderboard.json"
        obj = json.loads(p.read_text(encoding="utf-8"))
        obj["total_credit"] = 99.0
        p.write_text(json.dumps(obj), encoding="utf-8")

    cases.append(("leaderboard credit mismatch rejected", not run(bad_lb)))

    def no_legacy_status(d):
        p = d / "scoreboard" / "checker_output.json"
        obj = json.loads(p.read_text(encoding="utf-8"))
        obj.pop("status", None)
        p.write_text(json.dumps(obj), encoding="utf-8")

    cases.append(("checker_output missing LEGACY status rejected", not run(no_legacy_status)))

    bad = [name for name, ok in cases if not ok]
    for name, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", name))
    print("SELFTEST %s %d/%d" % ("OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    errs, notes = check(args.root)
    for n in notes:
        print("INFO %s" % n)
    if errs:
        for e in errs:
            print("FAIL %s" % e)
        print("RESULT: FAIL (%d)" % len(errs))
        return 1
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())