#!/usr/bin/env python3
"""WG-011 mutation: let the shared PR picker accept a closed/merged PR.

A workflow_run event that reaches the merge handler after the PR has already
closed must not be treated as an open pull_request.  The baseline exercises
`github_ci_common._pick_pr` directly; this mutation removes its state filter.
"""
import argparse
import pathlib


NEEDLE = "        if pr.get('state') != 'open':\n            continue\n"
REPLACEMENT = "        pass  # WG-011 mutation: accept non-open PRs\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    a = ap.parse_args()
    root = pathlib.Path(a.root)
    path = root / "tools" / "github_ci_common.py"
    text = path.read_text(encoding="utf-8")
    if text.count(NEEDLE) != 1:
        raise SystemExit("fixture drift: state filter not found exactly once")
    path.write_text(text.replace(NEEDLE, REPLACEMENT),
                    encoding="utf-8", newline="\n")
    print("WG011 mutation: removed _pick_pr state == 'open' guard")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
