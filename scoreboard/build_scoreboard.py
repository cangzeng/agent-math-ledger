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


def load_rows_full(rows_dir):
    """Full row objects for display-only badges. Never feeds a score or a state."""
    out = {}
    for name in sorted(os.listdir(rows_dir)):
        if not name.endswith(".json"):
            continue
        with open(os.path.join(rows_dir, name), encoding="utf-8") as f:
            d = json.load(f)
        out[str(d.get("row_id", name[:-5]))] = d
    return out


def attr(s):
    """HTML attribute escaping; a badge note must not break out of title='...'."""
    return esc(s).replace("'", "&#39;")


def no_url(s):
    """Fail closed: Art.15 forbids external references, including inside a tooltip."""
    if re.search(r"https?://", str(s)):
        raise SystemExit("REFUSED: badge note carries an external URL (Art.15 V6)")
    return str(s)


def closer_badge(d):
    """Who closed the row. Only fields that actually exist are consulted.

    Source-of-truth split discovered 2026-12-05: self-assessment lives in
    certificate_status.closure_actor; third-party closure lives in the history
    state_transition event's actor/agent. A row with neither renders NO badge —
    a missing field is a data problem, not a rendering problem.
    """
    cs = d.get("certificate_status", {})
    ca = cs.get("closure_actor")
    if ca == "self":
        return ("自评", no_url("closure_actor=self; " + str(cs.get("closure_actor_note", ""))))
    if ca:
        return (str(ca), no_url("closure_actor=" + str(ca)))
    for h in d.get("history", []):
        if h.get("event") == "state_transition" and h.get("to") == "VERIFIED":
            a = str(h.get("actor", ""))
            if a == "external":
                return ("第三方", no_url("state_transition actor=external agent=" + str(h.get("agent", ""))))
            if "machine" in a or "side" in a:
                return ("侧机复算", no_url("state_transition actor=" + a))
    return None


NON_SUBSTANTIVE = ("none", "advisory")


def evidence_badge(d):
    """Highest substantive alignment layer L0..L3, with the verbatim note as title.

    'Substantive' means the note's leading token is not none/advisory. open,
    partial, incomplete, filed, located, declared and closed are all substantive
    notes about that layer; none of them is a closure claim.
    """
    al = d.get("certificate_status", {}).get("alignment", {})
    for layer in ("L3", "L2", "L1", "L0"):
        v = al.get(layer)
        if not isinstance(v, str) or not v.strip():
            continue
        head = v.split(":", 1)[0].strip().lower()
        if head in NON_SUBSTANTIVE:
            continue
        return (layer + " · " + head, no_url(v))
    return None


def backend_badge(d):
    """d_deficit > 0 renders '后端配给中'; no d_deficit renders nothing."""
    b = d.get("proposition_registration", {}).get("backend_declaration", {})
    if not isinstance(b, dict) or "d_deficit" not in b:
        return None
    try:
        deficit = float(b["d_deficit"])
    except (TypeError, ValueError):
        return None
    if deficit <= 0:
        return None
    title = "backend=" + str(b.get("backend", "")) + " n_supplied=" + str(
        b.get("n_supplied", "")) + " n_required=" + str(b.get("n_required", ""))
    return ("后端配给中", no_url(title))


def badges_cell(d):
    """Three derived-only badges. Missing field => empty cell, no fallback text."""
    parts = []
    for css, fn in (("closer", closer_badge), ("evidence", evidence_badge),
                    ("backend", backend_badge)):
        got = fn(d)
        if got is None:
            continue
        label, title = got
        parts.append("<span class='badge " + css + "' title='" + attr(title) + "'>" +
                     esc(label) + "</span>")
    return "".join(parts)


def refutation_table(full):
    """Six external-refutation cells. Every column is derived from an existing field."""
    out = []
    for rid in sorted(full):
        d = full[rid]
        o = d.get("object_registration", {})
        if o.get("series") != "external-refutations":
            continue
        name = str(o.get("name", ""))
        hist = d.get("history", [])
        registered = str(hist[0].get("timestamp", ""))[:10] if hist else ""
        tier = str(o.get("source_tier", ""))
        ps = d.get("protocol_slots", {})
        missing = ps.get("missing", []) if isinstance(ps, dict) else []
        mtext = " ".join(str(x) for x in missing)
        al = d.get("certificate_status", {}).get("alignment", {})
        receipt = any("COMPUTATIONAL-RECEIPT" in str(v) for v in al.values())
        machine = any(h.get("event") == "machine_recomputation" for h in hist)
        if receipt and machine:
            status = "机算已过·待后端登记"
        elif "复算" in mtext:
            status = "待复算"
        else:
            status = ""
        out.append((rid, no_url(name), registered, no_url(tier), status))
    return out


def render(rows, totals, weights, out_text, mode, commit, tag_spec, gen_utc, series, full):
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
        f"<td class='num'>{esc(w)}</td><td>{badges_cell(full.get(rid, {}))}</td></tr>"
        for rid, lane, w in rows)

    refutations = refutation_table(full)
    ref_rows = "\n".join(
        f"<tr><td class='mono'>{esc(rid)}</td><td>{esc(name)}</td><td>{esc(date)}</td>"
        f"<td>{esc(tier)}</td><td>{esc(status)}</td></tr>"
        for rid, name, date, tier, status in refutations)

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
  .badge {{ display:inline-block; margin:0 4px 2px 0; padding:1px 6px; border:1px solid var(--line);
            border-radius:3px; font-size:11px; line-height:150%; white-space:nowrap;
            font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace; }}
  .badge.closer {{ color:#5a3a12; background:#fbf6f1; }}
  .badge.evidence {{ color:#2a4a5a; background:#f1f6f8; }}
  .badge.backend {{ color:#6a2a2a; background:#f8f1f1; }}
  .derived {{ color:var(--mid); font-size:13px; }}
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

<h2>Reading the row badges</h2>
<p class="derived">Three badges are derived from fields already inside each row. A field that is
absent renders <em>no badge at all</em> — absence is a data condition, not a caption. None of
these badges is a checker reading, a certificate, or a score; hover for the source note.</p>
<ul>
  <li><span class='badge closer' title='Derived from certificate_status.closure_actor or the history state_transition event'>自评 / 第三方 / 侧机复算</span>
      — who closed the row. Self-assessment is read from
      <span class='mono'>closure_actor</span>; third-party closure from the
      <span class='mono'>state_transition</span> actor and agent. A recomputation event that never
      reached VERIFIED is <em>not</em> a closure and earns no badge.</li>
  <li><span class='badge evidence' title='Highest alignment layer whose note is not none or advisory'>L2 · closed</span>
      — highest substantive evidence layer, with the layer's own note on hover.
      <span class='mono'>none</span> and <span class='mono'>advisory</span> are not substantive.
      A layer label is a location, not a verdict.</li>
  <li><span class='badge backend' title='Derived from proposition_registration.backend_declaration.d_deficit being greater than zero'>后端配给中</span>
      — a backend deficit is declared. It does not say the claim is true or false; it says the
      required instrument is not supplied.</li>
</ul>

<h2>Death-certificate board · 死亡证明公示栏</h2>
<p class="derived">The six <span class='mono'>external-refutations</span> cells. Every column is
read from the row file. Verification status is derived, never invented: a missing slot mentioning
independent recomputation yields <span class='mono'>待复算</span>; a machine-recomputation event
together with a computational-receipt reference yields
<span class='mono'>机算已过·待后端登记</span>. If neither condition holds the cell is empty.</p>
<table>
<thead><tr><th>row</th><th>event</th><th>date</th><th>source tier</th><th>verification status</th></tr></thead>
<tbody>
{ref_rows}
</tbody>
</table>

<h2>How to refute a row · 如何反驳一行</h2>
<p><strong>反驳与通过与同价。</strong> Refutation ranks with a pass.</p>
<ol>
  <li><b>指认 / Identify.</b> Name the row and the exact field or command you are attacking.
      Vague objections are not receipts.</li>
  <li><b>钉死命令 / Pin the command.</b> Give the reproducible command, pinned environment and
      the input bytes. Without a pinned environment there is no shared object to disagree about.</li>
  <li><b>未剪辑输出 / Unedited output.</b> Attach the full stdout and stderr, including the exit
      code. An excerpt is a claim; the whole run is a receipt.</li>
  <li><b>同价受理 / Same-price intake.</b> A successful refutation and a successful pass enter the
      same event log at the same weight. Neither is discounted for direction.</li>
</ol>
<p class="note">This block restates <span class='mono'>docs/AUDITING.md</span> for the public
page. Posting a refutation here is not possible — this page is read-only. File it as a PR against
the row; the checker, not this prose, decides.</p>

<h2>Day-0 entry</h2>
<p>The register was opened at <span class='mono'>2026-11-28T00:57:51Z</span>. Its day-0 entry is
<span class='mono'>ROW-2026-0006</span>, the beacon: the only row carrying a certificate. The whole
external-demand reading is that one row's weight. Inventory added afterwards sits in the
calibration lane at zero until an independent actor closes it.</p>

<h2>Rows ({len(rows)})</h2>
<table>
<thead><tr><th>row</th><th>lane</th><th class='num'>weight</th><th>derived badges</th></tr></thead>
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
    full = load_rows_full(ROWS)

    # Derived-only self-check: sample rows must read from their real fields.
    b0006 = closer_badge(full.get("ROW-2026-0006", {}))
    b0104 = closer_badge(full.get("ROW-2026-0104", {}))
    b0130 = backend_badge(full.get("ROW-2026-0130", {}))
    if not (b0006 and b0006[0] == "第三方" and b0104 and b0104[0] == "自评"
            and b0130 and b0130[0] == "后端配给中"):
        raise SystemExit("REFUSED: badge self-check failed; no page written. "
                         f"0006={b0006} 0104={b0104} 0130={b0130}")
    # A row with no closure field must not invent a closure badge.
    if closer_badge(full.get("ROW-2026-0130", {})) is not None:
        raise SystemExit("REFUSED: recomputation event was rendered as a closure")
    if len(refutation_table(full)) != 6:
        raise SystemExit("REFUSED: external-refutations board is not exactly six cells")

    gen_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    html = render(rows, totals, weights, out, mode, a.commit, tag_spec, gen_utc,
                  series_inventory(ROWS), full)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    print(f"WROTE {OUT}")
    print(f"rows={len(rows)} demand={totals['EXTERNAL DEMAND TOTAL'][0]} mode={mode}")


if __name__ == "__main__":
    main()
