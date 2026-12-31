#!/usr/bin/env python3
"""WG-007 mutation: move leaderboard as_of without regenerating status.json.

The baseline runs `tools/build_status.py --root <root> --check`; status.json
embeds leaderboard_as_of in its canonical hash, so the checker must report
drift until status is regenerated.
"""
import argparse
import json
import pathlib


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    a = ap.parse_args()
    root = pathlib.Path(a.root)
    path = root / "data" / "leaderboard.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    old = doc.get("as_of")
    if old != "2026-12-23T09:16:52+08:00":
        raise SystemExit("fixture drift: unexpected leaderboard as_of %r" % (old,))
    doc["as_of"] = "2026-12-23T09:16:53+08:00"
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n",
                    encoding="utf-8", newline="\n")
    print("WG007 mutation: data/leaderboard.json as_of moved by one second")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
