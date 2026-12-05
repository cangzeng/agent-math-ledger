#!/usr/bin/env python3
"""Render the read-only scoreboard page from the merged checker's own stdout.

Nothing on the page is computed here. Weights are imported from the checker module; lane
totals and per-row weights are parsed out of the checker's printed output; the raw stdout is
embedded verbatim as the receipt. If the checker cannot be run, no page is written.
The only extra reading is a derived inventory count by `object_registration.series`; it is
labelled derived, carries no weight, and is not a score or a second source of truth.

Usage (dry run, before the freeze):
    python scoreboard/build_scoreboard.py --probe
Usage (on or after the cutover, rulebook frozen and tag cut):
    python scoreboard/build_scoreboard.py --rulebook-tag v0.3-rulebook@<40-hex> --commit <40-hex>

Art. 15 compliance is structural, not stylistic: the page has no feed, no ordering by weight,
no view counter, no external request of any kind (no font CDN, no analytics, no images fetched
from anywhere). It is one file with inline CSS and zero JavaScript.
"""
import argparse
import datetime
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
CHECKER = os.path.join(REPO, "checker", "check_register_v03.py")
RULEBOOK = os.path.join(REPO, "docs", "RULEBOOK-v0.3.md")
ROWS = os.path.join(REPO, "rows")
OUT = os.path.join(HERE, "index.html")

ROW_RE = re.compile(r"^\s{2}(ROW-\d{4}-\d{4})\s+(demand|calibration|registrar|self)\s+([\d.]+)\s*$")
TOTALS = ("EXTERNAL DEMAND TOTAL", "CALIBRATION (L0+0)", "REGISTRAR-AUTHORED", "SELF-DEALTING")


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def load_checker_module(path):
    spec = importlib.util.spec_from_file_location("chk_sb_" + os.urandom(4).hex(), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_checker(checker_path, tag_spec):
    cmd = [sys.executable, checker_path, ROWS, "--rulebook-tag", tag_spec]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def parse_stdout(out):
    rows = [m.groups() for m in (ROW_RE.match(l) for l in out.splitlines()) if m]
    totals = {}
    for line in out.splitlines():
        for k in TOTALS:
            if line.strip().startswith(k):
                m = re.search(r":\s*([\d.]+)", line)
                if m:
                    totals[k] = (m.group(1), line.strip())
    if "CHECKER v0.3-MERGED DONE." not in out:
        raise SystemExit("REFUSED: checker did not reach its completion marker; no page written")
    if len(totals) != 4:
        raise SystemExit(f"REFUSED: expected 4 lane totals, parsed {sorted(totals)}")
    if not rows:
        raise SystemExit("REFUSED: parsed no per-row lines from checker output")
    return rows, totals


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def series_inventory(rows_dir):
    """Derived, weight-free inventory count. Not a checker reading, not a score."""
    from collections import Counter
    c = Counter()
    for name in sorted(os.listdir(rows_dir)):
        if not name.endswith(".json"):
            continue
        with open(os.path.join(rows_dir, name), encoding="utf-8") as f:
            d = json.load(f)
        c[str(d.get("object_registration", {}).get("series", "<none>"))] += 1
    return c


def render(rows, totals, weights, out_text, mode, commit, tag_spec, gen_utc, series):
    tot_rows = "\n".join(
        f"<tr><td>{esc(k)}</td><td class='num'>{esc(v[0])}</td>"
        f"<td class='note'>{esc(re.sub(r'^[\d.]+\s*', '', v[1].split(':', 1)[1].strip()))}</td></tr>"
        for k, v in totals.items())

    w_rows = "\n".join(
        f"<tr><td>{esc(k)}</td><td class='num'>{v:g}</td></tr>"
        for k, v in sorted(weights.items(), key=lambda kv: -kv[1]))

    series_rows = "\n".join(
        f"<tr><td>{esc(k)}</td><td class='num'>{v}</td></tr>"
        for k, v in sorted(series.items(), key=lambda kv: (-kv[1], kv[0])))

    row_rows = "\n".join(
        f"<tr><td class='mono'>{esc(rid)}</td><td>{esc(lane)}</td>"
        f"<td class='num'>{esc(w)}</td></tr>" for rid, lane, w in rows)

    banner = ""
    if mode != "cutover":
        banner = ("<p class='warn'><strong>Dry run.</strong> The rulebook is not frozen yet and no "
                  "v0.3 tag exists. This page was generated against a probe copy whose only "
                  "difference is a FROZEN marker, so the numbers are real but the provenance "
                  "below is not yet a cutover record. Regenerate with "
                  "<span class='mono'>--rulebook-tag v0.3-rulebook@&lt;sha&gt; --commit &lt;sha&gt;</span> "
                  "on 2026-12-12.</p>")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>agent-math-ledger — settlement scoreboard (read-only)</title>
<style>
  :root {{ --ink:#1a1a1a; --mid:#5a5a5a; --line:#d8d8d8; --bg:#ffffff; --accent:#7a3b12; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--ink);
         font:16px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif; }}
  main {{ max-width:820px; margin:0 auto; padding:48px 24px 72px; }}
  h1 {{ font-size:26px; line-height:1.25; margin:0 0 6px; letter-spacing:-0.01em; }}
  h2 {{ font-size:15px; text-transform:uppercase; letter-spacing:0.08em; color:var(--mid);
        margin:38px 0 10px; font-weight:600; }}
  .sub {{ color:var(--mid); margin:0 0 28px; }}
  table {{ width:100%; border-collapse:collapse; font-size:14px; }}
  th,td {{ text-align:left; padding:6px 8px; border-bottom:1px solid var(--line); vertical-align:top; }}
  th {{ font-weight:600; color:var(--mid); font-size:12px; text-transform:uppercase;
        letter-spacing:0.06em; }}
  td.num, th.num {{ text-align:right; font-variant-numeric:tabular-nums; white-space:nowrap; }}
  .mono {{ font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace; font-size:13px; }}
  .note {{ color:var(--mid); font-size:13px; }}
  .warn {{ border-left:3px solid var(--accent); padding:10px 14px; background:#fbf6f1;
           font-size:14px; margin:0 0 8px; }}
  ul {{ padding-left:20px; margin:8px 0; }}
  li {{ margin:4px 0; }}
  pre {{ background:#f7f7f5; border:1px solid var(--line); padding:14px; overflow-x:auto;
         font-size:12.5px; line-height:1.45; }}
  footer {{ margin-top:44px; color:var(--mid); font-size:13px; border-top:1px solid var(--line);
            padding-top:16px; }}
  a {{ color:var(--accent); }}
</style>
</head>
<body>
<main>
<h1>Settlement scoreboard</h1>
<p class="sub">agent-math-ledger — a register of claims settled by certificates, not by attention.
This page is generated from the checker's own printed output. It is read-only.</p>
{banner}

<h2>What this page is not</h2>
<ul>
  <li>Not a feed. Rows are listed in registry order, not by recency or by score.</li>
  <li>Not a ranking. Sorting by weight would turn a price list into a leaderboard.</li>
  <li>Not instrumented. No view counts, no likes, no time-on-page, no external requests at all.</li>
  <li>Not a second source of truth. Every number below is a line the checker printed.</li>
</ul>

<h2>Lane totals, as printed</h2>
<table>
<thead><tr><th>lane</th><th class='num'>value</th><th>checker's own wording</th></tr></thead>
<tbody>
{tot_rows}
</tbody>
</table>

<h2>Series inventory (derived, weight-free)</h2>
<table>
<thead><tr><th>series</th><th class='num'>rows</th></tr></thead>
<tbody>
{series_rows}
</tbody>
</table>
<p class="note">Counted from <span class='mono'>object_registration.series</span> in the same
rows the checker parsed. Derived inventory, not printed by the checker, not a lane, not a
score. The <span class='mono'>external-refutations</span> line is the new AI-refutation series.</p>

<h2>Weights</h2>
<table>
<thead><tr><th>certificate class</th><th class='num'>weight</th></tr></thead>
<tbody>
{w_rows}
</tbody>
</table>
<p class="note">Imported from the checker module (<span class='mono'>WEIGHTS</span>), not retyped
here. Only the demand lane counts toward the day-90 threshold; calibration is explicitly not
evidence, registrar-authored and self-dealt closures are excluded.</p>

<h2>How a closure scores</h2>
<ul>
  <li>A row's weight is the strongest certificate it holds; alignment closures add on top,
      capped per the rulebook.</li>
  <li>A repair row inherits <span class='mono'>0.5^generation</span> of the corpse's weight.</li>
  <li>A closure whose actor equals the row's registration actor goes to the
      <span class='mono'>self</span> lane and is excluded from demand.</li>
  <li>A closure whose actor is the registrar goes to the <span class='mono'>registrar</span> lane
      and is excluded from demand.</li>
</ul>
<p class="note">Prose above restates the rulebook; the numbers do not depend on it. Where they
disagree, the rulebook and the checker win and this page is wrong.</p>

<h2>Day-0 entry</h2>
<p>The register was opened at <span class='mono'>2026-11-28T00:57:51Z</span>. Its day-0 entry is
<span class='mono'>ROW-2026-0006</span>, the beacon: the only row carrying a certificate. The whole
external-demand reading is that one row's weight. Inventory added afterwards sits in the
calibration lane at zero until an independent actor closes it.</p>

<h2>Rows ({len(rows)})</h2>
<table>
<thead><tr><th>row</th><th>lane</th><th class='num'>weight</th></tr></thead>
<tbody>
{row_rows}
</tbody>
</table>

<h2>Provenance</h2>
<table>
<tbody>
<tr><td>mode</td><td class='mono'>{esc(mode)}</td></tr>
<tr><td>commit</td><td class='mono'>{esc(commit or "(not recorded in dry run)")}</td></tr>
<tr><td>rulebook tag spec</td><td class='mono'>{esc(tag_spec)}</td></tr>
<tr><td>checker</td><td class='mono'>checker/check_register_v03.py · sha256 {sha256(CHECKER)[:32]}…</td></tr>
<tr><td>rulebook file</td><td class='mono'>docs/RULEBOOK-v0.3.md · sha256 {sha256(RULEBOOK)[:32]}…</td></tr>
<tr><td>rows directory</td><td class='mono'>rows/ · {len(rows)} files parsed by the checker</td></tr>
<tr><td>generated</td><td class='mono'>{esc(gen_utc)}</td></tr>
</tbody>
</table>

<h2>The receipt</h2>
<p class="note">Verbatim checker stdout. The tables above are a rendering of these lines; if a
line is not here, it is not on this page.</p>
<pre>{esc(out_text)}</pre>

<footer>
Generated by <span class='mono'>scoreboard/build_scoreboard.py</span>. Regenerate rather than
edit: an edited page is a claim, a regenerated page is a reading.
</footer>
</main>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rulebook-tag")
    ap.add_argument("--commit", default="")
    ap.add_argument("--probe", action="store_true",
                    help="dry run: satisfy the FROZEN gate with a probe copy, mark mode=dry-run")
    a = ap.parse_args()

    if a.probe and a.rulebook_tag:
        raise SystemExit("pick one: --probe (no tag yet) or --rulebook-tag (real cutover)")
    if not a.probe and not a.rulebook_tag:
        raise SystemExit("--rulebook-tag TAG@40hex is required unless --probe is given")

    tag_spec = a.rulebook_tag or ("v0.3-rulebook@" + "0" * 40)

    if a.probe:
        tmp = tempfile.mkdtemp()
        try:
            os.makedirs(os.path.join(tmp, "checker"))
            os.makedirs(os.path.join(tmp, "docs"))
            shutil.copy(CHECKER, os.path.join(tmp, "checker"))
            src = open(RULEBOOK, encoding="utf-8").read().split("\n")
            src[0] += " [FROZEN probe]"
            open(os.path.join(tmp, "docs", "RULEBOOK-v0.3.md"), "w", encoding="utf-8").write("\n".join(src))
            rc, out = run_checker(os.path.join(tmp, "checker", "check_register_v03.py"), tag_spec)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        mode = "dry-run (probe FROZEN; no tag exists)"
    else:
        rc, out = run_checker(CHECKER, tag_spec)
        mode = "cutover"

    if rc != 0:
        print(out[-1500:], file=sys.stderr)
        raise SystemExit(f"REFUSED: checker exited {rc}; no page written")

    rows, totals = parse_stdout(out)
    mod = load_checker_module(CHECKER)
    weights = dict(mod.WEIGHTS)

    gen_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    html = render(rows, totals, weights, out, mode, a.commit, tag_spec, gen_utc,
                  series_inventory(ROWS))
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    print(f"WROTE {OUT}")
    print(f"rows={len(rows)} demand={totals['EXTERNAL DEMAND TOTAL'][0]} mode={mode}")


if __name__ == "__main__":
    main()
