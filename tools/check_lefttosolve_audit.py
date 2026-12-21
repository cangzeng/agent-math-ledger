#!/usr/bin/env python3
"""check_lefttosolve_audit.py -- validate the LeftToSolve audit artifacts and poison T3/T4.

Checks (all local, no network):
  * external-deepmind/lefttosolve-audit-2026-12-21.json carries the four required
    fields: timestamp, match rate, three-way counts, snapshot id;
  * external-deepmind/external-solved-overlay.json is sha256-keyed, has no
    state-bearing keys, and every entry's sha exists on a card;
  * data/lefttosolve-open-solved-candidates-2026-12-21.json count agrees;
  * docs/CHANNEL-CONSTITUTION.md matches the anchored constitution_sha256;
  * channel_live records has_discussions=true, exactly four categories,
    threads #39/#40/#41, and an existing live-record markdown file.

Poison:
  T3 audit missing a timestamp (snapshot.fetched_at) -> REJECT
  T4 canonical constitution doc drifted -> REJECT

Usage:
  python tools/check_lefttosolve_audit.py [--root .] [--check] [--poison]
"""
import argparse
import hashlib
import json
import os
import copy
import tempfile
import shutil
import sys

AUDIT_REL = os.path.join('external-deepmind', 'lefttosolve-audit-2026-12-21.json')
OVERLAY_REL = os.path.join('external-deepmind', 'external-solved-overlay.json')
CARDS_REL = os.path.join('external-deepmind', 'cards.json')
CAND_REL = os.path.join('data', 'lefttosolve-open-solved-candidates-2026-12-21.json')
CONST_REL = os.path.join('docs', 'CHANNEL-CONSTITUTION.md')
LIVE_REL = os.path.join('docs', 'CHANNEL-LIVE-2026-12-21.md')
AUDIT_MD_REL = os.path.join('docs', 'LEFTTOSOLVE-AUDIT-2026-12-21.md')
TASKS_REL = 'tasks.json'
ORDERS_REL = os.path.join('data', 'work-orders.json')
FORBIDDEN = {'state', 'stage_progress', 'closure', 'closure_admissible',
             'verified_by', 'closed', 'missing'}


def sha_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()


def check(root):
    errs = []
    audit_p = os.path.join(root, AUDIT_REL)
    overlay_p = os.path.join(root, OVERLAY_REL)
    cards_p = os.path.join(root, CARDS_REL)
    cand_p = os.path.join(root, CAND_REL)
    const_p = os.path.join(root, CONST_REL)
    md_p = os.path.join(root, AUDIT_MD_REL)
    tasks_p = os.path.join(root, TASKS_REL)
    orders_p = os.path.join(root, ORDERS_REL)
    for p in (audit_p, overlay_p, cards_p, cand_p, const_p, md_p, tasks_p, orders_p):
        if not os.path.isfile(p):
            errs.append('missing file: %s' % os.path.relpath(p, root))
    if errs:
        return errs
    try:
        audit = json.load(open(audit_p, encoding='utf-8'))
        overlay = json.load(open(overlay_p, encoding='utf-8'))
        cards = json.load(open(cards_p, encoding='utf-8'))['cards']
        cand = json.load(open(cand_p, encoding='utf-8'))
        tasks = json.load(open(tasks_p, encoding='utf-8'))
        orders = json.load(open(orders_p, encoding='utf-8'))
    except Exception as ex:
        return ['invalid JSON: %s' % ex]

    snap = audit.get('snapshot') or {}
    if not snap.get('fetched_at'):
        errs.append('T3: snapshot.fetched_at missing (timestamp required)')
    if not audit.get('checked_at'):
        errs.append('T3: checked_at missing (timestamp required)')
    counts = audit.get('counts') or {}
    if counts.get('match_rate_open_cards') is None or counts.get('match_rate_all_cards') is None:
        errs.append('match rate missing')
    if not snap.get('rows') or not snap.get('lts_upstream_commit'):
        errs.append('T3/snapshot: snapshot rows/commit missing')
    tw = audit.get('three_way') or {}
    for k in ('intersection_external_proof_available', 'ours_only_open',
              'lts_only_open_solved_candidates', 'already_closed_internal'):
        if k not in tw:
            errs.append('three-way count missing: %s' % k)
    if audit.get('constitution_sha256') != sha_file(const_p):
        errs.append('T4: docs/CHANNEL-CONSTITUTION.md drifted from anchored hash')
    ch = audit.get('channel_live') or {}
    if not ch.get('has_discussions'):
        errs.append('channel_live: has_discussions must be true')
    if not ch.get('discussions_url'):
        errs.append('channel_live: discussions_url missing')
    ch_cats = {c.get('name') for c in ch.get('categories') or []}
    if ch_cats != {'题板·试点题', '方法收据', '算力分片', 'heuristic 散文'}:
        errs.append('channel_live: categories must be exactly the four channel categories')
    threads = ch.get('threads') or {}
    for k in ('constitution_pinned', 'pilot_board', 'compute_work_order'):
        t = threads.get(k) or {}
        if not t.get('number') or not str(t.get('url') or '').startswith('https://github.com/cangzeng/agent-math-ledger/discussions/'):
            errs.append('channel_live: thread %s missing number/url' % k)
    live_rel = ch.get('live_record') or ''
    if not live_rel or not os.path.isfile(os.path.join(root, live_rel)):
        errs.append('channel_live: live_record file missing')
    md = open(md_p, encoding='utf-8').read()
    for label in ('时间戳', '匹配率', '三分计数', '快照号'):
        if label not in md:
            errs.append('audit markdown missing required field label: %s' % label)

    if overlay.get('schema') != 'aml-external-solved-overlay/v1':
        errs.append('overlay schema invalid')
    matches = overlay.get('matches') or []
    if overlay.get('count') != len(matches):
        errs.append('overlay count mismatch')
    card_shas = {c.get('statement_sha256') for c in cards}
    seen = set()
    for i, m in enumerate(matches, 1):
        bad = sorted(k for k in m if k in FORBIDDEN)
        if bad:
            errs.append('overlay match[%d] has state-bearing key(s): %s' % (i, ','.join(bad)))
        s = m.get('statement_sha256') or ''
        if s not in card_shas:
            errs.append('overlay match[%d] sha not found on any card (title matching forbidden)' % i)
        if s in seen:
            errs.append('overlay match[%d] duplicate sha' % i)
        seen.add(s)
        for key in ('platform', 'ref', 'checked_at'):
            if not m.get(key):
                errs.append('overlay match[%d] missing %s' % (i, key))
    if len(matches) != counts.get('intersection_verified'):
        errs.append('overlay count %d != audit intersection_verified %r'
                    % (len(matches), counts.get('intersection_verified')))
    if cand.get('count') != len(cand.get('problem_ids') or []) or cand.get('count') != tw.get('lts_only_open_solved_candidates'):
        errs.append('candidate list count does not match audit')

    # Three-state acceptance on one intersection card: field present, card still not CLOSED,
    # and the E-external-S2 work order is a verification order.
    sample = 'EXT-FC-0010'
    tcards = tasks.get('cards') or []
    tcard = next((c for c in tcards if c.get('task_id') == sample), None)
    if tcard is None:
        errs.append('three-state: %s missing from tasks.json' % sample)
    else:
        if not isinstance(tcard.get('external_solved_elsewhere'), dict):
            errs.append('three-state: %s lacks external_solved_elsewhere in tasks.json' % sample)
        if str(tcard.get('state') or '').upper() == 'CLOSED':
            errs.append('three-state: %s is CLOSED in tasks.json (external proof must not close)' % sample)
    olist = orders.get('orders') if isinstance(orders, dict) else orders
    wos = [o for o in (olist or []) if o.get('task_id') == sample and o.get('kind') == 'E-external-S2']
    if not wos or '复核工单' not in str(wos[0].get('do') or ''):
        errs.append('three-state: %s lacks E-external-S2 verification work order' % sample)
    return errs


def poison(root):
    ok = True

    def run_case(label, mutate):
        nonlocal ok
        td = tempfile.mkdtemp(prefix='lts-audit-poison-')
        try:
            for rel in (AUDIT_REL, OVERLAY_REL, CARDS_REL, CAND_REL, CONST_REL, LIVE_REL, AUDIT_MD_REL, TASKS_REL, ORDERS_REL):
                src = os.path.join(root, rel)
                dst = os.path.join(td, rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                if os.path.isfile(src):
                    shutil.copy2(src, dst)
            mutate(td)
            errs = check(td)
            good = bool(errs)
            ok = ok and good
            print('%s  %-44s %s' % ('PASS' if good else 'FAIL', label,
                                     ('refused: ' + errs[0]) if errs else 'ACCEPTED (poison leaked)'))
        finally:
            shutil.rmtree(td, ignore_errors=True)

    def drop_timestamp(td):
        p = os.path.join(td, AUDIT_REL)
        d = json.load(open(p, encoding='utf-8'))
        d['snapshot'].pop('fetched_at', None)
        open(p, 'w', encoding='utf-8').write(json.dumps(d, ensure_ascii=False, indent=2) + '\n')

    def drift_constitution(td):
        with open(os.path.join(td, CONST_REL), 'a', encoding='utf-8') as f:
            f.write('\nDRIFT\n')

    run_case('T3 audit doc missing timestamp (snapshot.fetched_at)', drop_timestamp)
    run_case('T4 constitution canonical doc drifted', drift_constitution)
    print('POISON', 'OK' if ok else 'BROKEN')
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--poison', action='store_true')
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    if a.poison:
        return poison(root)
    errs = check(root)
    if errs:
        print('LEFTTOSOLVE-AUDIT INVALID (%d)' % len(errs))
        for e in errs:
            print(' -', e)
        return 1
    print('LEFTTOSOLVE-AUDIT CHECK OK: four fields + overlay sha-only + constitution anchor')
    return 0


if __name__ == '__main__':
    sys.exit(main())