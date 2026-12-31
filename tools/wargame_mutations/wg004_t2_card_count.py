#!/usr/bin/env python3
"""WG-004 mutation: hardcode a wrong action count into the T2 card manifest.

The baseline runs `tools/t2_actions.py <root> --check`, which regenerates the
card manifest from source and compares bytes.  Mutating only the committed
manifest's `counts.actions` should be caught as card drift.
"""
import argparse
import json
import pathlib


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    a = ap.parse_args()
    root = pathlib.Path(a.root)
    path = root / "data" / "t2-actions.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    counts = doc.get("counts")
    if not isinstance(counts, dict) or counts.get("actions") != 28:
        raise SystemExit("fixture drift: expected counts.actions == 28")
    counts["actions"] = 27
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")
    print("WG004 mutation: data/t2-actions.json counts.actions 28 -> 27")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
