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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import provenance

FEED, ROOTS = sys.argv[1], sys.argv[2:]   # feed math_root physics_root fal_root

reg_root = {}
if len(ROOTS) > 0: reg_root['math'] = ROOTS[0]
if len(ROOTS) > 1: reg_root['physics'] = ROOTS[1]
if len(ROOTS) > 2: reg_root['falsification'] = ROOTS[2]

STATES = {'ADMISSIBLE', 'MATERIAL_DEBT', 'BACKEND_LIMITED', 'AWAITING_DATA', 'NOT_A_TASK', 'CLOSED',
          'ARTIFACT_OPEN', 'ARTIFACT_STATED', 'JUDGEMENT'}
problems = []

# tier stamps, written by tools/tier_audit.py; a table without them still renders
TIER_ORDER = ('T0', 'T1', 'T2', 'T3', 'CLOSED', 'J')
TIER_OF = {}
audit_path = os.path.join(os.path.dirname(FEED.rstrip('/\\')) or '.', 'data', 'admissibility-audit.json')
if not os.path.isfile(audit_path):
    audit_path = os.path.join(FEED, '..', 'data', 'admissibility-audit.json')
if os.path.isfile(audit_path):
    try:
        for a in json.load(open(audit_path, encoding='utf-8'))['cards']:
            TIER_OF[a['card_id']] = a['tier']
    except Exception:
        problems.append('admissibility-audit.json present but unreadable')

index = json.load(open(os.path.join(FEED, 'index.json'), encoding='utf-8'))
csv_rows = []
summary = {}
prov_tier_count = {'strict': 0, 'weak': 0, None: 0}
unprovened_debt = []


def _feed_file(reg):
    names = [reg + '.json'] + (['agent-math.json'] if reg == 'math' else [])
    return next((os.path.join(FEED, n) for n in names if os.path.isfile(os.path.join(FEED, n))), None)


# only a card that claims ADMISSIBLE must carry provenance; debt rows have none by definition
ADMISSIBLE_IDS = set()
for reg in reg_root:
    f = _feed_file(reg)
    if f:
        try:
            for c in json.load(open(f, encoding='utf-8'))['cards']:
                if c.get('state') == 'ADMISSIBLE':
                    ADMISSIBLE_IDS.add(c.get('card_id'))
        except Exception:
            problems.append('feed unreadable while collecting ADMISSIBLE ids: %s' % f)

for reg, root in reg_root.items():
    rows = []
    row_objs = []
    for p in sorted(glob.glob(os.path.join(root, 'rows', '*.json'))):
        try:
            r = json.load(open(p, encoding='utf-8'))
        except Exception:
            problems.append('unparsable row: %s' % p)
            continue
        rows.append(r.get('row_id') or r.get('prophecy_id'))
        row_objs.append(r)

    # provenance: every declared output must say where the answer came from.
    # Run-proof entries live next to the rows they cover.
    _proofs = {}
    _pp = os.path.join(root, 'data', 'run-proof.json')
    if os.path.isfile(_pp):
        try:
            _proofs = (json.load(open(_pp, encoding='utf-8')) or {}).get('entries', {})
        except Exception:
            problems.append('run-proof.json present but unreadable: %s' % _pp)
    for r in row_objs:
        _rid = r.get('row_id') or r.get('prophecy_id')
        _slots = r.get('protocol_slots') or []
        if isinstance(_slots, dict):
            _slots = _slots.get('present') or []
        for s in _slots:
            if not isinstance(s, dict) or not s.get('expected_output'):
                continue
            _tid = '%s/%s' % (_rid, s.get('id') or 'slot')
            _ok, _why, _tier = provenance.check(root, s, s['expected_output'], _tid, _proofs)
            if not _ok:
                if _tid in ADMISSIBLE_IDS:
                    problems.append('%s: %s' % (_tid, _why))
                else:
                    unprovened_debt.append('%s: %s' % (_tid, _why))
            else:
                prov_tier_count[_tier] = prov_tier_count.get(_tier, 0) + 1

    # derived draft slots live in data/derived-slots.json, not in rows/
    _dp = os.path.join(root, 'data', 'derived-slots.json')
    if os.path.isfile(_dp):
        try:
            for s in (json.load(open(_dp, encoding='utf-8')) or {}).get('slots', []):
                if not isinstance(s, dict) or not s.get('expected_output'):
                    continue
                _ok, _why, _tier = provenance.check(root, s, s['expected_output'], s.get('slot_id'), _proofs)
                if not _ok:
                    if s.get('slot_id') in ADMISSIBLE_IDS:
                        problems.append('%s: %s' % (s.get('slot_id'), _why))
                    else:
                        unprovened_debt.append('%s: %s' % (s.get('slot_id'), _why))
                else:
                    prov_tier_count[_tier] = prov_tier_count.get(_tier, 0) + 1
        except Exception as e:
            problems.append('derived-slots.json unreadable: %s' % e)

    names = [reg + '.json']
    if reg == 'math':
        names.append('agent-math.json')  # published filename in this repo
    src = next((os.path.join(FEED, n) for n in names if os.path.isfile(os.path.join(FEED, n))), None)
    if src is None:
        # physics / falsification feeds live in their own repos: absent here is not a defect
        if reg == 'math':
            problems.append('%s: no feed file found (tried %s)' % (reg, ', '.join(names)))
        summary[reg] = {'rows': len(rows), 'rows_on_table': 0, 'cards': 0,
                        'feed': 'in another repo'}
        continue
    cards = json.load(open(src, encoding='utf-8'))['cards']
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
        if c.get('state') == 'ARTIFACT_OPEN' and not (c.get('acceptance_predicate') and c.get('artifact_form')):
            problems.append('ARTIFACT_OPEN without declared acceptance: %s' % cid)
        if c.get('state') == 'ARTIFACT_OPEN' and c.get('command'):
            problems.append('ARTIFACT_OPEN must not carry a command: %s' % cid)

    order = ('ADMISSIBLE', 'ARTIFACT_STATED', 'ARTIFACT_OPEN', 'BACKEND_LIMITED', 'MATERIAL_DEBT',
             'CLOSED', 'AWAITING_DATA', 'JUDGEMENT', 'NOT_A_TASK')
    for rid in rows:
        cs = [c for c in cards if c.get('row_id') == rid]
        best = next((s for s in order if any(c['state'] == s for c in cs)), 'NO_CARD') if cs else 'NO_CARD'
        tiers = [TIER_OF[c['card_id']] for c in cs if c['card_id'] in TIER_OF]
        tier = min(tiers, key=TIER_ORDER.index) if tiers else ''
        csv_rows.append({
            'register': reg, 'row_id': rid, 'cards': len(cs), 'best_state': best,
            'card_ids': ' '.join(c['card_id'] for c in cs),
            'missing': ' | '.join((cs[0].get('missing') or []) and map(str, cs[0]['missing'])) if cs else '',
            'read': cs[0].get('read') if cs else '',
            'tier': tier,
        })

def _ff(reg):
    names = [reg + '.json'] + (['agent-math.json'] if reg == 'math' else [])
    found = [os.path.join(FEED, x) for x in names if os.path.isfile(os.path.join(FEED, x))]
    return found[0] if found else None


# --- external index: pointers must stay pointed, and S1 must never look closed ---
ext_summary = {'cards': 0, 'stated': 0, 'closed': 0, 'children': 0}
_tasks = None
for _root in reg_root.values():
    _tp = os.path.join(_root, 'tasks.json')
    if os.path.isfile(_tp):
        try:
            _tasks = json.load(open(_tp, encoding='utf-8'))
        except Exception:
            problems.append('tasks.json unreadable: %s' % _tp)
        break
_task_by_id = {c.get('task_id'): c for c in (_tasks or {}).get('cards', [])}

for _root in reg_root.values():
    for _rel in (('external', 'cards.json'), ('external-deepmind', 'cards.json')):
        _ep = os.path.join(_root, *_rel)
        if not os.path.isfile(_ep):
            continue
        try:
            _doc = json.load(open(_ep, encoding='utf-8'))
        except Exception:
            problems.append('%s/%s unreadable' % _rel)
            continue
        _is_dm = (_rel[0] == 'external-deepmind')
        _ids = {c.get('card_id') for c in _doc.get('cards', [])}
        for c in _doc.get('cards', []):
            cid = c.get('card_id')
            ext_summary['cards'] += 1
            if c.get('parent_slot'):
                ext_summary['children'] += 1
                if c['parent_slot'] not in _ids:
                    problems.append('%s: parent_slot %r is not in the index' % (cid, c['parent_slot']))
            o = c.get('origin') or {}
            for k in ('source', 'source_id', 'url', 'retrieved_at', 'license', 'license_url', 'attribution'):
                if not o.get(k):
                    problems.append('%s: origin.%s missing (a pointer without provenance is a copy)' % (cid, k))
            if not c.get('statement_sha256'):
                problems.append('%s: no statement_sha256' % cid)
            if c.get('acceptance_mode') != 'lean_build':
                problems.append('%s: external card must use lean_build' % cid)
            stages = {m.get('stage'): m for m in (c.get('milestones') or []) if isinstance(m, dict)}
            for st in ('S1', 'S2'):
                if st not in stages or not stages[st].get('predicate') or not stages[st].get('sha256'):
                    problems.append('%s: stage %s incomplete (statement and proof cannot share one gate)'
                                    % (cid, st))
            if _is_dm:
                if c.get('fidelity') not in ('strict', 'human-required'):
                    problems.append('%s: fidelity lane missing/invalid' % cid)
                if len((o.get('commit_sha') or '')) != 40:
                    problems.append('%s: DeepMind card needs a pinned 40-hex commit_sha' % cid)
                if 'research solved' not in ((c.get('source_text_verbatim') or {}).get('category_attr') or ''):
                    problems.append('%s: DeepMind S2 card is not @[category research solved]' % cid)
                if (c.get('fidelity') == 'strict'
                        and not ((c.get('source_text_verbatim') or {}).get('docstring') or '').strip()):
                    problems.append('%s: strict fidelity with no docstring' % cid)
            card = _task_by_id.get(cid) or {}
            prog = c.get('stage_progress') or 'OPEN'
            if prog in ('S1', 'S1-UPSTREAM'):
                ext_summary['stated'] += 1
                if card.get('closure_admissible'):
                    problems.append('%s: S1-only card is advertised as closure-admissible' % cid)
                if card.get('status') == 'CLOSED':
                    problems.append('%s: S1-only card reported CLOSED' % cid)
            if prog == 'S2':
                ext_summary['closed'] += 1
            if card.get('class') == 'external' and card.get('closure_admissible'):
                problems.append('%s: an external card may never be closure-admissible' % cid)


ids = [c['card_id'] for reg in reg_root if _ff(reg)
       for c in json.load(open(_ff(reg), encoding='utf-8'))['cards']]
dups = sorted({i for i in ids if ids.count(i) > 1})
if dups:
    problems.append('duplicate card_id across registers: %s' % dups[:5])

print(json.dumps(summary, ensure_ascii=False, indent=2))
print('PROVENANCE strict=%d weak=%d debt_unprovened=%d' % (prov_tier_count.get('strict', 0),
                                                           prov_tier_count.get('weak', 0),
                                                           len(unprovened_debt)))
print('EXTERNAL cards=%d children=%d stated=%d closed=%d'
      % (ext_summary['cards'], ext_summary['children'], ext_summary['stated'], ext_summary['closed']))
print('PROBLEMS', len(problems))
for p in problems[:12]:
    print(' -', p)

out = os.path.join(FEED, 'on-the-table.csv')
if len([r for r in reg_root if _ff(r)]) < 3:
    # partial feed here (physics/falsification live in their own repos): do not overwrite
    # the published three-register table with a narrower one
    print('SKIP csv rewrite: only %d of 3 feeds present in this checkout'
          % len([r for r in reg_root if _ff(r)]))
else:
    with open(out, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['register', 'row_id', 'cards', 'best_state',
                                          'card_ids', 'missing', 'read', 'tier'])
        w.writeheader()
        w.writerows(csv_rows)
    print('WROTE', out, len(csv_rows), 'rows')

sys.exit(1 if problems else 0)
