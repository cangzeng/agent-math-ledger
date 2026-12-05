#!/usr/bin/env python3
"""Poison the scoreboard page and prove verify_scoreboard.py refuses each mutation.

A verifier that cannot fail is not a gate. Each case mutates the real index.html, runs the
verifier, and requires (a) a nonzero exit and (b) the expected check named in the failure list.
The page is restored in a finally block from the bytes read at start, and the restore is
verified by hash.

Run: python scoreboard/poison_scoreboard.py
"""
import hashlib
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(HERE, "index.html")
VERIFY = os.path.join(HERE, "verify_scoreboard.py")


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


CASES = [
    ("P1 fabricated row triple", "V1",
     lambda h: h.replace("<tbody>", "<tbody>\n<tr><td class='mono'>ROW-2026-0099</td>"
                                    "<td>demand</td><td class='num'>10.0</td></tr>", 1)),
    ("P2 tampered row weight (beacon 4.0 -> 8.0)", "V1",
     lambda h: h.replace("ROW-2026-0006</td><td>demand</td><td class='num'>4.0</td>",
                         "ROW-2026-0006</td><td>demand</td><td class='num'>8.0</td>", 1)),
    # P3 reads the live total instead of hard-coding 4.0: the 0104 repair raised
    # demand to 8.0, and a poison suite must not depend on the reading it guards.
    ("P3 tampered lane total", "V3",
     lambda h: re.sub(r"(<td>EXTERNAL DEMAND TOTAL</td><td class='num'>)([\d.]+)(</td>)",
                      lambda m: m.group(1) + "12.0" + m.group(3), h, count=1)),
    ("P4 fabricated prose metric", "V5",
     lambda h: h.replace("</h1>", "</h1>\n<p>Conversion rate: 37.5%</p>", 1)),
    ("P5 external resource", "V6",
     lambda h: h.replace("</head>", "<script src='https://example.invalid/x.js'></script></head>", 1)),
    ("P6 weight table drift (Pi 10 -> 9)", "V4",
     lambda h: h.replace("<tr><td>Pi</td><td class='num'>10</td></tr>",
                         "<tr><td>Pi</td><td class='num'>9</td></tr>", 1)),
]

original = open(PAGE, encoding="utf-8").read()
before = sha(PAGE)
rows = []
try:
    for name, want, mutate in CASES:
        mutated = mutate(original)
        if mutated == original:
            rows.append((name, False, "mutation did not apply (page layout changed)"))
            continue
        with open(PAGE, "w", encoding="utf-8", newline="\n") as f:
            f.write(mutated)
        r = subprocess.run([sys.executable, VERIFY], capture_output=True, text=True)
        fails = [l.split(" ::")[0][5:] for l in r.stdout.splitlines() if l.startswith("FAIL ")]
        caught = r.returncode != 0 and any(want in f for f in fails)
        rows.append((name, caught, f"rc={r.returncode} fails={fails[:3]}"))
finally:
    with open(PAGE, "w", encoding="utf-8", newline="\n") as f:
        f.write(original)

ok = sum(1 for _, c, _ in rows if c)
for name, caught, detail in rows:
    print(("PASS " if caught else "FAIL ") + name + ("" if caught else " :: " + detail))
print(f"TOTAL {ok}/{len(rows)} PASS")
restored = sha(PAGE) == before
print("page restored byte-identical to pre-test:", restored)
sys.exit(0 if ok == len(rows) and restored else 1)
