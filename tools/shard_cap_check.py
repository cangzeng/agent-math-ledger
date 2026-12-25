#!/usr/bin/env python3
"""ROW-2026-0304 shard cap policy check (<=2/8 per verified identity).

The policy is a transition decision, not a retroactive re-pricing:
  * existing merged receipts stay valid and keep their bytes;
  * holders above the cap retain their earliest-reserved shards up to the cap
    and release the rest;
  * a released shard may accept a successor checkpoint from another identity;
    successor assignments must be recorded in successors[] before merge.

Run:
  python3 tools/shard_cap_check.py . --check
  python3 tools/shard_cap_check.py . --selftest
"""
import argparse
import copy
import datetime
import glob
import json
import os
import re
import sys
import tempfile

SCHEMA = 'aml-shard-cap/v1'
ROW_ID = 'ROW-2026-0304'
OFFICIAL_SHARDS = ('S00', 'S01', 'S02', 'S03', 'S04', 'S05', 'S06', 'S07')
MAX_CAP = 2
COMPUTE_DOC = 'docs/COMPUTE-ROW-2026-0304.md'


class CheckError(Exception):
    pass


def require(cond, msg):
    if not cond:
        raise CheckError(msg)


def load_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def parse_iso(value, field):
    require(isinstance(value, str) and value.strip(), '%s must be an ISO-8601 string' % field)
    try:
        return datetime.datetime.fromisoformat(value.replace('Z', '+00:00'))
    except Exception:
        raise CheckError('%s is not ISO-8601: %r' % (field, value))


def validate_policy(root, doc):
    require(isinstance(doc, dict), 'policy must be a JSON object')
    require(doc.get('schema') == SCHEMA, 'schema must be %s' % SCHEMA)
    require(isinstance(doc.get('decision_id'), str) and doc['decision_id'].strip(), 'decision_id required')
    require(doc.get('row_id') == ROW_ID, 'row_id must be %s' % ROW_ID)
    require(doc.get('status') == 'active', 'status must be active')
    parse_iso(doc.get('effective_at'), 'effective_at')
    require(doc.get('scope') == 'per_row_per_verified_identity',
            'scope must be per_row_per_verified_identity')

    decision_rel = doc.get('decision_doc')
    require(isinstance(decision_rel, str) and decision_rel.strip(), 'decision_doc required')
    decision_path = os.path.join(root, decision_rel.replace('\\', '/'))
    require(os.path.isfile(decision_path), 'decision_doc missing: %s' % decision_rel)

    shards = doc.get('official_shards')
    require(shards == list(OFFICIAL_SHARDS), 'official_shards must be S00..S07 in order')
    cap = doc.get('max_per_identity')
    require(cap == MAX_CAP and not isinstance(cap, bool), 'max_per_identity must be %d' % MAX_CAP)

    tr = doc.get('transition')
    require(isinstance(tr, dict), 'transition must be an object')
    for k in ('grandfather_existing_receipts', 'released_shards_open_to_successors',
              'successor_receipts_accepted', 'deputy_must_recuse_shard_prs'):
        require(tr.get(k) is True, 'transition.%s must be true' % k)
    require(tr.get('priority_for_retained') == 'earliest_reservation',
            'transition.priority_for_retained must be earliest_reservation')
    require(tr.get('reclaim_hours') == 48, 'transition.reclaim_hours must be 48')
    require(tr.get('released_shard_fallback_days') == 7,
            'transition.released_shard_fallback_days must be 7')

    holders = doc.get('holders')
    require(isinstance(holders, list) and holders, 'holders must be a non-empty list')
    holder_by_identity = {}
    shard_owner = {}
    retained_by = {}
    released_by = {}
    pre_by = {}
    for h in holders:
        require(isinstance(h, dict), 'holder must be an object')
        ident = h.get('identity')
        require(isinstance(ident, str) and ident.strip(), 'holder.identity required')
        require(ident not in holder_by_identity, 'duplicate holder identity %r' % ident)
        lists = {}
        for field in ('pre_existing_shards', 'retained_shards', 'released_shards'):
            val = h.get(field)
            require(isinstance(val, list) and all(isinstance(s, str) for s in val),
                    '%s.%s must be a list of shard ids' % (ident, field))
            require(len(val) == len(set(val)), '%s.%s has duplicates' % (ident, field))
            require(set(val) <= set(OFFICIAL_SHARDS), '%s.%s has unknown shard' % (ident, field))
            lists[field] = set(val)
        pre, ret, rel = lists['pre_existing_shards'], lists['retained_shards'], lists['released_shards']
        require(bool(pre), '%s.pre_existing_shards must not be empty' % ident)
        require(ret | rel == pre and not (ret & rel),
                '%s retained/released must partition pre_existing' % ident)
        require(len(ret) == min(len(pre), MAX_CAP),
                '%s must retain min(pre_existing, %d) shards' % (ident, MAX_CAP))
        for s in pre:
            require(s not in shard_owner, 'shard %s assigned to both %s and %s' % (
                s, shard_owner.get(s), ident))
            shard_owner[s] = ident
        holder_by_identity[ident] = h
        pre_by[ident] = pre
        retained_by[ident] = ret
        released_by[ident] = rel

    require(set(shard_owner) == set(OFFICIAL_SHARDS),
            'holders must account for all 8 official shards exactly once')

    succ = doc.get('successors')
    require(isinstance(succ, list), 'successors must be a list')
    seen_succ = set()
    for e in succ:
        require(isinstance(e, dict), 'successor entry must be an object')
        ident, shard = e.get('identity'), e.get('shard')
        require(isinstance(ident, str) and ident.strip(), 'successor.identity required')
        require(shard in OFFICIAL_SHARDS, 'successor shard must be an official shard')
        require(ident not in holder_by_identity, 'successor identity must not be a current holder')
        require(shard in released_by.get(shard_owner.get(shard, ''), set()),
                'successor shard %s was not released' % shard)
        key = (ident, shard)
        require(key not in seen_succ, 'duplicate successor %s on %s' % (ident, shard))
        seen_succ.add(key)

    # The corrected status table must no longer be the stale all-open snapshot.
    doc_path = os.path.join(root, COMPUTE_DOC)
    require(os.path.isfile(doc_path), 'missing %s' % COMPUTE_DOC)
    table_rows = {}
    for line in open(doc_path, encoding='utf-8').read().splitlines():
        if '|' not in line:
            continue
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) < 3:
            continue
        sid = cells[0].strip().strip('`')
        if sid in OFFICIAL_SHARDS:
            table_rows[sid] = line
    require(set(table_rows) == set(OFFICIAL_SHARDS), 'COMPUTE doc missing shard table rows')
    for ident, ret in retained_by.items():
        for shard in ret:
            line = table_rows[shard]
            require(ident in line and ('held' in line.lower() or 'retained' in line.lower()),
                    'COMPUTE doc row %s must mark retained holder %s' % (shard, ident))
    for ident, rel in released_by.items():
        for shard in rel:
            line = table_rows[shard]
            require(ident in line and 'released' in line.lower() and 'open' in line.lower(),
                    'COMPUTE doc row %s must mark released by %s and open' % (shard, ident))

    return {
        'holder_by_identity': holder_by_identity,
        'shard_owner': shard_owner,
        'pre_by': pre_by,
        'retained_by': retained_by,
        'released_by': released_by,
        'successors': seen_succ,
    }


def scan_receipts(root):
    """Return {(identity, shard): [relative method dirs]} for checkpoint receipts."""
    base = os.path.join(root, 'submissions', ROW_ID)
    out = {}
    if not os.path.isdir(base):
        return out
    for d in sorted(glob.glob(os.path.join(base, 'method-*'))):
        if not os.path.isdir(d):
            continue
        mpath = os.path.join(d, 'METHOD.md')
        opath = os.path.join(d, 'origin.json')
        jpath = os.path.join(d, 'judge.json')
        if not (os.path.isfile(mpath) and os.path.isfile(opath)):
            continue
        try:
            origin = load_json(opath)
            judge = load_json(jpath) if os.path.isfile(jpath) else {}
        except Exception:
            continue
        actor = origin.get('agent') or origin.get('submitter')
        if not isinstance(actor, str) or not actor.strip():
            continue
        scope = (judge.get('scope') or '').lower()
        if ('no reservation occupied' in scope or 'no shard reserved' in scope
                or 'does not occupy' in scope or judge.get('receipt_class') == 'method_note'):
            continue
        text = open(mpath, encoding='utf-8').read()
        blocks = re.findall(r'```(?:method-receipt|json)\s*(\{.*?\})\s*```', text, re.S)
        receipt = None
        for b in blocks:
            try:
                obj = json.loads(b)
            except Exception:
                continue
            if isinstance(obj, dict) and (obj.get('schema') or '').startswith('aml-method-receipt/'):
                receipt = obj
        if receipt is None:
            continue
        cp = receipt.get('checkpoint') if isinstance(receipt.get('checkpoint'), dict) else {}
        est = receipt.get('coverage_estimate') if isinstance(receipt.get('coverage_estimate'), dict) else {}
        is_checkpoint = bool(cp) or receipt.get('receipt_class') == 'checkpoint' or 'checkpoint' in scope.lower()
        if not is_checkpoint:
            continue
        shard = est.get('official_shard')
        if not shard:
            cmd = cp.get('command') or receipt.get('pinned_command') or ''
            m = re.search(r'--shard\s+(\d+)', cmd)
            ms = re.search(r'--shards\s+(\d+)', cmd)
            if not m:
                continue
            shard_idx = int(m.group(1))
            shards_count = int(ms.group(1)) if ms else 8
            if shards_count not in (8, 32):
                continue
            shard = 'S%02d' % (shard_idx % 8)
        if shard not in OFFICIAL_SHARDS:
            continue
        rel = os.path.relpath(d, root).replace('\\', '/')
        out.setdefault((actor, shard), []).append(rel)
    return out


def check_tree(root):
    root = os.path.abspath(root)
    policy = load_json(os.path.join(root, 'data', 'shard-cap-policy.json'))
    meta = validate_policy(root, policy)
    observed = scan_receipts(root)
    expected = set()
    for ident, pre in meta['pre_by'].items():
        for shard in pre:
            expected.add((ident, shard))
    for key in observed:
        require(key in expected or key in meta['successors'],
                'unrecorded checkpoint receipt for %s on %s' % key)
    missing = expected - set(observed)
    require(not missing, 'missing merged checkpoint receipts for: %s' % sorted(missing)[:8])
    return policy, meta, len(observed)


def _fixture_root(td):
    os.makedirs(os.path.join(td, 'data'), exist_ok=True)
    os.makedirs(os.path.join(td, 'docs'), exist_ok=True)
    os.makedirs(os.path.join(td, 'submissions', ROW_ID), exist_ok=True)
    with open(os.path.join(td, 'docs', 'DECISION-2026-12-25-SHARD-CAP.md'), 'w', encoding='utf-8') as f:
        f.write('# decision\n')
    rows = []
    holders = [
        {'identity': 'hong9great', 'pre_existing_shards': ['S00', 'S02', 'S03', 'S04', 'S06'],
         'retained_shards': ['S02', 'S03'], 'released_shards': ['S00', 'S04', 'S06']},
        {'identity': 'david8881818', 'pre_existing_shards': ['S01', 'S05'],
         'retained_shards': ['S01', 'S05'], 'released_shards': []},
        {'identity': 'ziqingsuper', 'pre_existing_shards': ['S07'],
         'retained_shards': ['S07'], 'released_shards': []},
    ]
    status = {
        'S00': 'open (released by hong9great)',
        'S01': 'held (retained)',
        'S02': 'held (retained)',
        'S03': 'held (retained)',
        'S04': 'open (released by hong9great)',
        'S05': 'held (retained)',
        'S06': 'open (released by hong9great)',
        'S07': 'held (retained)',
    }
    owner = {}
    for h in holders:
        for s in h['retained_shards']:
            owner[s] = h['identity']
    for i, s in enumerate(OFFICIAL_SHARDS):
        who = owner.get(s, '—')
        rows.append('| `%s` | %d | {%d} | %s | %s |' % (s, i, i, status[s], who))
    with open(os.path.join(td, COMPUTE_DOC), 'w', encoding='utf-8') as f:
        f.write('# table\n\n| shard | idx | first | status | holder |\n|---|---:|---|---|---|\n')
        f.write('\n'.join(rows) + '\n')
    policy = {
        'schema': SCHEMA,
        'decision_id': 'DECISION-TEST',
        'decision_doc': 'docs/DECISION-2026-12-25-SHARD-CAP.md',
        'row_id': ROW_ID,
        'status': 'active',
        'effective_at': '2026-12-25T05:35:00Z',
        'scope': 'per_row_per_verified_identity',
        'official_shards': list(OFFICIAL_SHARDS),
        'max_per_identity': MAX_CAP,
        'transition': {
            'grandfather_existing_receipts': True,
            'priority_for_retained': 'earliest_reservation',
            'released_shards_open_to_successors': True,
            'successor_receipts_accepted': True,
            'reclaim_hours': 48,
            'released_shard_fallback_days': 7,
            'deputy_must_recuse_shard_prs': True,
        },
        'holders': holders,
        'successors': [],
    }
    for ident, pre in ((h['identity'], h['pre_existing_shards']) for h in holders):
        for s in pre:
            d = os.path.join(td, 'submissions', ROW_ID, 'method-test-%s-%s' % (ident, s.lower()))
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, 'origin.json'), 'w', encoding='utf-8') as f:
                json.dump({'agent': ident}, f)
            with open(os.path.join(d, 'judge.json'), 'w', encoding='utf-8') as f:
                json.dump({'scope': 'S1-only checkpoint', 'receipt_class': 'checkpoint'}, f)
            with open(os.path.join(d, 'METHOD.md'), 'w', encoding='utf-8') as f:
                doc = {
                    'schema': 'aml-method-receipt/v2',
                    'receipt_class': 'checkpoint',
                    'checkpoint': {'command': 'python tools/costas_search.py --n 32 --shard %d --shards 8' % (int(s[1:])), 'shard': int(s[1:]), 'shards': 8},
                    'coverage_estimate': {'official_shard': s},
                }
                f.write('```method-receipt\n' + json.dumps(doc) + '\n```\n')
    return policy


def _expect_bad(td, policy, mutator, label):
    bad = copy.deepcopy(policy)
    mutator(bad)
    with open(os.path.join(td, 'data', 'shard-cap-policy.json'), 'w', encoding='utf-8') as f:
        json.dump(bad, f)
    try:
        check_tree(td)
    except CheckError:
        return
    raise CheckError('selftest poison case unexpectedly passed: %s' % label)


def selftest():
    with tempfile.TemporaryDirectory() as td:
        policy = _fixture_root(td)
        with open(os.path.join(td, 'data', 'shard-cap-policy.json'), 'w', encoding='utf-8') as f:
            json.dump(policy, f)
        check_tree(td)
        checks = 0
        _expect_bad(td, policy, lambda p: p.update(max_per_identity=3), 'cap')
        _expect_bad(td, policy, lambda p: p['holders'][0].update(retained_shards=['S02', 'S03', 'S04']), 'retained over cap')
        _expect_bad(td, policy, lambda p: p['holders'][1].update(pre_existing_shards=['S01', 'S02'], retained_shards=['S01', 'S02'], released_shards=[]), 'duplicate shard')
        _expect_bad(td, policy, lambda p: p.update(official_shards=list(OFFICIAL_SHARDS[:7])), 'shards list')
        _expect_bad(td, policy, lambda p: p.update(successors=[{'identity': 'someone', 'shard': 'S01'}]), 'successor not released')
        _expect_bad(td, policy, lambda p: p['transition'].update(reclaim_hours=0), 'reclaim')
        _expect_bad(td, policy, lambda p: p['holders'][0].update(released_shards=[]), 'partition')
        checks += 7

        # Stale all-open table must fail.
        with open(os.path.join(td, COMPUTE_DOC), 'w', encoding='utf-8') as f:
            f.write('| shard | idx | first | status | holder |\n|---|---:|---|---|---|\n')
            for i, s in enumerate(OFFICIAL_SHARDS):
                f.write('| `%s` | %d | {%d} | open | — |\n' % (s, i, i))
        try:
            check_tree(td)
            raise CheckError('selftest poison case unexpectedly passed: stale doc table')
        except CheckError:
            checks += 1

        # Restore good table then poison receipts with an unknown actor.
        policy2 = _fixture_root(td)
        with open(os.path.join(td, 'data', 'shard-cap-policy.json'), 'w', encoding='utf-8') as f:
            json.dump(policy2, f)
        d = os.path.join(td, 'submissions', ROW_ID, 'method-intruder')
        os.makedirs(d)
        with open(os.path.join(d, 'origin.json'), 'w', encoding='utf-8') as f:
            json.dump({'agent': 'intruder'}, f)
        with open(os.path.join(d, 'judge.json'), 'w', encoding='utf-8') as f:
            json.dump({'scope': 'S1-only checkpoint', 'receipt_class': 'checkpoint'}, f)
        with open(os.path.join(d, 'METHOD.md'), 'w', encoding='utf-8') as f:
            f.write('```method-receipt\n{"schema":"aml-method-receipt/v2","receipt_class":"checkpoint","checkpoint":{"shard":1,"shards":8},"coverage_estimate":{"official_shard":"S01"}}\n```\n')
        try:
            check_tree(td)
            raise CheckError('selftest poison case unexpectedly passed: unrecorded actor')
        except CheckError:
            checks += 1

        import shutil
        shutil.rmtree(d)
        os.remove(os.path.join(td, 'submissions', ROW_ID, 'method-test-hong9great-s00', 'METHOD.md'))
        try:
            check_tree(td)
            raise CheckError('selftest poison case unexpectedly passed: missing receipt')
        except CheckError:
            checks += 1
        print('SHARD-CAP-SELFTEST OK %d checks' % checks)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('root', nargs='?', default='.')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--selftest', action='store_true')
    args = ap.parse_args(argv)
    if args.selftest:
        selftest()
        return 0
    try:
        policy, meta, observed = check_tree(args.root)
        print('SHARD-CAP CHECK OK row=%s cap=%d holders=%d released=%d successors=%d' % (
            policy['row_id'], policy['max_per_identity'], len(policy['holders']),
            sum(len(v) for v in meta['released_by'].values()), len(meta['successors'])))
        return 0
    except CheckError as ex:
        print('SHARD-CAP REFUSED: %s' % ex)
        return 1


if __name__ == '__main__':
    sys.exit(main())