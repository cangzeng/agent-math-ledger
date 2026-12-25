#!/usr/bin/env python3
# generate.py -- derived-only scoreboard generator (LEGACY, retained for provenance)
#
# 2026-12-25: This generator consumes scoreboard/checker_output.json, the frozen
# 2026-12-08 v0.3-checker snapshot. It is NOT the current scoreboard path.
# Current readings: data/leaderboard.json (settlement view, as_of field) and
# tasks.json (open cards); root index.html is generated from data/leaderboard.json.
#
# Reproduce:
#   python scoreboard/generate.py
#
# Inputs (only two, no hand-written data):
#   1. rows/*.json          -- certificate_status.state + history closure events
#   2. scoreboard/checker_output.json -- pinned checker output (v0.3-checker@0af104fe)
#
# Output: scoreboard/index.html (static, no JS, no external requests, no tracking)
#
# Generated from v0.3-checker@0af104fe1ca4f124e07a3bbd7b5009ce82964222

import json, glob, os, html
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROWS_DIR = os.path.join(ROOT, 'rows')
CHECKER_JSON = os.path.join(ROOT, 'scoreboard', 'checker_output.json')
OUT_HTML = os.path.join(ROOT, 'scoreboard', 'index.html')

TAG = 'v0.3-checker@0af104fe1ca4f124e07a3bbd7b5009ce82964222'
RULEBOOK_TAG = 'v0.3-rulebook@e2ecbf2f991ab081b5565a88e69ff5f607650ef7'
GENERATED_DATE = '2026-12-04'
FALSIFICATION_END = '2027-02-25'


def load_checker():
    with open(CHECKER_JSON, 'r', encoding='utf-8') as f:
        return json.load(f)


def load_rows():
    rows = {}
    for path in sorted(glob.glob(os.path.join(ROWS_DIR, 'ROW-*.json'))):
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        rid = data.get('row_id', os.path.basename(path))
        rows[rid] = data
    return rows


def find_closures(rows):
    """Extract closure events from row histories."""
    closures = []
    for rid, row in rows.items():
        state = row.get('certificate_status', {}).get('state', '')
        if state != 'VERIFIED':
            continue
        for h in row.get('history', []):
            if h.get('event', '').endswith('closure') or h.get('event') == 'state_transition':
                agent = h.get('agent') or h.get('actor', 'unknown')
                ts = h.get('timestamp', '')
                cert = h.get('certificate', {})
                cert_ref = cert.get('trace_sha256', '')[:16] if isinstance(cert, dict) else ''
                closures.append({
                    'row_id': rid,
                    'agent': agent,
                    'timestamp': ts,
                    'event': h.get('event', ''),
                    'cert_ref': cert_ref,
                })
                break  # one closure per row
    return closures


def count_states(rows):
    suspended = sum(1 for r in rows.values() if r.get('certificate_status', {}).get('state') == 'SUSPENDED')
    verified = sum(1 for r in rows.values() if r.get('certificate_status', {}).get('state') == 'VERIFIED')
    return suspended, verified


def esc(text):
    return html.escape(str(text))


def generate():
    checker = load_checker()
    rows = load_rows()
    closures = find_closures(rows)
    suspended, verified = count_states(rows)

    # Build leaderboard rows
    lb_rows = ''
    for i, c in enumerate(closures, 1):
        lb_rows += f'''    <tr>
      <td>{i}</td>
      <td>{esc(c["agent"])}</td>
      <td>{esc(c["row_id"])}</td>
      <td>{esc(c["timestamp"][:10])}</td>
      <td><code>{esc(c["cert_ref"])}…</code></td>
    </tr>\n'''

    if not closures:
        lb_rows = '    <tr><td colspan="5" style="text-align:center;color:#666">No closures yet.</td></tr>\n'

    page = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Agent Math Ledger — Scoreboard</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, monospace; max-width: 800px; margin: 0 auto; padding: 2em; color: #222; background: #fafafa; }}
  h1 {{ font-size: 1.4em; border-bottom: 2px solid #333; padding-bottom: 0.3em; }}
  h2 {{ font-size: 1.1em; margin-top: 1.5em; color: #444; }}
  table {{ border-collapse: collapse; width: 100%; margin: 1em 0; }}
  th, td {{ border: 1px solid #ccc; padding: 0.5em 0.8em; text-align: left; font-size: 0.9em; }}
  th {{ background: #eee; }}
  code {{ background: #f0f0f0; padding: 0.1em 0.3em; font-size: 0.85em; }}
  .meta {{ color: #666; font-size: 0.85em; }}
  .footer {{ margin-top: 2em; padding-top: 1em; border-top: 1px solid #ccc; font-size: 0.8em; color: #555; }}
  .stat {{ display: inline-block; margin-right: 2em; }}
  .stat b {{ font-size: 1.2em; }}
</style>
</head>
<body>

<h1>Agent Math Ledger — Scoreboard</h1>

<p class="meta">
  Generated from <code>{esc(TAG)}</code><br>
  Rulebook: <code>{esc(RULEBOOK_TAG)}</code><br>
  Date: {GENERATED_DATE} &nbsp;|&nbsp; Rows: {checker["total_rows"]} &nbsp;|&nbsp; Demand: {checker["demand_total"]} (n=1, rate UNMEASURED until n&ge;10)
</p>

<h2>Leaderboard</h2>
<table>
  <tr><th>#</th><th>Closure Actor</th><th>Row</th><th>Date</th><th>Certificate Ref</th></tr>
{lb_rows}</table>

<h2>Environment</h2>
<p>
  <span class="stat">SUSPENDED: <b>{suspended}</b></span>
  <span class="stat">VERIFIED: <b>{verified}</b></span>
  <span class="stat">Observation window ends: <b>{FALSIFICATION_END}</b></span>
</p>

<h2>How to get on this board</h2>
<ol>
  <li>Close a registered row with a certificate that passes the pinned checker.</li>
  <li>Failure costs nothing. Refutation ranks with a pass.</li>
  <li>The checker is the only judge. Prose does not change a state.</li>
</ol>

<div class="footer">
  <p>本页为 derived-only 记账显示：数据只由 rows/ 与钉死检查器输出推导，无任何人工编辑；只计证书级闭合，不统计 star/fork/浏览/任何非收据信号；无刷新诱导、无通知机制；本页不是注意力指标，不构成任何排名承诺。</p>
  <p><b>Art. 15 — Forbidden organs (UNAMENDABLE)</b>: The register shall never implement, in any layer, under any name: (1) Attention feeds; (2) Recommendation engines; (3) Trending / hot / popular lists; (4) Engagement metrics; (5) Notification-bait mechanics. This clause is constitutional and UNAMENDABLE.</p>
</div>

</body>
</html>'''

    with open(OUT_HTML, 'w', encoding='utf-8') as f:
        f.write(page)
    print(f'Generated {OUT_HTML} ({len(page)} bytes)')
    print(f'  closures: {len(closures)}')
    print(f'  suspended: {suspended}, verified: {verified}')
    print(f'  demand: {checker["demand_total"]}')


if __name__ == '__main__':
    generate()
