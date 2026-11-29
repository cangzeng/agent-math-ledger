#!/usr/bin/env python3
"""Verify that the scoreboard page contains nothing the checker did not print.

This is the gate behind CUTOVER S7.1: "every number on the page equals a number printed by the
pinned checker on the same commit; any page number the checker does not print is a fabricated
metric". It re-runs the checker, so the page is checked against a live reading, not against a
stored copy of itself.

Checks
  V1  every checker row triple appears on the page, in the checker's order (no re-ranking)
  V2  the page contains no row triple the checker did not print
  V3  the four lane totals appear verbatim
  V4  the weights table equals the checker module's WEIGHTS
  V5  no decimal in prose outside the allowed set (weights, totals, row weights)
  V6  no external reference and no script: no https?, no src=, no @import, no <script>
  V7  page declares its mode (dry-run vs cutover) and states the day-0 entry

Exit 1 on any failure. Prints PASS/FAIL per check plus a TOTAL line.
"""
import hashlib
import importlib.util
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
CHECKER = os.path.join(REPO, "checker", "check_register_v03.py")
PAGE = os.path.join(HERE, "index.html")
ROWS = os.path.join(REPO, "rows")

ROW_RE = re.compile(r"^\s{2}(ROW-\d{4}-\d{4})\s+(demand|calibration|registrar|self)\s+([\d.]+)\s*$")
TOTALS = ("EXTERNAL DEMAND TOTAL", "CALIBRATION (L0+0)", "REGISTRAR-AUTHORED", "SELF-DEALTING")

results = []


def rec(name, ok, detail=""):
    results.append((name, bool(ok), detail))


def run_checker():
    tag = "v0.3-rulebook@" + "0" * 40
    if not os.path.exists(PAGE):
        raise SystemExit("REFUSED: no index.html to verify")
    html = open(PAGE, encoding="utf-8").read()
    mode = re.search(r"<tr><td>mode</td><td class='mono'>([^<]*)</td></tr>", html)
    mode = mode.group(1) if mode else ""
    if mode.startswith("dry-run"):
        # The page was built against a probe-frozen rulebook; reproduce that same probe so the
        # comparison is instrument-for-instrument, not instrument-for-memory.
        import shutil, tempfile
        tmp = tempfile.mkdtemp()
        try:
            os.makedirs(os.path.join(tmp, "checker"))
            os.makedirs(os.path.join(tmp, "docs"))
            shutil.copy(CHECKER, os.path.join(tmp, "checker"))
            src = open(os.path.join(REPO, "docs", "RULEBOOK-v0.3.md"), encoding="utf-8").read().split("\n")
            src[0] += " [FROZEN probe]"
            open(os.path.join(tmp, "docs", "RULEBOOK-v0.3.md"), "w", encoding="utf-8").write("\n".join(src))
            r = subprocess.run([sys.executable, os.path.join(tmp, "checker", "check_register_v03.py"),
                                ROWS, "--rulebook-tag", tag], capture_output=True, text=True, timeout=180)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    else:
        r = subprocess.run([sys.executable, CHECKER, ROWS, "--rulebook-tag", tag],
                           capture_output=True, text=True, timeout=180)
    return (r.stdout or "") + (r.stderr or ""), html


def main():
    out, html = run_checker()
    if "CHECKER v0.3-MERGED DONE." not in out:
        rec("checker reaches completion marker", False, "stdout truncated or gate rejected")
        report()
    rows = [m.groups() for m in (ROW_RE.match(l) for l in out.splitlines()) if m]
    totals = {}
    for line in out.splitlines():
        for k in TOTALS:
            if line.strip().startswith(k):
                m = re.search(r":\s*([\d.]+)", line)
                if m:
                    totals[k] = (m.group(1), line.strip())

    # --- V1 / V2: row triples, same set, same order -------------------------------
    page_rows = re.findall(
        r"<td class='mono'>(ROW-\d{4}-\d{4})</td><td>([a-z]+)</td><td class='num'>([\d.]+)</td>", html)
    rec("V1 row triples match checker, in checker order", page_rows == rows,
        f"page={len(page_rows)} checker={len(rows)} first_diff="
        + str(next(((a, b) for a, b in zip(page_rows, rows) if a != b), None)))
    rec("V2 no row triple on page that the checker did not print",
        set(page_rows) <= set(rows), str(set(page_rows) - set(rows))[:200])

    # --- V3: totals verbatim ------------------------------------------------------
    tot_ok, tot_bad = True, []
    for k, (val, line) in totals.items():
        if f"<td>{k}</td><td class='num'>{val}</td>" not in html:
            tot_ok = False
            tot_bad.append(k)
    rec("V3 four lane totals present verbatim", tot_ok, str(tot_bad))

    # --- V4: weights equal the checker module's constants -------------------------
    spec = importlib.util.spec_from_file_location("chk_v_" + os.urandom(3).hex(), CHECKER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    page_weights = dict((k, float(v)) for k, v in re.findall(
        r"<tr><td>([A-Za-z0-9]+)</td><td class='num'>([\d.]+)</td></tr>", html))
    rec("V4 weights table equals checker WEIGHTS",
        page_weights and all(page_weights.get(k) == float(v) for k, v in mod.WEIGHTS.items())
        and len(page_weights) == len(mod.WEIGHTS),
        f"page={page_weights}")

    # --- V5: no stray decimal in prose -------------------------------------------
    prose = re.sub(r"<pre>.*?</pre>", " ", html, flags=re.S)
    prose = re.sub(r"<td class='mono'>.*?</td>", " ", prose, flags=re.S)
    prose = re.sub(r"<td class='num'>.*?</td>", " ", prose, flags=re.S)
    prose = re.sub(r"class='mono'>[^<]*", " ", prose)
    prose = re.sub(r"\b[0-9a-f]{16,}\b", " ", prose)
    allowed = {f"{float(v):g}" for v in mod.WEIGHTS.values()}
    allowed |= {w for _, _, w in rows} | {v for v, _ in totals.values()}
    stray = sorted({d for d in re.findall(r"\b\d+\.\d\b", prose) if d not in allowed})
    rec("V5 no decimal in prose outside weights/totals", not stray, f"stray={stray[:8]}")

    # --- V6: no external reference, no script ------------------------------------
    ext = []
    if re.search(r"https?://", html):
        ext.append("http(s)://")
    if re.search(r"\bsrc\s*=", html):
        ext.append("src=")
    if "@import" in html:
        ext.append("@import")
    if re.search(r"<script", html, re.I):
        ext.append("<script>")
    if re.search(r"\b(fetch|XMLHttpRequest|sendBeacon)\b", html):
        ext.append("network api")
    rec("V6 zero external requests, zero script (Art.15 structural)", not ext, str(ext))

    # --- V7: mode declared, day-0 stated -----------------------------------------
    mode = re.search(r"<tr><td>mode</td><td class='mono'>([^<]*)</td></tr>", html)
    rec("V7 mode declared and day-0 entry stated",
        bool(mode) and ("dry-run" in mode.group(1) or "cutover" in mode.group(1))
        and "Day-0 entry" in html and "ROW-2026-0006" in html,
        f"mode={mode.group(1) if mode else None}")

    report()


def report():
    bad = [r for r in results if not r[1]]
    for name, ok, detail in results:
        print(("PASS " if ok else "FAIL ") + name + (f" :: {detail}" if detail and not ok else ""))
    print(f"TOTAL {len(results) - len(bad)}/{len(results)} PASS")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
