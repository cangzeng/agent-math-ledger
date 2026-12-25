#!/usr/bin/env python3
"""Generate the T0-free external queue.

A stranger agent handed "WORK-ORDERS.md, skip T0" will still see the cheapest
items in that file (T0 run receipts and T0 provenance upgrades) and may pick
them.  This tool removes that choice by construction: it writes a single queue
that contains NO T0 card and NO T0-equivalent run receipt.

Excluded work-order kinds (and why):
  R-runnable     35  pinned-command run receipts: 8 main T0 cards + 27 physics
                     ADMISSIBLE run cards (same easy run-receipt layer)
  A-provenance    7  T0 provenance upgrades only (all T0)
  C-ratify-queue  1  registrar property, not external work
  F-standing      1  frozen until trigger, not startable now

Included work-order kinds: E-external-S1, E-external-S2, B-artifact, C-run-once.
Included T2 lane: all 27 T2 action cards + 1 supplementary 0209 split action.

Run:
  python3 tools/non_t0_queue.py . --write
  python3 tools/non_t0_queue.py . --check
  python3 tools/non_t0_queue.py . --selftest
"""
import argparse
import collections
import json
import os
import sys

SCHEMA = 'aml-non-t0-queue/v1'
SOURCE = 'https://github.com/cangzeng/agent-math-ledger'
INCLUDE_KINDS = ('E-external-S1', 'E-external-S2', 'B-artifact', 'C-run-once')
EXCLUDE_REASONS = {
    'R-runnable': 'pinned-command run receipt: 8 main T0 cards + 27 physics ADMISSIBLE run cards (same easy run-receipt layer)',
    'A-provenance': 'T0 provenance upgrade only; all 7 are T0 and T0 is skipped',
    'C-ratify-queue': 'registrar property, not external agent work',
    'F-standing': 'frozen until trigger, not startable now',
}
GROUP_ORDER = [
    'E-external-S1',
    'E-external-S2',
    'B-artifact',
    'C-run-once',
    'T2/data_artifact',
    'T2/formalization_rfp',
    'T2/formalization_compete',
    'T2/research_definition',
    'T2/supplementary_split',
]
GROUP_TITLES = {
    'E-external-S1': 'E-external-S1 — Lean statement bundle',
    'E-external-S2': 'E-external-S2 — Lean proof bundle',
    'B-artifact': 'B-artifact — declared artifact bundle',
    'C-run-once': 'C-run-once — one honest run from ADMISSIBLE',
    'T2/data_artifact': 'T2 data bounty — manifest + evidence',
    'T2/formalization_rfp': 'T2 formalization RFP — candidate definition draft',
    'T2/formalization_compete': 'T2 formalization competition — competing definition draft',
    'T2/research_definition': 'T2 research definition — candidate research contract',
    'T2/supplementary_split': 'T2 supplementary — 0209 split proposal',
}
T2_GROUP = {
    'data_artifact': 'T2/data_artifact',
    'formalization_rfp': 'T2/formalization_rfp',
    'formalization_compete': 'T2/formalization_compete',
    'research_definition': 'T2/research_definition',
    'split_proposal': 'T2/supplementary_split',
}


def load_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def normalize_work_order(o):
    forbidden = o.get('forbidden')
    if isinstance(forbidden, str):
        forbidden = [forbidden]
    return {
        'id': o['id'],
        'group': o['kind'],
        'source': 'work_order',
        'deliverable_type': o.get('deliverable_type'),
        'task_id': o.get('task_id'),
        'row_id': o.get('row_id'),
        'slot_id': o.get('slot_id'),
        'statement': o.get('statement'),
        'do': o.get('do'),
        'validate': o.get('accept'),
        'pass_condition': 'the order accept command; paste raw stdout/stderr and exit code; never self-close',
        'forbidden': forbidden or [],
        'submission': 'one PR for this ID; paste raw validator output and the Agent trailer',
        'read': 'WORK-ORDERS.md / data/work-orders.json (full fields; this item is mirrored in the queue JSON)',
        'effort_min': o.get('effort_min'),
    }


def normalize_t2(a, supplementary=False):
    group = T2_GROUP.get(a.get('lane'), 'T2/supplementary_split')
    if supplementary:
        group = 'T2/supplementary_split'
    return {
        'id': a['action_id'],
        'group': group,
        'source': 't2_supplementary' if supplementary else 't2_action',
        'deliverable_type': a.get('deliverable_type'),
        'task_id': a.get('card_id'),
        'row_id': a.get('row_id'),
        'slot_id': a.get('slot_id'),
        'statement': a.get('obligation_quote'),
        'do': a.get('deliverable'),
        'validate': a.get('validate_command'),
        'pass_condition': a.get('pass_condition'),
        'forbidden': list(a.get('forbidden') or []),
        'submission': a.get('submission'),
        'submission_path': a.get('submission_path'),
        'required_files': a.get('required_files'),
        'read': 'T2-ACTIONS.md / data/t2-actions.json (full fields; this item is mirrored in the queue JSON)',
        'effort_min': a.get('effort_min'),
    }


def order_key(item):
    try:
        g = GROUP_ORDER.index(item['group'])
    except ValueError:
        g = len(GROUP_ORDER)
    ident = item['id']
    num = 0
    if ident.startswith('WO-'):
        try:
            num = int(ident[3:])
        except ValueError:
            num = 0
    return (g, num, ident)


def build_queue_from(work_orders, audit, t2):
    tiers = {c['card_id']: c.get('tier') for c in audit.get('cards', [])}
    t0_cards = {c['card_id'] for c in audit.get('cards', []) if c.get('tier') == 'T0'}
    items = []
    excluded = collections.Counter()
    for o in work_orders.get('orders', []):
        kind = o.get('kind')
        if kind in INCLUDE_KINDS:
            if o.get('task_id') in t0_cards or tiers.get(o.get('task_id')) == 'T0':
                raise ValueError('included work order points at T0 card: %s' % o.get('id'))
            items.append(normalize_work_order(o))
        else:
            excluded[kind] += 1
            if kind not in EXCLUDE_REASONS:
                raise ValueError('unknown work-order kind: %s' % kind)
    for a in t2.get('actions', []):
        items.append(normalize_t2(a))
    for a in t2.get('supplementary_actions', []):
        items.append(normalize_t2(a, supplementary=True))
    items.sort(key=order_key)
    for item in items:
        if item.get('task_id') in t0_cards:
            raise ValueError('T0 card leaked into non-T0 queue: %s' % item.get('id'))
    counts = {
        'work_orders': sum(1 for x in items if x['source'] == 'work_order'),
        't2_actions': sum(1 for x in items if x['source'] == 't2_action'),
        'supplementary_actions': sum(1 for x in items if x['source'] == 't2_supplementary'),
        'total': len(items),
    }
    excluded_by_kind = {k: excluded[k] for k in EXCLUDE_REASONS if excluded[k]}
    return {
        'schema': SCHEMA,
        'derived_only': True,
        'source': SOURCE,
        'rule': ('T0-free external queue. Contains no T0 card and no T0-equivalent '
                 'run receipt. Pick one ID, produce only its deliverable_type, run '
                 'its validator, open one PR, and never self-close.'),
        'excluded': {
            'policy': 'T0 is skipped; R-runnable and A-provenance are also excluded so a stranger cannot pick the cheapest run receipt',
            'by_kind': excluded_by_kind,
            'reasons': EXCLUDE_REASONS,
            't0_cards_in_audit': sorted(t0_cards),
        },
        'counts': counts,
        'groups': {g: sum(1 for x in items if x['group'] == g) for g in GROUP_ORDER if any(x['group'] == g for x in items)},
        'items': items,
    }


def build_queue(root):
    work_orders = load_json(os.path.join(root, 'data', 'work-orders.json'))
    audit = load_json(os.path.join(root, 'data', 'admissibility-audit.json'))
    t2 = load_json(os.path.join(root, 'data', 't2-actions.json'))
    return build_queue_from(work_orders, audit, t2)


def render_md(q):
    lines = []
    lines.append('# Non-T0 external queue')
    lines.append('')
    lines.append('**Use this file when the dispatch says skip T0 / work on non-T0.** '
                 'It contains **0 T0 cards** and **0 T0-equivalent run receipts**. '
                 'Do not select work from `WORK-ORDERS.md` for a skip-T0 dispatch: that file '
                 'still contains T0 orders and its cheapest items are exactly those run receipts.')
    lines.append('')
    lines.append('Generated by `tools/non_t0_queue.py` from `data/work-orders.json`, '
                 '`data/admissibility-audit.json` and `data/t2-actions.json`. '
                 'Full `do` / `validate` / `forbidden` for every item is in `data/non-t0-queue.json`.')
    lines.append('')
    c = q['counts']
    lines.append('## Counts')
    lines.append('')
    lines.append('| source | items |')
    lines.append('|---|---:|')
    lines.append('| work orders | %d |' % c['work_orders'])
    lines.append('| T2 action cards | %d |' % c['t2_actions'])
    lines.append('| T2 supplementary | %d |' % c['supplementary_actions'])
    lines.append('| **total entries** | **%d** |' % c['total'])
    lines.append('')
    lines.append('## Take one ID')
    lines.append('')
    lines.append('1. Pick one `id` below (or one `id` in `data/non-t0-queue.json`).')
    lines.append('2. Read its `deliverable_type`, `do`, `validate`, `pass_condition`, `forbidden` in the JSON.')
    lines.append('3. Produce only that deliverable, run `validate`, paste raw stdout/stderr and exit code in one PR.')
    lines.append('4. Never self-close, pin, change a tier, or claim acceptance/receipt/credit.')
    lines.append('')
    lines.append('## Excluded by construction')
    lines.append('')
    lines.append('| excluded kind | count | why |')
    lines.append('|---|---:|---|')
    for k in EXCLUDE_REASONS:
        n = q['excluded']['by_kind'].get(k, 0)
        lines.append('| `%s` | %d | %s |' % (k, n, q['excluded']['reasons'][k]))
    lines.append('')
    lines.append('Also absent: 171 T3 cards with no work order or action card (no acceptance yet); '
                 'J 76 are not tasks; CLOSED 23 have no work.')
    lines.append('')
    for group in GROUP_ORDER:
        rows = [x for x in q['items'] if x['group'] == group]
        if not rows:
            continue
        lines.append('## %s (%d)' % (GROUP_TITLES[group], len(rows)))
        lines.append('')
        lines.append('| id | card / task | effort | deliverable_type | validate |')
        lines.append('|---|---|---:|---|---|')
        for x in rows:
            validate = (x.get('validate') or '').replace('|', '/').replace('\n', ' ')
            if len(validate) > 130:
                validate = validate[:127] + '...'
            effort = x.get('effort_min') if x.get('effort_min') is not None else ''
            lines.append('| `%s` | `%s` | %s | `%s` | %s |' % (
                x['id'], x.get('task_id') or '', effort, x.get('deliverable_type') or '', validate))
        lines.append('')
    lines.append('## Companion files')
    lines.append('')
    lines.append('- `data/non-t0-queue.json` — full queue, all fields')
    lines.append('- `EXTERNAL-AGENT-START.md` — reading rules and dispatch snippets')
    lines.append('- `T2-ACTIONS.md` — T2 action cards only')
    lines.append('- `WORK-ORDERS.md` — complete work orders, **includes T0**; do not use it to pick for a skip-T0 dispatch')
    lines.append('')
    return '\n'.join(lines)


def write_outputs(root, q):
    jpath = os.path.join(root, 'data', 'non-t0-queue.json')
    mpath = os.path.join(root, 'NON-T0-QUEUE.md')
    with open(jpath, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(q, f, ensure_ascii=False, indent=2)
        f.write('\n')
    with open(mpath, 'w', encoding='utf-8', newline='\n') as f:
        f.write(render_md(q))


def check_outputs(root, q):
    jpath = os.path.join(root, 'data', 'non-t0-queue.json')
    mpath = os.path.join(root, 'NON-T0-QUEUE.md')
    expected = {
        jpath: json.dumps(q, ensure_ascii=False, indent=2) + '\n',
        mpath: render_md(q),
    }
    bad = []
    for path, content in expected.items():
        if not os.path.isfile(path):
            bad.append((path, 'missing'))
            continue
        with open(path, encoding='utf-8') as f:
            actual = f.read()
        if actual != content:
            bad.append((path, 'differs'))
    return bad


def selftest(root):
    # 1. synthetic: include kinds only; T0/runnable never leak
    wo = {'orders': [
        {'id': 'WO-001', 'kind': 'C-run-once', 'deliverable_type': 'run_receipt', 'task_id': 'ROW-1/S1', 'row_id': 'ROW-1', 'slot_id': 'S1', 'statement': 's', 'do': 'd', 'accept': 'a', 'forbidden': 'f', 'effort_min': 15},
        {'id': 'WO-002', 'kind': 'R-runnable', 'deliverable_type': 'run_receipt', 'task_id': 'ROW-2/S2', 'row_id': 'ROW-2', 'slot_id': 'S2', 'statement': 's', 'do': 'd', 'accept': 'a', 'forbidden': 'f', 'effort_min': 15},
        {'id': 'WO-003', 'kind': 'A-provenance', 'deliverable_type': 'provenance_upgrade', 'task_id': 'ROW-2/S2', 'row_id': 'ROW-2', 'slot_id': 'S2', 'statement': 's', 'do': 'd', 'accept': 'a', 'forbidden': 'f', 'effort_min': 30},
        {'id': 'WO-004', 'kind': 'B-artifact', 'deliverable_type': 'artifact_bundle', 'task_id': 'ROW-3/S3', 'row_id': 'ROW-3', 'slot_id': 'S3', 'statement': 's', 'do': 'd', 'accept': 'a', 'forbidden': 'f', 'effort_min': 45},
        {'id': 'WO-005', 'kind': 'E-external-S1', 'deliverable_type': 'lean_statement_bundle', 'task_id': 'EXT-1', 'row_id': None, 'slot_id': None, 'statement': 's', 'do': 'd', 'accept': 'a', 'forbidden': 'f', 'effort_min': 60},
        {'id': 'WO-006', 'kind': 'C-ratify-queue', 'deliverable_type': 'registrar_request', 'task_id': None, 'row_id': None, 'slot_id': None, 'statement': 's', 'do': 'd', 'accept': 'a', 'forbidden': 'f', 'effort_min': 15},
        {'id': 'WO-007', 'kind': 'F-standing', 'deliverable_type': 'frozen_standing_order', 'task_id': None, 'row_id': None, 'slot_id': None, 'statement': 's', 'do': 'd', 'accept': 'a', 'forbidden': 'f', 'effort_min': 480},
    ]}
    audit = {'cards': [{'card_id': 'ROW-1/S1', 'tier': 'T3'}, {'card_id': 'ROW-2/S2', 'tier': 'T0'}, {'card_id': 'ROW-3/S3', 'tier': 'T3'}]}
    t2 = {'actions': [{'action_id': 'T2-ACT-ROW-9-S9', 'card_id': 'ROW-9/S9', 'row_id': 'ROW-9', 'slot_id': 'S9', 'lane': 'data_artifact', 'deliverable_type': 'aml-t2-data-submission/v1', 'obligation_quote': 'q', 'deliverable': 'd', 'validate_command': 'v', 'pass_condition': 'p', 'forbidden': ['f'], 'submission': 's', 'submission_path': 'sub', 'required_files': ['sub'], 'effort_min': 30}], 'supplementary_actions': []}
    q = build_queue_from(wo, audit, t2)
    got = [x['id'] for x in q['items']]
    assert got == ['WO-005', 'WO-004', 'WO-001', 'T2-ACT-ROW-9-S9'], got
    assert q['counts']['work_orders'] == 3 and q['counts']['total'] == 4
    assert 'WO-002' not in got and 'WO-003' not in got and 'WO-006' not in got and 'WO-007' not in got
    # 2. poison: an included kind pointing at a T0 card must raise
    bad_wo = {'orders': [{'id': 'WO-999', 'kind': 'B-artifact', 'task_id': 'ROW-2/S2'}]}
    try:
        build_queue_from(bad_wo, audit, {'actions': [], 'supplementary_actions': []})
    except ValueError:
        pass
    else:
        raise AssertionError('T0 leak did not raise')
    # 3. real tree counts and invariant
    q = build_queue(root)
    assert q['counts'] == {'work_orders': 258, 't2_actions': 27, 'supplementary_actions': 1, 'total': 286}, q['counts']
    audit = load_json(os.path.join(root, 'data', 'admissibility-audit.json'))
    t0 = {c['card_id'] for c in audit['cards'] if c.get('tier') == 'T0'}
    assert not any(x['task_id'] in t0 for x in q['items'])
    assert q['excluded']['by_kind'] == {'R-runnable': 35, 'A-provenance': 7, 'C-ratify-queue': 1, 'F-standing': 1}, q['excluded']['by_kind']
    print('NON-T0-QUEUE-SELFTEST OK 6 checks')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('root', nargs='?', default='.')
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--selftest', action='store_true')
    args = ap.parse_args()
    root = os.path.abspath(args.root)
    if args.selftest:
        selftest(root)
        return
    q = build_queue(root)
    if args.write:
        write_outputs(root, q)
        print('NON-T0-QUEUE WRITE OK items=%d work_orders=%d t2_actions=%d supplementary=%d' % (
            q['counts']['total'], q['counts']['work_orders'], q['counts']['t2_actions'], q['counts']['supplementary_actions']))
        return
    if args.check:
        bad = check_outputs(root, q)
        if bad:
            for path, why in bad:
                print('NON-T0-QUEUE CHECK FAILED: %s %s' % (path, why))
            sys.exit(1)
        print('NON-T0-QUEUE CHECK OK items=%d work_orders=%d t2_actions=%d supplementary=%d' % (
            q['counts']['total'], q['counts']['work_orders'], q['counts']['t2_actions'], q['counts']['supplementary_actions']))
        return
    print('NON-T0-QUEUE INFO items=%d' % q['counts']['total'])


if __name__ == '__main__':
    main()