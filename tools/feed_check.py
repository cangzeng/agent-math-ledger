"""Verify that every row is on the table, once, with an honest state.

Checks, per register:
  coverage   every row_id in <root>/rows/*.json appears in >=1 card
  unique     card_id is unique across the whole feed
  wellformed no card has a null/None id fragment, ADMISSIBLE always carries a command
  states     the four states are the only values used

Also writes on-the-table.csv: one line per ROW (not per card), which is the number
the user asked about ("185 rows").
"""
import csv, glob, json, os, sys

FEED, ROOTS = sys.argv[1], sys.argv[2:]   # feed math_root physics_root fal_root

reg_root = {}
if len(ROOTS) > 0: reg_root['math'] = ROOTS[0]
if len(ROOTS) > 1: reg_root['physics'] = ROOTS[1]
if len(ROOTS) > 2: reg_root['falsification'] = ROOTS[2]

STATES = {'ADMISSIBLE', 'MATERIAL_DEBT', 'BACKEND_LIMITED', 'AWAITING_DATA', 'CLOSED'}
problems = []

index = json.load(open(os.path.join(FEED, 'index.json'), encoding='utf-8'))
csv_rows = []
summary = {}

for reg, root in reg_root.items():
    rows = []
    for p in sorted(glob.glob(os.path.join(root, 'rows', '*.json'))):
        try:
            r = json.load(open(p, encoding='utf-8'))
        except Exception:
            problems.append('unparsable row: %s' % p)
            continue
        rows.append(r.get('row_id') or r.get('prophecy_id'))

    cards = json.load(open(os.path.join(FEED, reg + '.json'), encoding='utf-8'))['cards']
    covered = {c.get('row_id') for c in cards}

    missing_rows = [x for x in rows if x not in covered]
    dup_rows = [x for x in rows if rows.count(x) > 1]
    orphans = [c['card_id'] for c in cards if c.get('row_id') not in set(rows)]

    if missing_rows:
        problems.append('%s: %d rows have no card: %s' % (reg, len(missing_rows), missing_rows[:6]))
    if dup_rows:
        problems.append('%s: duplicate row ids: %s' % (reg, sorted(set(dup_rows))[:6]))
    if orphans:
        problems.append('%s: %d cards point at unknown rows: %s' % (reg, len(orphans), orphans[:4]))

    summary[reg] = {
        'rows': len(rows),
        'rows_on_table': len([x for x in rows if x in covered]),
        'cards': len(cards),
    }

    for c in cards:
        cid = c.get('card_id') or ''
        if 'None' in cid or cid.endswith('/'):
            problems.append('bad card_id: %r' % cid)
        if c.get('state') not in STATES:
            problems.append('bad state %r on %s' % (c.get('state'), cid))
        if c.get('state') == 'ADMISSIBLE' and not c.get('command'):
            problems.append('ADMISSIBLE without command: %s' % cid)

    for rid in rows:
        cs = [c for c in cards if c.get('row_id') == rid]
        best = 'ADMISSIBLE' if any(c['state'] == 'ADMISSIBLE' for c in cs) else \
               ('BACKEND_LIMITED' if any(c['state'] == 'BACKEND_LIMITED' for c in cs) else
                ('MATERIAL_DEBT' if any(c['state'] == 'MATERIAL_DEBT' for c in cs) else 'AWAITING_DATA', 'CLOSED'))
        csv_rows.append({
            'register': reg, 'row_id': rid, 'cards': len(cs), 'best_state': best,
            'card_ids': ' '.join(c['card_id'] for c in cs),
            'missing': ' | '.join((cs[0].get('missing') or []) and map(str, cs[0]['missing'])) if cs else '',
            'read': cs[0].get('read') if cs else '',
        })

ids = [c['card_id'] for reg in reg_root for c in json.load(open(os.path.join(FEED, reg + '.json'), encoding='utf-8'))['cards']]
dups = sorted({i for i in ids if ids.count(i) > 1})
if dups:
    problems.append('duplicate card_id across registers: %s' % dups[:5])

print(json.dumps(summary, ensure_ascii=False, indent=2))
print('PROBLEMS', len(problems))
for p in problems[:12]:
    print(' -', p)

out = os.path.join(FEED, 'on-the-table.csv')
with open(out, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['register', 'row_id', 'cards', 'best_state', 'card_ids', 'missing', 'read'])
    w.writeheader()
    w.writerows(csv_rows)
print('WROTE', out, len(csv_rows), 'rows')
