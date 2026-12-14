#!/usr/bin/env python3
"""supply_meter.py — print the supply side as a thermometer, never as a target.

Reads `feed_check.py`'s own verdict and restates the three numbers that
describe how thin the register's evidence supply actually is:

    rows_on_table / cards        is the table complete
    strict vs weak provenance    how much of it is newly evidenced
    feeds present in this checkout

It deliberately has no threshold and no failure mode: a low strict share is
a fact about demand (who supplies strict evidence), not a build error, and
any code change that raises the share without new evidence is index massage.
Under ten external closure events every ratio here is UNMEASURED; the raw
counts are all that may be reported.
"""
import os
import re
import subprocess
import sys

# usage: python tools/supply_meter.py [root ...]   (roots default to '.')
FEED = 'feed'
ROOTS = sys.argv[1:] if len(sys.argv) > 1 else ['.']


def run():
    cmd = [sys.executable, os.path.join('tools', 'feed_check.py'), FEED] + ROOTS
    out = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8')
    return (out.stdout or '') + (out.stderr or '')


def main():
    text = run()

    rows = re.search(r'"rows":\s*(\d+)', text)
    on_table = re.search(r'"rows_on_table":\s*(\d+)', text)
    cards = re.search(r'"cards":\s*(\d+)', text)
    prov = re.search(r'PROVENANCE\s+strict=(\d+)\s+weak=(\d+)\s+debt_unprovened=(\d+)', text)
    feeds = re.search(r'only\s+(\d+)\s+of\s+(\d+)\s+feeds', text)

    def g(m, i=1):
        return m.group(i) if m else '?'

    strict, weak, debt = g(prov), g(prov, 2), g(prov, 3)
    try:
        share = '%.1f%%' % (100.0 * int(strict) / (int(strict) + int(weak) + int(debt)))
    except Exception:
        share = '?'
    feeds_present = '%s/%s' % (g(feeds), g(feeds, 2)) if feeds else '3/3'

    print('METER  rows_on_table=%s/%s  cards=%s  strict=%s weak=%s debt=%s  '
          'strict_share=%s  feeds_present=%s'
          % (g(on_table), g(rows), g(cards), strict, weak, debt, share, feeds_present))
    print('METER  note: raw counts only; under ten external closures every ratio is UNMEASURED '
          '(this instrument is a thermometer, not a target)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
