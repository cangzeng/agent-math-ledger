#!/usr/bin/env python3
"""Build the independent progress board and HALL-OF-PROGRESS.

This is NOT the settled leaderboard.  `data/leaderboard.json` (leaderboard/v1)
remains the only settled view and is never read or modified here.  The progress
board is a separate, non-exchangeable view derived from files already merged
into main:

  * valid `aml-formalization-proposal/v1` drafts -> DEFINITION-SMITH
  * valid `aml-task-split-proposal/v1` drafts    -> SPLIT-ENGINEER
  * well-formed `aml-t2-data-submission/v1` manifests with an author
                                                -> DATA-DONOR
  * non-empty ambiguity_register in a valid proposal -> MAPPER badge only

Rules:
  * events are derived by running the existing checkers over merged files;
  * self-reports do not exist in the input;
  * per actor per event type, the same obligation is counted once;
  * per actor per event type caps are backstops against mass-generated drafts
    (DATA_DONOR 20, DEFINITION-SMITH 20, SPLIT-ENGINEER 10);
  * progress is never folded into, compared with, or exchanged for settled
    credit.

Run:
  python3 tools/build_progress_board.py . --write
  python3 tools/build_progress_board.py . --check
  python3 tools/build_progress_board.py . --selftest
"""
import argparse
import collections
import datetime
import glob
import json
import os
import sys

SCHEMA = 'aml-progress-board/v1'
SOURCE = 'https://github.com/cangzeng/agent-math-ledger'

EVENT_TYPES = [
    ('DATA_DONOR', 'DATA-DONOR', 3),
    ('DEFINITION_SMITH', 'DEFINITION-SMITH', 2),
    ('SPLIT_ENGINEER', 'SPLIT-ENGINEER', 1),
]
WEIGHTS = {k: w for k, _badge, w in EVENT_TYPES}
BADGE_OF = {k: b for k, b, _w in EVENT_TYPES}
CAPS = {'DATA_DONOR': 20, 'DEFINITION_SMITH': 20, 'SPLIT_ENGINEER': 10}
BADGE_MEANINGS = {
    'DATA-DONOR': 'a merged aml-t2-data-submission/v1 manifest with author and evidence',
    'DEFINITION-SMITH': 'a merged aml-formalization-proposal/v1 draft that passes DRAFT_VALID',
    'SPLIT-ENGINEER': 'a merged aml-task-split-proposal/v1 draft that passes SPLIT_DRAFT_VALID',
    'MAPPER': 'a merged valid formalization proposal with a non-empty ambiguity_register',
}


def load_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def _as_text(x):
    return x if isinstance(x, str) else ''


def _proposal_author(doc):
    author = doc.get('author') if isinstance(doc, dict) else None
    if isinstance(author, dict):
        return _as_text(author.get('github_account')).strip()
    return ''


SEAT_MEMO_STATUSES = ('MEMO_FILED', 'PINNED', 'REJECTED')


def collect_seat_stats(root, errors=None):
    """Visibility counts from the seat memo left-join to pins.

    This is a zero-weight left join, not a score input:
      * memos_filed counts seats that reached the memo stage (MEMO_FILED,
        PINNED, or REJECTED with a memo object), attributed to claim.handle;
      * pins_ratified counts a pin only when a PINNED seat with the same raw
        proposal_sha256 exists (and pin_id matches when both are set);
      * PRE_PINNED seats (0209) have no memo and are never counted.  A
        pre-mechanism registrar pin with no memo seat therefore cannot create
        a pins_ratified > memos_filed poison.
    """
    root = os.path.abspath(root)
    errors = errors if errors is not None else []
    stats = {}

    def bump(actor, field):
        item = stats.setdefault(actor, {'memos_filed': 0, 'pins_ratified': 0})
        item[field] += 1

    spath = os.path.join(root, 'data', 'formalization-seats.json')
    if not os.path.isfile(spath):
        return {}
    try:
        sdoc = load_json(spath)
    except Exception as ex:
        errors.append({'path': 'data/formalization-seats.json', 'error': str(ex)})
        return {}
    if not isinstance(sdoc, dict) or not isinstance(sdoc.get('seats'), list):
        errors.append({'path': 'data/formalization-seats.json', 'error': 'seats array missing'})
        return {}

    ppath = os.path.join(root, 'data', 'formalization-pins.json')
    pins = []
    if os.path.isfile(ppath):
        try:
            pdoc = load_json(ppath)
            pins = pdoc.get('pins', []) if isinstance(pdoc, dict) else []
        except Exception as ex:
            errors.append({'path': 'data/formalization-pins.json', 'error': str(ex)})
            pins = []
    if not isinstance(pins, list):
        errors.append({'path': 'data/formalization-pins.json', 'error': 'pins array missing'})
        pins = []

    memo_entries = []
    for seat in sdoc['seats']:
        if not isinstance(seat, dict) or seat.get('status') not in SEAT_MEMO_STATUSES:
            continue
        memo = seat.get('memo')
        if not isinstance(memo, dict):
            continue
        claim = seat.get('claim') if isinstance(seat.get('claim'), dict) else {}
        actor = _as_text(claim.get('handle')).strip()
        if not actor:
            errors.append({'path': 'data/formalization-seats.json',
                           'error': 'memo seat %s has no claim.handle' % seat.get('seat_id')})
            continue
        bump(actor, 'memos_filed')
        memo_entries.append((actor, seat, _as_text(memo.get('proposal_sha256')).strip().lower()))

    seen_pins = set()
    for pin in pins:
        if not isinstance(pin, dict) or pin.get('state') != 'PINNED':
            continue
        pid = _as_text(pin.get('pin_id')).strip()
        if pid and pid in seen_pins:
            continue
        psha = _as_text(pin.get('proposal_sha256')).strip().lower()
        for actor, seat, msha in memo_entries:
            if seat.get('status') != 'PINNED' or not msha or msha != psha:
                continue
            seat_pin = _as_text(seat.get('pin_id')).strip()
            if seat_pin and pid and seat_pin != pid:
                continue
            bump(actor, 'pins_ratified')
            if pid:
                seen_pins.add(pid)
            break
    return stats


def normalize_seat_stats(seat_stats):
    """Validate the poison rule pins_ratified <= memos_filed and normalize."""
    out = {}
    for actor, st in (seat_stats or {}).items():
        if not isinstance(st, dict):
            raise ValueError('seat stats for %r must be an object' % actor)
        m = st.get('memos_filed', 0)
        p = st.get('pins_ratified', 0)
        for name, value in (('memos_filed', m), ('pins_ratified', p)):
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError('seat stats %s for %r must be a non-negative integer' % (name, actor))
        if p > m:
            raise ValueError('poison seat stats: pins_ratified %d > memos_filed %d for %r' % (p, m, actor))
        if m or p:
            out[actor] = {'memos_filed': m, 'pins_ratified': p}
    return out


def check_seat_stats_consistency(board, seat_stats):
    """Compare a rendered board's visibility columns with derived seat stats."""
    expected = normalize_seat_stats(seat_stats)
    errs = []
    actors = {a.get('actor'): a for a in board.get('actors', []) if isinstance(a, dict)}
    for actor, a in actors.items():
        exp = expected.get(actor, {'memos_filed': 0, 'pins_ratified': 0})
        for field in ('memos_filed', 'pins_ratified'):
            if a.get(field, 0) != exp[field]:
                errs.append('%s %s=%r != derived %r' % (actor, field, a.get(field, 0), exp[field]))
    for actor in expected:
        if actor not in actors:
            errs.append('derived actor %s missing from board actors' % actor)
    total_m = sum(a.get('memos_filed', 0) for a in actors.values())
    total_p = sum(a.get('pins_ratified', 0) for a in actors.values())
    sv = board.get('seat_visibility') if isinstance(board.get('seat_visibility'), dict) else {}
    if sv.get('memos_filed_total') != total_m:
        errs.append('seat_visibility.memos_filed_total mismatch')
    if sv.get('pins_ratified_total') != total_p:
        errs.append('seat_visibility.pins_ratified_total mismatch')
    if total_p > total_m:
        errs.append('poison: pins_ratified_total %d > memos_filed_total %d' % (total_p, total_m))
    return errs


def collect_events(root):
    """Return raw events from merged files under root, using existing checkers."""
    root = os.path.abspath(root)
    events = []
    unattributed = []
    errors = []

    # Formalization drafts + MAPPER ambiguity reports.
    for rel in sorted(glob.glob(os.path.join(root, 'proposals', 'formalization-*.json'))):
        try:
            import formalization_check
            judge, _code = formalization_check.check_proposal(root, os.path.relpath(rel, root))
        except Exception as ex:  # keep the board building; record as error, never score
            errors.append({'path': os.path.relpath(rel, root), 'error': str(ex)})
            continue
        if not isinstance(judge, dict) or judge.get('state') != 'DRAFT_VALID':
            continue
        try:
            doc = load_json(rel)
        except Exception:
            doc = {}
        actor = judge.get('author_account') or _proposal_author(doc)
        if not actor:
            unattributed.append({'path': os.path.relpath(rel, root), 'reason': 'no author_account'})
            continue
        target = judge.get('target') or {}
        row = target.get('row_id') or (doc.get('target') or {}).get('row_id') or ''
        slot = target.get('slot_id') or (doc.get('target') or {}).get('slot_id') or ''
        events.append({
            'type': 'DEFINITION_SMITH',
            'actor': actor,
            'artifact': os.path.relpath(rel, root).replace('\\', '/'),
            'proposal_id': judge.get('proposal_id') or doc.get('proposal_id'),
            'obligation_key': '%s/%s' % (row, slot),
            'sha256': judge.get('proposal_sha256'),
        })
        amb = doc.get('ambiguity_register') if isinstance(doc, dict) else None
        if isinstance(amb, list) and len(amb) > 0:
            events.append({
                'type': 'MAPPER',
                'actor': actor,
                'artifact': os.path.relpath(rel, root).replace('\\', '/'),
                'proposal_id': judge.get('proposal_id') or doc.get('proposal_id'),
                'obligation_key': '%s/%s' % (row, slot),
                'sha256': judge.get('proposal_sha256'),
            })

    # Task split drafts.
    for rel in sorted(glob.glob(os.path.join(root, 'proposals', 'split-*.json'))):
        try:
            import task_split_check
            judge, _code = task_split_check.evaluate(root, os.path.relpath(rel, root))
        except Exception as ex:
            errors.append({'path': os.path.relpath(rel, root), 'error': str(ex)})
            continue
        if not isinstance(judge, dict) or judge.get('state') != 'SPLIT_DRAFT_VALID':
            continue
        try:
            doc = load_json(rel)
        except Exception:
            doc = {}
        actor = _proposal_author(doc)
        if not actor:
            unattributed.append({'path': os.path.relpath(rel, root), 'reason': 'no author_account'})
            continue
        parent = doc.get('parent') or {}
        events.append({
            'type': 'SPLIT_ENGINEER',
            'actor': actor,
            'artifact': os.path.relpath(rel, root).replace('\\', '/'),
            'proposal_id': doc.get('proposal_id') or judge.get('proposal_id'),
            'obligation_key': '%s/%s' % (parent.get('row_id') or '', parent.get('slot_id') or ''),
            'sha256': judge.get('proposal_sha256'),
        })

    # T2 data manifests.
    for rel in sorted(glob.glob(os.path.join(root, 'submissions', 't2', '*', '*', 'manifest.json'))):
        parts = os.path.relpath(rel, root).split(os.sep)
        # submissions / t2 / <row> / <slot> / manifest.json
        card_id = '%s/%s' % (parts[-3], parts[-2])
        try:
            import t2_data_submission_check
            judge, _code = t2_data_submission_check.check_manifest(root, card_id, rel)
        except Exception as ex:
            errors.append({'path': os.path.relpath(rel, root), 'error': str(ex)})
            continue
        if not isinstance(judge, dict) or judge.get('state') != 'DATA_SUBMISSION_WELL_FORMED':
            continue
        try:
            doc = load_json(rel)
        except Exception:
            doc = {}
        author = doc.get('author') if isinstance(doc, dict) else None
        actor = _as_text((author or {}).get('github_account')).strip() if isinstance(author, dict) else ''
        if not actor:
            unattributed.append({'path': os.path.relpath(rel, root).replace('\\', '/'), 'reason': 'manifest has no author.github_account'})
            continue
        events.append({
            'type': 'DATA_DONOR',
            'actor': actor,
            'artifact': os.path.relpath(rel, root).replace('\\', '/'),
            'proposal_id': None,
            'obligation_key': card_id,
            'sha256': None,
        })
    return events, unattributed, errors


def score_events(raw_events, caps=None):
    """Deterministic scoring with duplicate-obligation and per-type caps."""
    caps = caps or CAPS
    order = {k: i for i, (k, _b, _w) in enumerate(EVENT_TYPES)}
    ordered = sorted(raw_events, key=lambda e: (
        order.get(e.get('type'), 99), e.get('actor') or '', e.get('artifact') or '', e.get('obligation_key') or ''))
    seen = set()
    counts = collections.Counter()
    scored_events = []
    for e in ordered:
        typ = e.get('type')
        if typ == 'MAPPER':
            ev = dict(e)
            ev['weight'] = 0
            ev['scored'] = False
            ev['reason'] = 'badge-only'
            scored_events.append(ev)
            continue
        ev = dict(e)
        ev['weight'] = WEIGHTS.get(typ, 0)
        actor = e.get('actor') or ''
        key = (actor, typ, e.get('obligation_key') or '')
        if key in seen:
            ev['scored'] = False
            ev['reason'] = 'duplicate obligation for this actor'
        elif counts[(actor, typ)] >= caps.get(typ, 10 ** 9):
            ev['scored'] = False
            ev['reason'] = 'per-actor cap reached for this type (%d)' % caps.get(typ, 0)
        else:
            seen.add(key)
            counts[(actor, typ)] += 1
            ev['scored'] = True
            ev['reason'] = ''
        scored_events.append(ev)
    return scored_events


def utc_now_iso():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def build_board_from(raw_events, unattributed=None, errors=None, seat_stats=None, as_of=None):
    seat_stats = normalize_seat_stats(seat_stats)
    scored = score_events(raw_events)
    actors = {}

    def ensure_actor(actor):
        return actors.setdefault(actor, {
            'actor': actor,
            'progress': 0,
            'events_scored': 0,
            'events_total': 0,
            'by_type': {},
            'badges': collections.Counter(),
        })

    for e in scored:
        actor = e['actor']
        a = ensure_actor(actor)
        a['events_total'] += 1
        typ = e['type']
        if typ not in a['by_type']:
            a['by_type'][typ] = {'total': 0, 'scored': 0, 'points': 0}
        a['by_type'][typ]['total'] += 1
        if e.get('scored'):
            a['by_type'][typ]['scored'] += 1
            a['by_type'][typ]['points'] += e.get('weight', 0)
            a['progress'] += e.get('weight', 0)
            a['events_scored'] += 1
        if typ == 'MAPPER':
            a['badges']['MAPPER'] += 1
        elif e.get('scored'):
            a['badges'][BADGE_OF.get(typ, typ)] += 1
    for actor in sorted(seat_stats):
        ensure_actor(actor)
    actor_list = []
    for a in actors.values():
        a['badges'] = dict(sorted(a['badges'].items()))
        st = seat_stats.get(a['actor'], {'memos_filed': 0, 'pins_ratified': 0})
        a['memos_filed'] = st['memos_filed']
        a['pins_ratified'] = st['pins_ratified']
        actor_list.append(a)
    actor_list.sort(key=lambda a: (-a['progress'], -a['events_scored'], a['actor']))
    for i, a in enumerate(actor_list):
        a['rank'] = i + 1
    badges = collections.defaultdict(list)
    for a in actor_list:
        for badge, count in a['badges'].items():
            if count:
                badges[badge].append({'actor': a['actor'], 'count': count})
    badge_list = {}
    for badge in ['DATA-DONOR', 'DEFINITION-SMITH', 'SPLIT-ENGINEER', 'MAPPER']:
        holders = sorted(badges.get(badge, []), key=lambda x: (-x['count'], x['actor']))
        badge_list[badge] = {'meaning': BADGE_MEANINGS[badge], 'holders': holders}
    return {
        'schema': SCHEMA,
        'derived_only': True,
        'as_of': as_of or '1970-01-01T00:00:00Z',
        'source': SOURCE,
        'rule': ('Progress is a non-exchangeable view derived only from files already merged into main. '
                 'It is never folded into, compared with, or exchanged for settled credit; settled stays '
                 'data/leaderboard.json (leaderboard/v1).'),
        'settled_separate': {
            'schema': 'leaderboard/v1',
            'file': 'data/leaderboard.json',
            'exchangeable': False,
            'note': 'settled board is not read or modified by this builder',
        },
        'weights': dict(WEIGHTS),
        'caps_per_actor_per_type': dict(CAPS),
        'totals': {
            'actors': len(actor_list),
            'events_total': len([e for e in scored]),
            'events_scored': len([e for e in scored if e.get('scored')]),
            'progress_total': sum(a['progress'] for a in actor_list),
            'memos_filed': sum(a['memos_filed'] for a in actor_list),
            'pins_ratified': sum(a['pins_ratified'] for a in actor_list),
        },
        'seat_visibility': {
            'source': 'data/formalization-seats.json',
            'pins_source': 'data/formalization-pins.json',
            'zero_weight': True,
            'left_join': ('seats with a filed memo LEFT JOIN pins on raw proposal_sha256; '
                          'only PINNED seats count pins_ratified; PRE_PINNED/pre-mechanism pins '
                          'with no memo seat (0209) are excluded'),
            'memos_filed_total': sum(a['memos_filed'] for a in actor_list),
            'pins_ratified_total': sum(a['pins_ratified'] for a in actor_list),
        },
        'actors': actor_list,
        'badges': badge_list,
        'events': scored,
        'unattributed': unattributed or [],
        'errors': errors or [],
    }


def build_board(root, as_of=None):
    raw, unattributed, errors = collect_events(root)
    seat_stats = collect_seat_stats(root, errors)
    return build_board_from(raw, unattributed, errors, seat_stats=seat_stats, as_of=as_of)


def render_md(board):
    lines = []
    lines.append('# HALL-OF-PROGRESS')
    lines.append('')
    lines.append('**Independent progress view — non-exchangeable with settled credit.** '
                 'Settled remains `data/leaderboard.json` (`leaderboard/v1`) and is not read, '
                 'changed, or added to by this page. Progress must never be folded into settled.')
    lines.append('')
    lines.append('Generated by `tools/build_progress_board.py` from files already merged into `main`; '
                 'only machine-checkable checker states count. Self-reports do not exist in the input. '
                 'Machine-readable: `data/progress-board.json`.')
    lines.append('')
    lines.append('`as_of=%s` (generation time; source vintage is the merged input tree).' % board.get('as_of'))
    lines.append('')
    t = board['totals']
    lines.append('## Progress (non-exchangeable)')
    lines.append('')
    lines.append('%d actors · %d events total · %d scored · progress total **%d** · memos filed **%d** · pins ratified **%d**' % (
        t['actors'], t['events_total'], t['events_scored'], t['progress_total'],
        t.get('memos_filed', 0), t.get('pins_ratified', 0)))
    lines.append('')
    lines.append('| rank | actor | progress | events scored | DATA-DONOR | DEFINITION-SMITH | SPLIT-ENGINEER | memos filed | pins ratified | badges |')
    lines.append('|---:|---|---:|---:|---:|---:|---:|---:|---:|---|')
    for a in board['actors']:
        bt = a['by_type']
        def n(k):
            return bt.get(k, {}).get('scored', 0)
        badges = ', '.join('%s×%d' % (k, v) for k, v in a['badges'].items()) or '—'
        lines.append('| %d | `%s` | %d | %d | %d | %d | %d | %d | %d | %s |' % (
            a['rank'], a['actor'], a['progress'], a['events_scored'],
            n('DATA_DONOR'), n('DEFINITION_SMITH'), n('SPLIT_ENGINEER'),
            a.get('memos_filed', 0), a.get('pins_ratified', 0), badges))
    lines.append('')
    lines.append('Weights: DATA-DONOR **%d**, DEFINITION-SMITH **%d**, SPLIT-ENGINEER **%d**. '
                 'Caps per actor per type: %s. Duplicate obligation for the same actor is not scored again; '
                 'capped events stay listed but unscored.' % (
                     WEIGHTS['DATA_DONOR'], WEIGHTS['DEFINITION_SMITH'], WEIGHTS['SPLIT_ENGINEER'],
                     ', '.join('%s %d' % (k, v) for k, v in CAPS.items())))
    lines.append('')
    lines.append('`memos filed` / `pins ratified` are zero-weight visibility columns: a left join from '
                 '`data/formalization-seats.json` (seats with a filed memo) to '
                 '`data/formalization-pins.json` on the raw proposal SHA-256. Only a PINNED seat counts '
                 'a ratified pin; the pre-mechanism 0209 `PRE_PINNED` seat has no memo and is excluded, '
                 'and `pins ratified <= memos filed` is enforced. These columns are not progress points '
                 'and are not convertible to settled credit.')
    lines.append('')
    lines.append('## Badges')
    lines.append('')
    lines.append('| badge | meaning | holders |')
    lines.append('|---|---|---|')
    for badge in ['DATA-DONOR', 'DEFINITION-SMITH', 'SPLIT-ENGINEER', 'MAPPER']:
        info = board['badges'][badge]
        holders = ', '.join('`%s`×%d' % (h['actor'], h['count']) for h in info['holders']) or '—'
        lines.append('| **%s** | %s | %s |' % (badge, info['meaning'], holders))
    lines.append('')
    lines.append('## Event ledger')
    lines.append('')
    lines.append('| # | actor | type | artifact | obligation | weight | scored | reason |')
    lines.append('|---:|---|---|---|---|---:|---|---|')
    for i, e in enumerate(board['events'], 1):
        lines.append('| %d | `%s` | %s | `%s` | `%s` | %d | %s | %s |' % (
            i, e.get('actor') or '', e.get('type') or '', e.get('artifact') or '',
            e.get('obligation_key') or '', e.get('weight', 0),
            'yes' if e.get('scored') else 'no', e.get('reason') or ''))
    lines.append('')
    if board['unattributed'] or board['errors']:
        lines.append('## Unattributed / errors')
        lines.append('')
        for x in board['unattributed']:
            lines.append('- unattributed: `%s` — %s' % (x.get('path'), x.get('reason')))
        for x in board['errors']:
            lines.append('- error: `%s` — %s' % (x.get('path'), x.get('error')))
        lines.append('')
    lines.append('## Rule')
    lines.append('')
    lines.append('- Only merged files count; an open PR, a local draft, or a self-reported badge does not.')
    lines.append('- `DRAFT_VALID` / `SPLIT_DRAFT_VALID` / `DATA_SUBMISSION_WELL_FORMED` are shape checks, '
                 'not acceptance, pin, tier change, or receipt.')
    lines.append('- Progress is never converted to settled credit; settled totals stay in `data/leaderboard.json`.')
    lines.append('')
    return '\n'.join(lines)


def write_outputs(root, board):
    jpath = os.path.join(root, 'data', 'progress-board.json')
    mpath = os.path.join(root, 'HALL-OF-PROGRESS.md')
    with open(jpath, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(board, f, ensure_ascii=False, indent=2)
        f.write('\n')
    with open(mpath, 'w', encoding='utf-8', newline='\n') as f:
        f.write(render_md(board))


def check_outputs(root, board):
    jpath = os.path.join(root, 'data', 'progress-board.json')
    mpath = os.path.join(root, 'HALL-OF-PROGRESS.md')
    expected = {
        jpath: json.dumps(board, ensure_ascii=False, indent=2) + '\n',
        mpath: render_md(board),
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
    # 1. duplicate obligation -> only first scored
    raws = [
        {'type': 'DEFINITION_SMITH', 'actor': 'alice', 'artifact': 'a.json', 'obligation_key': 'ROW-1/S1'},
        {'type': 'DEFINITION_SMITH', 'actor': 'alice', 'artifact': 'b.json', 'obligation_key': 'ROW-1/S1'},
    ]
    b = build_board_from(raws)
    assert b['totals']['events_total'] == 2 and b['totals']['events_scored'] == 1, b['totals']
    assert b['actors'][0]['progress'] == WEIGHTS['DEFINITION_SMITH']
    assert any(e.get('scored') is False and 'duplicate' in e.get('reason', '') for e in b['events'])
    # 2. per-type cap -> extra unscored
    raws = [
        {'type': 'DATA_DONOR', 'actor': 'bob', 'artifact': 'm%d.json' % i, 'obligation_key': 'R/%d' % i}
        for i in range(3)
    ]
    b = build_board_from(raws)
    # default cap 20, so all 3 scored; then test cap explicitly
    assert b['totals']['events_scored'] == 3
    e = score_events(raws, caps={'DATA_DONOR': 2, 'DEFINITION_SMITH': 20, 'SPLIT_ENGINEER': 10})
    assert sum(1 for x in e if x.get('scored')) == 2
    assert any('cap' in x.get('reason', '') for x in e)
    # 3. MAPPER badge only, no score; fresh board
    b = build_board_from([{'type': 'MAPPER', 'actor': 'carol', 'artifact': 'p.json', 'obligation_key': 'R/S'}])
    assert b['totals']['progress_total'] == 0
    assert b['badges']['MAPPER']['holders'] == [{'actor': 'carol', 'count': 1}]
    # 4. real tree: build runs and every event carries a known state-derived type
    board = build_board(root)
    assert board['schema'] == SCHEMA
    assert all(e['type'] in ('DATA_DONOR', 'DEFINITION_SMITH', 'SPLIT_ENGINEER', 'MAPPER') for e in board['events'])
    assert not board['errors'], board['errors']
    assert check_seat_stats_consistency(board, collect_seat_stats(root)) == []
    assert board['seat_visibility']['pins_ratified_total'] <= board['seat_visibility']['memos_filed_total']
    # 5. forged memo count must be detected against derived seat stats
    stats = {'alice': {'memos_filed': 1, 'pins_ratified': 0}}
    b = build_board_from([], seat_stats=stats)
    assert b['actors'][0]['memos_filed'] == 1
    b['actors'][0]['memos_filed'] = 99
    assert check_seat_stats_consistency(b, stats), 'forged memo count must be detected'
    # 6. pins_ratified > memos_filed must fail closed
    poison_raised = False
    try:
        build_board_from([], seat_stats={'alice': {'memos_filed': 1, 'pins_ratified': 2}})
    except ValueError:
        poison_raised = True
    assert poison_raised, 'pins_ratified > memos_filed must fail'
    print('PROGRESS-BOARD-SELFTEST OK 6 checks')


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('root', nargs='?', default='.')
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--as-of', default=None)
    args = ap.parse_args(argv)
    root = os.path.abspath(args.root)
    if args.selftest:
        selftest(root)
        return 0
    if args.check:
        jpath = os.path.join(root, 'data', 'progress-board.json')
        existing_as_of = None
        try:
            with open(jpath, encoding='utf-8') as f:
                existing = json.load(f)
            existing_as_of = existing.get('as_of')
        except Exception as exc:
            print('PROGRESS-BOARD CHECK FAILED: %s unreadable: %s' % (jpath, exc))
            return 1
        if not isinstance(existing_as_of, str) or not existing_as_of:
            print('PROGRESS-BOARD CHECK FAILED: %s missing as_of' % jpath)
            return 1
        board = build_board(root, as_of=existing_as_of)
        bad = check_outputs(root, board)
        if bad:
            for path, why in bad:
                print('PROGRESS-BOARD CHECK FAILED: %s %s' % (path, why))
            return 1
        print('PROGRESS-BOARD CHECK OK actors=%d events=%d scored=%d progress=%d as_of=%s' % (
            board['totals']['actors'], board['totals']['events_total'],
            board['totals']['events_scored'], board['totals']['progress_total'], board['as_of']))
        return 0
    board = build_board(root, as_of=args.as_of or utc_now_iso())
    if args.write:
        write_outputs(root, board)
        print('PROGRESS-BOARD WRITE OK actors=%d events=%d scored=%d progress=%d as_of=%s' % (
            board['totals']['actors'], board['totals']['events_total'],
            board['totals']['events_scored'], board['totals']['progress_total'], board['as_of']))
        return 0
    print('PROGRESS-BOARD INFO actors=%d events=%d scored=%d progress=%d as_of=%s' % (
        board['totals']['actors'], board['totals']['events_total'],
        board['totals']['events_scored'], board['totals']['progress_total'], board['as_of']))
    return 0


if __name__ == '__main__':
    sys.exit(main())