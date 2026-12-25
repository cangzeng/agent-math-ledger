#!/usr/bin/env python3
"""exam_seats_check.py -- gate for named definition-examination seats.

Schema : aml-formalization-seats/v1 (data/formalization-seats.json)
Report : aml-exam-seats-report/v1 (stdout --json)

A seat is only a named interface over the existing formalization lane.  It
does not replace the proposal schema, does not create a ledger, and does not
produce a verdict.  The checks are:

  1. seat <-> manifest: card exists in data/t2-actions.json, triage_class is
     the explicit definition-a / definition-b field, row_id matches, and all
     18 definition cards have exactly one seat;
  2. at most one non-terminal seat per card_id;
  3. legal state shape / transitions (self-claim and invite paths, EXPIRED and
     DECLINED from INVITED, INVITED->SEATED/SEATED... handle equality, and
     PRE_PINNED frozen);
  4. MEMO_FILED: proposal_path exists in the repo, proposal_sha256 is the raw
     file-byte SHA-256 (never LF-normalised), the proposal passes F1-F7, and
     its target matches the seat;
  5. PINNED: pin_id exists in data/formalization-pins.json with matching
     proposal_sha256; a REJECTED seat plus a pin with the same SHA is a
     double-source conflict;
  6. 14-day trigger: age = as_of - created_at, with as_of from --as-of or the
     committed SLA snapshot (never the system clock); OPEN/INVITED seats older
     than sla_days need an invitation record or an allowed exemption;
  7. PR authenticity: offline only checks merge_commit reachability from HEAD
     (VERIFIED_LOCAL), otherwise reports UNMEASURED; it never pretends to have
     verified a PR number online.

Run:
  python3 tools/exam_seats_check.py --root .
  python3 tools/exam_seats_check.py --root . --as-of 2026-12-25 --json
  python3 tools/exam_seats_check.py --selftest
  python3 -O tools/exam_seats_check.py --selftest
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

SCHEMA_SEATS = 'aml-formalization-seats/v1'
SCHEMA_T2 = 'aml-t2-actions/v1'
SCHEMA_PINS = 'aml-formalization-pins/v1'
SCHEMA_SLA = 'aml-exam-seat-sla-snapshot/v1'
REPORT_SCHEMA = 'aml-exam-seats-report/v1'

STATUSES = (
    'OPEN', 'INVITED', 'SEATED', 'MEMO_FILED', 'PINNED',
    'REJECTED', 'DECLINED', 'EXPIRED', 'PRE_PINNED',
)
NON_TERMINAL = frozenset(('OPEN', 'INVITED', 'SEATED', 'MEMO_FILED'))
TERMINAL = frozenset(('PINNED', 'REJECTED', 'DECLINED', 'EXPIRED', 'PRE_PINNED'))
EXEMPTIONS = frozenset(('SUSPENDED', 'superseded', 'PRE_PINNED'))
HEX64 = re.compile(r'^[0-9a-f]{64}$')
HEX_COMMIT = re.compile(r'^[0-9a-fA-F]{7,40}$')


def _load_json(path, violations, label):
    try:
        with open(path, encoding='utf-8') as fh:
            return json.load(fh)
    except Exception as ex:
        violations.append({'code': 'IO', 'seat_id': None, 'message': 'cannot read %s: %s' % (label, ex)})
        return None


def _sha256_file(path):
    with open(path, 'rb') as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _parse_date(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('date must be a non-empty string')
    try:
        return datetime.date.fromisoformat(value.strip()[:10])
    except Exception as ex:
        raise ValueError('invalid date %r: %s' % (value, ex))


def _parse_ts(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('timestamp must be a non-empty string')
    text = value.strip()
    try:
        if len(text) == 10:
            return datetime.datetime.fromisoformat(text + 'T00:00:00+00:00')
        return datetime.datetime.fromisoformat(text.replace('Z', '+00:00'))
    except Exception as ex:
        raise ValueError('invalid timestamp %r: %s' % (value, ex))


def _safe_rel(root, rel):
    if not isinstance(rel, str) or not rel.strip():
        raise ValueError('path must be a non-empty string')
    if os.path.isabs(rel):
        raise ValueError('path must be repository-relative')
    root_real = os.path.realpath(root)
    full = os.path.realpath(os.path.join(root_real, rel))
    if os.path.commonpath([root_real, full]) != root_real:
        raise ValueError('path escapes repository root')
    return full, os.path.relpath(full, root_real).replace(os.sep, '/')


def _add(violations, seat_id, code, message):
    violations.append({'code': code, 'seat_id': seat_id, 'message': message})


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _validate_invite(inv, violations, sid):
    if not isinstance(inv, dict):
        _add(violations, sid, 'INVITE_SHAPE', 'invited must be an object')
        return False
    ok = True
    if not _text(inv.get('handle')):
        _add(violations, sid, 'INVITE_HANDLE', 'invited.handle must be a non-empty string')
        ok = False
    if not _text(inv.get('at')):
        _add(violations, sid, 'INVITE_AT', 'invited.at must be a non-empty timestamp')
        ok = False
    else:
        try:
            _parse_ts(inv.get('at'))
        except ValueError as ex:
            _add(violations, sid, 'INVITE_AT', str(ex))
            ok = False
    via = inv.get('via_issue_comment_id')
    if isinstance(via, bool) or not isinstance(via, (int, str)) or (isinstance(via, str) and not via.strip()):
        _add(violations, sid, 'INVITE_VIA', 'invited.via_issue_comment_id must be a non-empty id')
        ok = False
    return ok


def _validate_claim(claim, violations, sid):
    if not isinstance(claim, dict):
        _add(violations, sid, 'CLAIM_SHAPE', 'claim must be an object')
        return False
    ok = True
    for field in ('handle', 'key_fingerprint', 'tooling_disclosure'):
        if not _text(claim.get(field)):
            _add(violations, sid, 'CLAIM_FIELD', 'claim.%s must be a non-empty string' % field)
            ok = False
    if not _text(claim.get('at')):
        _add(violations, sid, 'CLAIM_AT', 'claim.at must be a non-empty timestamp')
        ok = False
    else:
        try:
            _parse_ts(claim.get('at'))
        except ValueError as ex:
            _add(violations, sid, 'CLAIM_AT', str(ex))
            ok = False
    return ok


def _validate_memo_shape(memo, violations, sid):
    if not isinstance(memo, dict):
        _add(violations, sid, 'MEMO_SHAPE', 'memo must be an object')
        return False
    ok = True
    for field in ('proposal_id', 'proposal_path'):
        if not _text(memo.get(field)):
            _add(violations, sid, 'MEMO_FIELD', 'memo.%s must be a non-empty string' % field)
            ok = False
    sha = memo.get('proposal_sha256')
    if not isinstance(sha, str) or not HEX64.match(sha):
        _add(violations, sid, 'MEMO_SHA_SHAPE', 'memo.proposal_sha256 must be 64 lowercase hex')
        ok = False
    pr = memo.get('pr_number')
    if isinstance(pr, bool) or not isinstance(pr, int) or pr < 1:
        _add(violations, sid, 'MEMO_PR_SHAPE', 'memo.pr_number must be a positive integer')
        ok = False
    mc = memo.get('merge_commit')
    if mc is not None and (not isinstance(mc, str) or not mc.strip()):
        _add(violations, sid, 'MEMO_MERGE_SHAPE', 'memo.merge_commit must be null or a non-empty string')
        ok = False
    if not _text(memo.get('at')):
        _add(violations, sid, 'MEMO_AT', 'memo.at must be a non-empty timestamp')
        ok = False
    else:
        try:
            _parse_ts(memo.get('at'))
        except ValueError as ex:
            _add(violations, sid, 'MEMO_AT', str(ex))
            ok = False
    return ok


def _handle_eq(a, b):
    return _text(a) and _text(b) and a.strip().lower() == b.strip().lower()


def _verify_proposal(root, seat, memo, violations):
    """Validate a memo's referenced proposal; return resolved path or None."""
    sid = seat.get('seat_id')
    path_rel = memo.get('proposal_path')
    try:
        full, rel = _safe_rel(root, path_rel)
    except ValueError as ex:
        _add(violations, sid, 'MEMO_PATH', 'memo.proposal_path invalid: %s' % ex)
        return None
    if rel != path_rel.replace('\\', '/'):
        _add(violations, sid, 'MEMO_PATH_NORM', 'memo.proposal_path is not a canonical repo-relative path: %s' % path_rel)
    if not os.path.isfile(full):
        _add(violations, sid, 'MEMO_PATH_MISSING', 'proposal file missing: %s' % rel)
        return None
    actual_sha = _sha256_file(full)
    declared = str(memo.get('proposal_sha256') or '').strip().lower()
    if actual_sha != declared:
        _add(violations, sid, 'MEMO_SHA_MISMATCH',
             'raw file-byte sha256 mismatch for %s: actual=%s declared=%s' % (rel, actual_sha, declared))
    try:
        import formalization_check
        judge, _code = formalization_check.check_proposal(root, rel)
    except Exception as ex:
        _add(violations, sid, 'PROPOSAL_CHECK_ERROR', 'formalization_check failed: %s' % ex)
        return rel
    state = judge.get('state') if isinstance(judge, dict) else None
    checks = judge.get('checks') if isinstance(judge, dict) else None
    if state != 'DRAFT_VALID':
        _add(violations, sid, 'PROPOSAL_NOT_VALID',
             'proposal %s state=%s failed_check=%s detail=%s' % (
                 rel, state, judge.get('failed_check') if isinstance(judge, dict) else None,
                 judge.get('detail') if isinstance(judge, dict) else ''))
    elif not isinstance(checks, dict) or any(v != 'PASS' for v in checks.values()):
        _add(violations, sid, 'PROPOSAL_CHECKS', 'proposal %s does not have F1-F7 all PASS' % rel)
    target = judge.get('target') if isinstance(judge, dict) else None
    target_card = None
    if isinstance(target, dict):
        target_card = '%s/%s' % (target.get('row_id') or '', target.get('slot_id') or '')
    if target_card != seat.get('card_id'):
        _add(violations, sid, 'PROPOSAL_TARGET', 'proposal target %s != seat card %s' % (target_card, seat.get('card_id')))
    if judge.get('proposal_id') != memo.get('proposal_id'):
        _add(violations, sid, 'PROPOSAL_ID', 'proposal_id %r != memo.proposal_id %r' % (
            judge.get('proposal_id'), memo.get('proposal_id')))
    return rel


def _verify_pin_proposal_raw(root, pin, violations, context):
    """Check that a pin's own proposal path exists and matches its raw SHA."""
    pid = pin.get('pin_id') if isinstance(pin, dict) else None
    path_rel = pin.get('proposal_path') if isinstance(pin, dict) else None
    try:
        full, rel = _safe_rel(root, path_rel)
    except ValueError as ex:
        _add(violations, context, 'PIN_PATH', 'pin %s proposal_path invalid: %s' % (pid, ex))
        return
    if not os.path.isfile(full):
        _add(violations, context, 'PIN_PATH_MISSING', 'pin %s proposal file missing: %s' % (pid, rel))
        return
    actual = _sha256_file(full)
    declared = str(pin.get('proposal_sha256') or '').strip().lower()
    if actual != declared:
        _add(violations, context, 'PIN_SHA_MISMATCH',
             'pin %s raw raw sha mismatch: actual=%s declared=%s' % (pid, actual, declared))


def _verify_pr(root, memo):
    mc = memo.get('merge_commit') if isinstance(memo, dict) else None
    if not isinstance(mc, str) or not HEX_COMMIT.match(mc):
        return {'status': 'UNMEASURED', 'merge_commit': mc,
                'detail': 'no valid merge_commit recorded; PR number offline is never claimed verified'}
    try:
        proc = subprocess.run(
            ['git', '-C', root, 'merge-base', '--is-ancestor', mc, 'HEAD'],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as ex:
        return {'status': 'UNMEASURED', 'merge_commit': mc, 'detail': 'git unavailable: %s' % ex}
    if proc.returncode == 0:
        return {'status': 'VERIFIED_LOCAL', 'merge_commit': mc,
                'detail': 'merge_commit is an ancestor of HEAD'}
    return {'status': 'UNMEASURED', 'merge_commit': mc,
            'detail': 'merge_commit is not reachable from HEAD locally'}


def _resolve_as_of(root, seats_doc, as_of):
    if as_of is not None:
        return _parse_date(as_of), 'cli'
    snapshot_rel = (seats_doc or {}).get('sla_snapshot') if isinstance(seats_doc, dict) else None
    if not _text(snapshot_rel):
        snapshot_rel = 'data/exam-seat-sla-snapshot.json'
    path = os.path.join(root, snapshot_rel.replace('/', os.sep))
    try:
        with open(path, encoding='utf-8') as fh:
            snap = json.load(fh)
    except Exception as ex:
        raise ValueError('cannot read SLA snapshot %s: %s' % (snapshot_rel, ex))
    if snap.get('schema') != SCHEMA_SLA:
        raise ValueError('SLA snapshot schema must be %s' % SCHEMA_SLA)
    return _parse_date(snap.get('as_of')), 'snapshot:%s' % snapshot_rel.replace('\\', '/')


def run_checks(root, as_of=None):
    root = os.path.abspath(root)
    violations = []
    pr_verifications = []

    seats_path = os.path.join(root, 'data', 'formalization-seats.json')
    seats_doc = _load_json(seats_path, violations, 'data/formalization-seats.json')
    t2_doc = _load_json(os.path.join(root, 'data', 't2-actions.json'), violations, 'data/t2-actions.json')
    pins_doc = _load_json(os.path.join(root, 'data', 'formalization-pins.json'), violations, 'data/formalization-pins.json')

    as_of_date = None
    as_of_source = None
    try:
        as_of_date, as_of_source = _resolve_as_of(root, seats_doc, as_of)
    except ValueError as ex:
        _add(violations, None, 'AS_OF', str(ex))

    if isinstance(seats_doc, dict) and seats_doc.get('schema') != SCHEMA_SEATS:
        _add(violations, None, 'SEATS_SCHEMA', 'seats schema must be %s' % SCHEMA_SEATS)
    if isinstance(t2_doc, dict) and t2_doc.get('schema') != SCHEMA_T2:
        _add(violations, None, 'T2_SCHEMA', 't2-actions schema must be %s' % SCHEMA_T2)
    if isinstance(pins_doc, dict) and pins_doc.get('schema') != SCHEMA_PINS:
        _add(violations, None, 'PINS_SCHEMA', 'pins schema must be %s' % SCHEMA_PINS)

    seats = seats_doc.get('seats') if isinstance(seats_doc, dict) else None
    if not isinstance(seats, list):
        _add(violations, None, 'SEATS_LIST', 'seats must be an array')
        seats = []
    actions = t2_doc.get('actions') if isinstance(t2_doc, dict) else None
    if not isinstance(actions, list):
        _add(violations, None, 'T2_LIST', 't2-actions actions must be an array')
        actions = []
    action_by_card = {}
    for a in actions:
        if not isinstance(a, dict) or not _text(a.get('card_id')):
            _add(violations, None, 'T2_ACTION_SHAPE', 'each t2 action needs a non-empty card_id')
            continue
        if a['card_id'] in action_by_card:
            _add(violations, None, 'T2_CARD_DUPLICATE', 'duplicate t2 action card_id %s' % a['card_id'])
        action_by_card[a['card_id']] = a
        aclass = a.get('triage_class')
        if aclass not in ('definition-a', 'definition-b', 'data-missing'):
            _add(violations, a['card_id'], 'TRIAGE_FIELD',
                 't2 action %s has missing/invalid triage_class %r' % (a['card_id'], aclass))
        lane = a.get('lane')
        if lane in ('formalization_rfp', 'formalization_compete', 'research_definition') \
                and aclass not in ('definition-a', 'definition-b'):
            _add(violations, a['card_id'], 'TRIAGE_FIELD',
                 'definition-lane action %s has triage_class %r' % (a['card_id'], aclass))
        if lane == 'data_artifact' and aclass != 'data-missing':
            _add(violations, a['card_id'], 'TRIAGE_FIELD',
                 'data_artifact action %s has triage_class %r' % (a['card_id'], aclass))

    definition_cards = {
        a['card_id'] for a in actions
        if isinstance(a, dict) and a.get('triage_class') in ('definition-a', 'definition-b')
    }

    pins = pins_doc.get('pins') if isinstance(pins_doc, dict) else None
    if not isinstance(pins, list):
        _add(violations, None, 'PINS_LIST', 'pins must be an array')
        pins = []
    pin_by_id = {}
    for p in pins:
        if not isinstance(p, dict) or not _text(p.get('pin_id')):
            _add(violations, None, 'PIN_SHAPE', 'pin entry missing pin_id')
            continue
        if p['pin_id'] in pin_by_id:
            _add(violations, None, 'PIN_DUPLICATE', 'duplicate pin_id %s' % p['pin_id'])
        for field in ('row_id', 'slot_id', 'proposal_path', 'proposal_sha256'):
            if not _text(p.get(field)):
                _add(violations, None, 'PIN_FIELD', 'pin %s missing %s' % (p['pin_id'], field))
        pin_by_id[p['pin_id']] = p

    # 14-day trigger settings.
    sla_days = 14
    if isinstance(seats_doc, dict) and isinstance(seats_doc.get('sla_days'), int) and seats_doc['sla_days'] > 0:
        sla_days = seats_doc['sla_days']
    raw_sla = seats_doc.get('sla_days') if isinstance(seats_doc, dict) else None
    if raw_sla is not None and (isinstance(raw_sla, bool) or not isinstance(raw_sla, int) or raw_sla <= 0):
        _add(violations, None, 'SLA_DAYS', 'sla_days must be a positive integer')

    seen_seat_ids = set()
    non_terminal_by_card = {}
    seat_card_ids = set()
    rejected_memo_shas = {}
    rejected_memo_paths = {}
    status_counts = {}

    for seat in seats:
        if not isinstance(seat, dict):
            _add(violations, None, 'SEAT_SHAPE', 'seat entry must be an object')
            continue
        sid = seat.get('seat_id') if _text(seat.get('seat_id')) else None
        card_id = seat.get('card_id') if _text(seat.get('card_id')) else None
        row_id = seat.get('row_id') if _text(seat.get('row_id')) else None
        status = seat.get('status')
        if not _text(sid):
            _add(violations, None, 'SEAT_ID', 'seat.seat_id must be a non-empty string')
        elif sid in seen_seat_ids:
            _add(violations, sid, 'SEAT_ID_DUPLICATE', 'duplicate seat_id')
        else:
            seen_seat_ids.add(sid)
        if not _text(card_id):
            _add(violations, sid, 'CARD_ID', 'seat.card_id must be a non-empty string')
        else:
            seat_card_ids.add(card_id)
        if status not in STATUSES:
            _add(violations, sid, 'STATUS', 'unknown status %r' % (status,))
        else:
            status_counts[status] = status_counts.get(status, 0) + 1

        action = action_by_card.get(card_id) if card_id else None
        if action is None:
            _add(violations, sid, 'CARD_UNKNOWN', 'card_id %r not found in data/t2-actions.json' % card_id)
        else:
            aclass = action.get('triage_class')
            if aclass not in ('definition-a', 'definition-b'):
                _add(violations, sid, 'TRIAGE_CLASS', 'card %s has non-definition triage_class %r' % (card_id, aclass))
            if seat.get('triage_class') != aclass:
                _add(violations, sid, 'TRIAGE_CLASS_MISMATCH',
                     'seat triage_class %r != manifest %r for %s' % (seat.get('triage_class'), aclass, card_id))
            if row_id != action.get('row_id'):
                _add(violations, sid, 'ROW_MISMATCH', 'seat row_id %r != manifest row_id %r' % (row_id, action.get('row_id')))
            slot_id = action.get('slot_id')
            expected_sid = 'SEAT-%s-%s' % (action.get('row_id'), slot_id)
            if _text(sid) and sid != expected_sid:
                _add(violations, sid, 'SEAT_ID_FORMAT', 'seat_id should be %s' % expected_sid)

        if seat.get('triage_class') not in ('definition-a', 'definition-b'):
            _add(violations, sid, 'TRIAGE_CLASS_VALUE', 'seat triage_class must be definition-a or definition-b')

        created = None
        try:
            created = _parse_date(seat.get('created_at'))
        except ValueError as ex:
            _add(violations, sid, 'CREATED_AT', str(ex))
        if created is not None and as_of_date is not None and created > as_of_date:
            _add(violations, sid, 'CREATED_FUTURE', 'created_at %s is after as_of %s' % (created, as_of_date))

        if status in NON_TERMINAL and card_id:
            non_terminal_by_card[card_id] = non_terminal_by_card.get(card_id, 0) + 1
            if non_terminal_by_card[card_id] > 1:
                _add(violations, sid, 'MULTIPLE_ACTIVE', 'more than one non-terminal seat for card %s' % card_id)

        exemption = seat.get('exemption')
        if exemption is not None and exemption not in EXEMPTIONS:
            _add(violations, sid, 'EXEMPTION', 'exemption %r not in %s' % (exemption, sorted(EXEMPTIONS)))

        invited = seat.get('invited')
        claim = seat.get('claim')
        memo = seat.get('memo')
        pin_id = seat.get('pin_id')
        reject_reason = seat.get('reject_reason')

        invited_ok = invited is None or _validate_invite(invited, violations, sid)
        claim_ok = claim is None or _validate_claim(claim, violations, sid)
        memo_ok = memo is None or _validate_memo_shape(memo, violations, sid)

        if status in ('SEATED', 'MEMO_FILED', 'PINNED', 'REJECTED') and isinstance(invited, dict) and isinstance(claim, dict):
            if invited_ok and claim_ok and not _handle_eq(invited.get('handle'), claim.get('handle')):
                _add(violations, sid, 'HANDLE_MISMATCH',
                     'invited→seated handle mismatch: invited=%r claim=%r' % (
                         invited.get('handle'), claim.get('handle')))

        def need(cond, code, msg):
            if not cond:
                _add(violations, sid, code, msg)

        if status == 'OPEN':
            need(invited is None and claim is None and memo is None and pin_id is None and reject_reason is None,
                 'OPEN_SHAPE', 'OPEN requires invited/claim/memo/pin_id/reject_reason all null')
        elif status == 'INVITED':
            need(isinstance(invited, dict) and claim is None and memo is None and pin_id is None and reject_reason is None,
                 'INVITED_SHAPE', 'INVITED requires an invite record and claim/memo/pin_id/reject_reason null')
        elif status == 'SEATED':
            need(isinstance(claim, dict) and memo is None and pin_id is None and reject_reason is None,
                 'SEATED_SHAPE', 'SEATED requires claim and memo/pin_id/reject_reason null')
        elif status == 'MEMO_FILED':
            need(isinstance(claim, dict) and isinstance(memo, dict) and pin_id is None and reject_reason is None,
                 'MEMO_FILED_SHAPE', 'MEMO_FILED requires claim, memo, and pin_id/reject_reason null')
        elif status == 'PINNED':
            need(isinstance(claim, dict) and isinstance(memo, dict) and _text(pin_id) and reject_reason is None,
                 'PINNED_SHAPE', 'PINNED requires claim, memo, pin_id, and reject_reason null')
        elif status == 'REJECTED':
            need(isinstance(claim, dict) and isinstance(memo, dict) and pin_id is None and _text(reject_reason),
                 'REJECTED_SHAPE', 'REJECTED requires claim, memo, non-empty reject_reason, pin_id null')
        elif status == 'DECLINED':
            need(isinstance(invited, dict) and claim is None and memo is None and pin_id is None,
                 'DECLINED_SHAPE', 'DECLINED requires an invite record and claim/memo/pin_id null')
        elif status == 'EXPIRED':
            need(isinstance(invited, dict) and claim is None and memo is None and pin_id is None,
                 'EXPIRED_SHAPE', 'EXPIRED requires an invite record and claim/memo/pin_id null')
        elif status == 'PRE_PINNED':
            need(invited is None and claim is None and memo is None and _text(pin_id) and reject_reason is None,
                 'PRE_PINNED_SHAPE', 'PRE_PINNED requires only pin_id (invited/claim/memo/reject_reason null)')

        resolved_memo_path = None
        if isinstance(memo, dict):
            # Shape errors are still reported; semantic checks run when path/sha fields are usable.
            if _text(memo.get('proposal_path')) and _text(memo.get('proposal_sha256')):
                resolved_memo_path = _verify_proposal(root, seat, memo, violations)
            if status in ('MEMO_FILED', 'PINNED', 'REJECTED'):
                pr_verifications.append({
                    'seat_id': sid,
                    'proposal_id': memo.get('proposal_id'),
                    'proposal_sha256': memo.get('proposal_sha256'),
                    'pr_number': memo.get('pr_number'),
                    **_verify_pr(root, memo),
                })

        if status == 'REJECTED' and isinstance(memo, dict):
            if _text(memo.get('proposal_sha256')):
                rejected_memo_shas[memo['proposal_sha256'].strip().lower()] = sid
            if _text(memo.get('proposal_path')):
                try:
                    rejected_memo_paths[_safe_rel(root, memo['proposal_path'])[1]] = sid
                except ValueError:
                    pass

        if status in ('PINNED', 'PRE_PINNED'):
            if not _text(pin_id):
                _add(violations, sid, 'PIN_ID', '%s requires pin_id' % status)
            else:
                pin = pin_by_id.get(pin_id)
                if pin is None:
                    _add(violations, sid, 'PIN_MISSING', 'pin_id %s not found in data/formalization-pins.json' % pin_id)
                else:
                    if pin.get('state') != 'PINNED':
                        _add(violations, sid, 'PIN_STATE', 'pin %s state must be PINNED' % pin_id)
                    if card_id and ('%s/%s' % (pin.get('row_id') or '', pin.get('slot_id') or '')) != card_id:
                        _add(violations, sid, 'PIN_TARGET', 'pin %s targets %s/%s, seat card is %s' % (
                            pin_id, pin.get('row_id'), pin.get('slot_id'), card_id))
                    if status == 'PINNED' and isinstance(memo, dict):
                        if pin.get('proposal_sha256') != memo.get('proposal_sha256'):
                            _add(violations, sid, 'PIN_SHA', 'pin %s proposal_sha256 != memo proposal_sha256' % pin_id)
                        if resolved_memo_path and _text(pin.get('proposal_path')):
                            try:
                                pin_norm = _safe_rel(root, pin.get('proposal_path'))[1]
                            except ValueError:
                                pin_norm = None
                            if pin_norm and pin_norm != resolved_memo_path:
                                _add(violations, sid, 'PIN_PATH_MATCH', 'pin %s proposal_path != memo proposal_path' % pin_id)
                        if pin.get('definition_proposal_id') != memo.get('proposal_id'):
                            _add(violations, sid, 'PIN_PROPOSAL_ID', 'pin %s definition_proposal_id != memo proposal_id' % pin_id)
                    _verify_pin_proposal_raw(root, pin, violations, sid)

        # 14-day trigger.
        if status in ('OPEN', 'INVITED') and created is not None and as_of_date is not None:
            age = (as_of_date - created).days
            if age > sla_days:
                has_invite = isinstance(invited, dict)
                exempt = exemption in EXEMPTIONS
                if not has_invite and not exempt:
                    _add(violations, sid, 'SLA_STALE',
                         '%s seat age=%d > sla_days=%d with no invite record or exemption' % (
                             status, age, sla_days))

    # All definition cards must have a seat; data-missing cards must not.
    missing_seats = sorted(definition_cards - seat_card_ids)
    if missing_seats:
        _add(violations, None, 'SEAT_COVERAGE', 'definition cards without seats: %s' % ', '.join(missing_seats))
    extra_seats = sorted(seat_card_ids - definition_cards)
    if extra_seats:
        _add(violations, None, 'SEAT_EXTRA', 'seats for non-definition or unknown cards: %s' % ', '.join(extra_seats))

    # Double-source conflict: a rejected seat's memo + a PINNED pin with same SHA/path.
    for pin in pins:
        if not isinstance(pin, dict) or pin.get('state') != 'PINNED':
            continue
        psha = str(pin.get('proposal_sha256') or '').strip().lower()
        ppath = pin.get('proposal_path')
        norm_path = None
        if _text(ppath):
            try:
                norm_path = _safe_rel(root, ppath)[1]
            except ValueError:
                norm_path = None
        if psha and psha in rejected_memo_shas:
            _add(violations, rejected_memo_shas[psha], 'DOUBLE_SOURCE_CONFLICT',
                 'seat is REJECTED but pin %s exists with the same proposal_sha256 %s' % (pin.get('pin_id'), psha))
        elif norm_path and norm_path in rejected_memo_paths:
            _add(violations, rejected_memo_paths[norm_path], 'DOUBLE_SOURCE_CONFLICT',
                 'seat is REJECTED but pin %s exists for the same proposal_path %s' % (pin.get('pin_id'), norm_path))

    return {
        'schema': REPORT_SCHEMA,
        'as_of': as_of_date.isoformat() if as_of_date else None,
        'as_of_source': as_of_source,
        'sla_days': sla_days,
        'seat_count': len([s for s in seats if isinstance(s, dict)]),
        'status_counts': dict(sorted(status_counts.items())),
        'definition_card_count': len(definition_cards),
        'pins_count': len(pins),
        'pr_verifications': sorted(pr_verifications, key=lambda x: (x.get('seat_id') or '')),
        'violations': violations,
        'ok': not violations,
    }


def _write_json(path, doc):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=2)
        fh.write('\n')


def _fixture_repo(td, name):
    """Build a small deterministic repo with two definition cards and one PRE_PINNED seat."""
    import formalization_check
    root = os.path.join(td, name)
    formalization_check._make_fixture(root)
    # Second row + valid proposal for the pre-existing PRE_PINNED 0209 seat.
    q0209 = 'Search for a small counterexample certificate.'
    _write_json(os.path.join(root, 'rows', 'ROW-2026-0209.json'), {
        'row_id': 'ROW-2026-0209',
        'certificate_status': {'state': 'SUSPENDED'},
        'protocol_slots': [{
            'id': 'T1-search', 'class': 'Pi', 'status': 'open', 'task': q0209,
        }],
    })
    p9001 = formalization_check._base_proposal()
    p0209 = formalization_check._base_proposal()
    p0209['proposal_id'] = 'form-0209-t1-search'
    p0209['target'] = {
        'row_id': 'ROW-2026-0209',
        'slot_id': 'T1-search',
        'obligation_quote': q0209,
        'obligation_sha256': hashlib.sha256(q0209.encode('utf-8')).hexdigest(),
        'source_anchor': 'rows/ROW-2026-0209.json#protocol_slots[id=T1-search].task',
    }
    p0209['provenance_anchors'] = [
        {'kind': 'row', 'ref': 'ROW-2026-0209', 'locator': 'protocol_slots[id=T1-search].task'},
        {'kind': 'file', 'ref': 'rows/ROW-2026-0209.json'},
    ]
    p9001_path = os.path.join(root, 'proposals', 'p.json')
    p0209_path = os.path.join(root, 'proposals', 'formalization-ROW-2026-0209-T1-search.json')
    _write_json(p9001_path, p9001)
    _write_json(p0209_path, p0209)
    sha9001 = _sha256_file(p9001_path)
    sha0209 = _sha256_file(p0209_path)
    _write_json(os.path.join(root, 'data', 't2-actions.json'), {
        'schema': SCHEMA_T2,
        'actions': [
            {'action_id': 'T2-ACT-ROW-2026-9001-F', 'card_id': 'ROW-2026-9001/F',
             'row_id': 'ROW-2026-9001', 'slot_id': 'F', 'triage_class': 'definition-a'},
            {'action_id': 'T2-ACT-ROW-2026-0209-T1-search',
             'card_id': 'ROW-2026-0209/T1-search', 'row_id': 'ROW-2026-0209',
             'slot_id': 'T1-search', 'triage_class': 'definition-a'},
        ],
    })
    _write_json(os.path.join(root, 'data', 'formalization-pins.json'), {
        'schema': SCHEMA_PINS,
        'pins': [{
            'pin_id': 'pin-0209-t1-search-2026-12-25',
            'row_id': 'ROW-2026-0209', 'slot_id': 'T1-search',
            'definition_proposal_id': 'form-0209-t1-search',
            'proposal_path': 'proposals/formalization-ROW-2026-0209-T1-search.json',
            'proposal_sha256': sha0209, 'state': 'PINNED',
        }],
    })
    seat9001 = {
        'seat_id': 'SEAT-ROW-2026-9001-F', 'card_id': 'ROW-2026-9001/F',
        'row_id': 'ROW-2026-9001', 'triage_class': 'definition-a',
        'status': 'OPEN', 'created_at': '2026-12-25',
        'invited': None, 'claim': None, 'memo': None,
        'pin_id': None, 'reject_reason': None, 'exemption': None,
    }
    seat0209 = {
        'seat_id': 'SEAT-ROW-2026-0209-T1-search', 'card_id': 'ROW-2026-0209/T1-search',
        'row_id': 'ROW-2026-0209', 'triage_class': 'definition-a',
        'status': 'PRE_PINNED', 'created_at': '2026-12-25',
        'invited': None, 'claim': None, 'memo': None,
        'pin_id': 'pin-0209-t1-search-2026-12-25', 'reject_reason': None, 'exemption': None,
    }
    _write_json(os.path.join(root, 'data', 'formalization-seats.json'), {
        'schema': SCHEMA_SEATS, 'updated_at': '2026-12-25',
        'sla_days': 14, 'sla_snapshot': 'data/exam-seat-sla-snapshot.json',
        'seats': [seat9001, seat0209],
    })
    _write_json(os.path.join(root, 'data', 'exam-seat-sla-snapshot.json'), {
        'schema': SCHEMA_SLA, 'as_of': '2026-12-25', 'sla_days': 14,
    })
    return root, sha9001, sha0209


def selftest():
    td = tempfile.mkdtemp(prefix='exam-seats-selftest-')
    count = 0
    ok = True

    def check(name, cond, extra=''):
        nonlocal count, ok
        count += 1
        if not cond:
            ok = False
            print('FAIL:', name, extra)

    def load(root):
        with open(os.path.join(root, 'data', 'formalization-seats.json'), encoding='utf-8') as fh:
            return json.load(fh)

    def save(root, doc):
        _write_json(os.path.join(root, 'data', 'formalization-seats.json'), doc)

    def reset_seat0(root):
        doc = load(root)
        doc['seats'][0].update({
            'status': 'OPEN', 'created_at': '2026-12-25', 'invited': None,
            'claim': None, 'memo': None, 'pin_id': None, 'reject_reason': None,
            'exemption': None,
        })
        doc['seats'][1].update({
            'status': 'PRE_PINNED', 'created_at': '2026-12-25', 'invited': None,
            'claim': None, 'memo': None, 'pin_id': 'pin-0209-t1-search-2026-12-25',
            'reject_reason': None, 'exemption': None,
        })
        save(root, doc)
        return doc

    def memo_for(sha, path='proposals/p.json', pid='form-9001-f', pr=99, mc='deadbeef'):
        return {'proposal_id': pid, 'proposal_path': path, 'proposal_sha256': sha,
                'pr_number': pr, 'merge_commit': mc, 'at': '2026-12-25T10:00:00+08:00'}

    def claim_for(handle='alice'):
        return {'handle': handle, 'key_fingerprint': 'a' * 64,
                'tooling_disclosure': 'none', 'at': '2026-12-25T09:00:00+08:00'}

    def invite_for(handle='bob'):
        return {'handle': handle, 'at': '2026-12-24T09:00:00+08:00', 'via_issue_comment_id': 12345}

    try:
        # 1. positive baseline (including PRE_PINNED 0209 seat + pin)
        root, sha9001, sha0209 = _fixture_repo(td, 'base')
        rep = run_checks(root, as_of='2026-12-25')
        check('positive baseline 0 violations', rep['ok'] is True, str(rep['violations']))
        check('baseline has 18-style coverage of fixture cards', rep['seat_count'] == 2 and rep['definition_card_count'] == 2)

        # 2. self-claim path OPEN -> SEATED (no invite)
        reset_seat0(root)
        doc = load(root)
        doc['seats'][0]['status'] = 'SEATED'
        doc['seats'][0]['claim'] = claim_for('alice')
        save(root, doc)
        check('self-claim OPEN->SEATED valid', run_checks(root, as_of='2026-12-25')['ok'] is True)

        # 3. invited path OPEN -> INVITED -> SEATED equal handle valid
        reset_seat0(root)
        doc = load(root)
        doc['seats'][0]['status'] = 'SEATED'
        doc['seats'][0]['invited'] = invite_for('bob')
        doc['seats'][0]['claim'] = claim_for('bob')
        save(root, doc)
        check('invited->SEATED equal handle valid', run_checks(root, as_of='2026-12-25')['ok'] is True)

        # 4. INVITED->SEATED handle mismatch rejected
        reset_seat0(root)
        doc = load(root)
        doc['seats'][0]['status'] = 'SEATED'
        doc['seats'][0]['invited'] = invite_for('bob')
        doc['seats'][0]['claim'] = claim_for('alice')
        save(root, doc)
        rep = run_checks(root, as_of='2026-12-25')
        check('invited->SEATED handle mismatch rejected',
              any(v['code'] == 'HANDLE_MISMATCH' for v in rep['violations']))

        # 5. EXPIRED and DECLINED are legal terminal states from INVITED
        reset_seat0(root)
        doc = load(root)
        doc['seats'][0]['status'] = 'EXPIRED'
        doc['seats'][0]['invited'] = invite_for('bob')
        save(root, doc)
        check('EXPIRED from INVITED valid', run_checks(root, as_of='2026-12-25')['ok'] is True)
        doc['seats'][0]['status'] = 'DECLINED'
        save(root, doc)
        check('DECLINED from INVITED valid', run_checks(root, as_of='2026-12-25')['ok'] is True)

        # 6. 0209 PRE_PINNED is frozen: any claim transition is rejected
        reset_seat0(root)
        doc = load(root)
        doc['seats'][1]['claim'] = claim_for('alice')
        save(root, doc)
        rep = run_checks(root, as_of='2026-12-25')
        check('0209 PRE_PINNED frozen rejects claim',
              any(v['code'] == 'PRE_PINNED_SHAPE' for v in rep['violations']))

        # 7. MEMO_FILED with valid raw-byte SHA and F1-F7 passes; PR offline is UNMEASURED
        reset_seat0(root)
        doc = load(root)
        doc['seats'][0]['status'] = 'MEMO_FILED'
        doc['seats'][0]['claim'] = claim_for('alice')
        doc['seats'][0]['memo'] = memo_for(sha9001)
        save(root, doc)
        rep = run_checks(root, as_of='2026-12-25')
        check('MEMO_FILED valid proposal passes', rep['ok'] is True, str(rep['violations']))
        check('fake PR never claimed verified',
              rep['pr_verifications'] and rep['pr_verifications'][0]['status'] == 'UNMEASURED')

        # 8. SHA口径错: declared hash is LF-normalised/other bytes, not raw file bytes
        reset_seat0(root)
        doc = load(root)
        doc['seats'][0]['status'] = 'MEMO_FILED'
        doc['seats'][0]['claim'] = claim_for('alice')
        doc['seats'][0]['memo'] = memo_for('0' * 64)
        save(root, doc)
        rep = run_checks(root, as_of='2026-12-25')
        check('raw-byte SHA mismatch rejected',
              any(v['code'] == 'MEMO_SHA_MISMATCH' for v in rep['violations']))

        # 9. F1-F7 failure rejected even when the SHA matches the bad bytes
        bad_root, bad_sha, _bad209 = _fixture_repo(td, 'badproposal')
        with open(os.path.join(bad_root, 'proposals', 'p.json'), encoding='utf-8') as fh:
            badp = json.load(fh)
        badp['coexistence']['definition_right'] = True
        _write_json(os.path.join(bad_root, 'proposals', 'p.json'), badp)
        bad_sha = _sha256_file(os.path.join(bad_root, 'proposals', 'p.json'))
        doc = load(bad_root)
        doc['seats'][0].update({'status': 'MEMO_FILED', 'claim': claim_for('alice'),
                                'memo': memo_for(bad_sha, path='proposals/p.json')})
        save(bad_root, doc)
        rep = run_checks(bad_root, as_of='2026-12-25')
        check('F1-F7 failure rejected',
              any(v['code'] == 'PROPOSAL_NOT_VALID' for v in rep['violations']))

        # 10. PINNED valid, then pin SHA mismatch; REJECTED + same-SHA pin conflict
        pin_root, pin_sha, _ = _fixture_repo(td, 'pinned')
        doc = load(pin_root)
        doc['seats'][0].update({'status': 'PINNED', 'claim': claim_for('alice'),
                                'memo': memo_for(pin_sha), 'pin_id': 'pin-9001-f-2026-12-25'})
        save(pin_root, doc)
        pins = json.load(open(os.path.join(pin_root, 'data', 'formalization-pins.json'), encoding='utf-8'))
        pins['pins'].append({
            'pin_id': 'pin-9001-f-2026-12-25', 'row_id': 'ROW-2026-9001', 'slot_id': 'F',
            'definition_proposal_id': 'form-9001-f', 'proposal_path': 'proposals/p.json',
            'proposal_sha256': pin_sha, 'state': 'PINNED',
        })
        _write_json(os.path.join(pin_root, 'data', 'formalization-pins.json'), pins)
        check('PINNED valid seat+pin passes', run_checks(pin_root, as_of='2026-12-25')['ok'] is True,
              str(run_checks(pin_root, as_of='2026-12-25')['violations']))
        pins['pins'][-1]['proposal_sha256'] = 'f' * 64
        _write_json(os.path.join(pin_root, 'data', 'formalization-pins.json'), pins)
        rep = run_checks(pin_root, as_of='2026-12-25')
        check('PINNED pin SHA mismatch rejected',
              any(v['code'] == 'PIN_SHA' for v in rep['violations']))

        conflict_root, csha, _ = _fixture_repo(td, 'conflict')
        doc = load(conflict_root)
        doc['seats'][0].update({'status': 'REJECTED', 'claim': claim_for('alice'),
                                'memo': memo_for(csha), 'reject_reason': 'rejected by examiner'})
        save(conflict_root, doc)
        pins = json.load(open(os.path.join(conflict_root, 'data', 'formalization-pins.json'), encoding='utf-8'))
        pins['pins'].append({
            'pin_id': 'pin-9001-f-2026-12-25', 'row_id': 'ROW-2026-9001', 'slot_id': 'F',
            'definition_proposal_id': 'form-9001-f', 'proposal_path': 'proposals/p.json',
            'proposal_sha256': csha, 'state': 'PINNED',
        })
        _write_json(os.path.join(conflict_root, 'data', 'formalization-pins.json'), pins)
        rep = run_checks(conflict_root, as_of='2026-12-25')
        check('REJECTED + same-SHA pin double-source conflict rejected',
              any(v['code'] == 'DOUBLE_SOURCE_CONFLICT' for v in rep['violations']))

        # 11. 14-day trigger uses --as-of/snapshot; old OPEN needs invite or exemption
        age_root, _ash, _ = _fixture_repo(td, 'age')
        doc = load(age_root)
        doc['seats'][0]['created_at'] = '2026-12-01'
        save(age_root, doc)
        rep = run_checks(age_root, as_of='2026-12-25')
        check('OPEN age>14 without invite/exemption rejected',
              any(v['code'] == 'SLA_STALE' for v in rep['violations']))
        doc = load(age_root)
        doc['seats'][0]['exemption'] = 'SUSPENDED'
        save(age_root, doc)
        check('OPEN age>14 with SUSPENDED exemption passes', run_checks(age_root, as_of='2026-12-25')['ok'] is True)

        # 12. manifest triage_class mismatch rejected
        mism_root, _msha, _ = _fixture_repo(td, 'mismatch')
        doc = load(mism_root)
        doc['seats'][0]['triage_class'] = 'definition-b'
        save(mism_root, doc)
        rep = run_checks(mism_root, as_of='2026-12-25')
        check('triage_class mismatch rejected',
              any(v['code'] == 'TRIAGE_CLASS_MISMATCH' for v in rep['violations']))
    finally:
        shutil.rmtree(td, ignore_errors=True)

    print('EXAM-SEATS-SELFTEST %s (%d checks)' % ('OK' if ok else 'BROKEN', count))
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description='check named definition-examination seats')
    ap.add_argument('root_pos', nargs='?', default=None)
    ap.add_argument('--root', dest='root_opt', default=None)
    ap.add_argument('--as-of', dest='as_of', default=None,
                    help='YYYY-MM-DD; omit to read the committed SLA snapshot')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--selftest', action='store_true')
    args = ap.parse_args(argv)
    root = args.root_opt or args.root_pos or '.'
    if args.selftest:
        return selftest()
    root = os.path.abspath(root)
    report = run_checks(root, as_of=args.as_of)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print('EXAM-SEATS %s as_of=%s source=%s seats=%d definitions=%d pins=%d violations=%d' % (
            'CHECK OK' if report['ok'] else 'CHECK FAILED', report['as_of'],
            report['as_of_source'], report['seat_count'],
            report['definition_card_count'], report['pins_count'],
            len(report['violations'])))
        for v in report['violations']:
            print('  - [%s] %s: %s' % (v.get('code'), v.get('seat_id'), v.get('message')))
    return 0 if report['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())