#!/usr/bin/env python3
"""Validate data/claim-events.jsonl: schema, evidence anchors, hash chain.

Append-only negative event stream.  It is account-only (施工读数账):
events never change a tier, receipt, or leaderboard total.

Each line:
  schema, event_id, type, row_id, card_id, actor, role, timestamp,
  evidence, evidence_sha256, downstream_repair_cost, prev_event_sha256

The first event has prev_event_sha256 = "GENESIS"; every later event hashes
the canonical JSON of the previous event (sort_keys, compact separators).

Run:
  python3 tools/claim_event_check.py . --check
  python3 tools/claim_event_check.py . --selftest
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import sys

EVENT_SCHEMA = 'aml-claim-event/v1'
TYPES = ['MIS_PIN', 'CLOSURE_FAIL', 'GATE_BLOCK', 'AMBIGUITY_FOUND', 'OVERCLAIM']
ROLES = {'registrar', 'registrar_pilot', 'external_agent', 'checker', 'system'}
LEVELS = ['NO_CLAIM', 'CALIBRATION_ONLY', 'WITNESS_REQUIRED', 'FULL_CLOSURE']
RANK = {k: i for i, k in enumerate(LEVELS)}
EVENT_ID_RE = re.compile(r'^CE-(\d{4,})$')
HEX64_RE = re.compile(r'^[0-9a-f]{64}$')


class CheckError(Exception):
    pass


def load_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def canonical_bytes(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')


def event_sha256(obj):
    return hashlib.sha256(canonical_bytes(obj)).hexdigest()


def _nonempty(v):
    return isinstance(v, str) and v.strip() != ''


def validate_event(ev, root, expected_id):
    if not isinstance(ev, dict):
        raise CheckError('event must be a JSON object')
    if ev.get('schema') != EVENT_SCHEMA:
        raise CheckError('schema must be %s' % EVENT_SCHEMA)
    eid = ev.get('event_id')
    m = EVENT_ID_RE.match(eid or '')
    if not m or int(m.group(1)) != expected_id:
        raise CheckError('event_id %r != expected CE-%04d' % (eid, expected_id))
    if ev.get('type') not in TYPES:
        raise CheckError('%s: illegal type %r' % (eid, ev.get('type')))
    for k in ('row_id', 'card_id', 'actor'):
        if not _nonempty(ev.get(k)):
            raise CheckError('%s: %s required' % (eid, k))
    if ev.get('role') not in ROLES:
        raise CheckError('%s: illegal role %r' % (eid, ev.get('role')))
    ts = ev.get('timestamp')
    if not _nonempty(ts):
        raise CheckError('%s: timestamp required' % eid)
    try:
        datetime.datetime.fromisoformat(ts.replace('Z', '+00:00'))
    except Exception:
        raise CheckError('%s: timestamp is not ISO-8601: %r' % (eid, ts))
    evd = ev.get('evidence')
    if not _nonempty(evd):
        raise CheckError('%s: evidence required' % eid)
    if 'evidence_sha256' in ev:
        sha = ev.get('evidence_sha256')
        if not isinstance(sha, str) or not HEX64_RE.match(sha):
            raise CheckError('%s: evidence_sha256 must be 64 hex' % eid)
        base = evd.split('#', 1)[0]
        p = os.path.join(root, base)
        if os.path.isfile(p):
            actual = hashlib.sha256(open(p, 'rb').read()).hexdigest()
            if actual != sha:
                raise CheckError('%s: evidence_sha256 does not match %s' % (eid, base))
    base = evd.split('#', 1)[0]
    if not re.match(r'^(https?://|PR#|pin:|sha256:)', evd) and not os.path.exists(os.path.join(root, base)):
        raise CheckError('%s: evidence anchor does not exist: %s' % (eid, base))
    cost = ev.get('downstream_repair_cost')
    if not isinstance(cost, dict):
        raise CheckError('%s: downstream_repair_cost must be an object' % eid)
    vw = cost.get('voided_work')
    if not isinstance(vw, list) or not all(isinstance(x, str) for x in vw):
        raise CheckError('%s: downstream_repair_cost.voided_work must be a string list' % eid)
    eh = cost.get('estimated_hours')
    if eh is not None and (not isinstance(eh, (int, float)) or isinstance(eh, bool) or eh < 0):
        raise CheckError('%s: estimated_hours must be null or a non-negative number' % eid)
    if ev['type'] == 'MIS_PIN' and not _nonempty(ev.get('pin_id')):
        raise CheckError('%s: MIS_PIN requires pin_id' % eid)
    if ev['type'] == 'GATE_BLOCK':
        for k in ('gate_id', 'rule'):
            if not _nonempty(ev.get(k)):
                raise CheckError('%s: GATE_BLOCK requires %s' % (eid, k))
    if ev['type'] == 'OVERCLAIM':
        for k in ('claim_ceiling', 'claimed_level', 'receipt_class'):
            if not _nonempty(ev.get(k)):
                raise CheckError('%s: OVERCLAIM requires %s' % (eid, k))
        if ev['claim_ceiling'] not in RANK or ev['claimed_level'] not in RANK:
            raise CheckError('%s: OVERCLAIM levels must be in %s' % (eid, LEVELS))
        if RANK[ev['claimed_level']] <= RANK[ev['claim_ceiling']]:
            raise CheckError('%s: OVERCLAIM claimed_level must be higher than claim_ceiling' % eid)
    prev = ev.get('prev_event_sha256')
    if not _nonempty(prev):
        raise CheckError('%s: prev_event_sha256 required' % eid)


def validate_stream(root):
    path = os.path.join(root, 'data', 'claim-events.jsonl')
    if not os.path.isfile(path):
        raise CheckError('missing data/claim-events.jsonl')
    events = []
    prev_hash = 'GENESIS'
    with open(path, encoding='utf-8') as f:
        for lineno, raw in enumerate(f, 1):
            line = raw.strip()
            if not line:
                continue
            try:
                ev = json.loads(line)
            except Exception as ex:
                raise CheckError('line %d: invalid JSON: %s' % (lineno, ex))
            validate_event(ev, root, len(events) + 1)
            if ev.get('prev_event_sha256') != prev_hash:
                raise CheckError('line %d: prev_event_sha256 mismatch (append-only chain broken)' % lineno)
            events.append(ev)
            prev_hash = event_sha256(ev)
    return events


def selftest():
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, 'data'))
        p = os.path.join(td, 'docs.txt')
        open(p, 'w', encoding='utf-8').write('anchor\n')
        sha = hashlib.sha256(open(p, 'rb').read()).hexdigest()

        def ev(n, typ='AMBIGUITY_FOUND', **kw):
            e = {
                'schema': EVENT_SCHEMA, 'event_id': 'CE-%04d' % n, 'type': typ,
                'row_id': 'ROW-T', 'card_id': 'ROW-T/S', 'actor': 'tester',
                'role': 'registrar', 'timestamp': '2026-12-25T00:00:00+08:00',
                'evidence': 'docs.txt#x', 'evidence_sha256': sha,
                'downstream_repair_cost': {'voided_work': [], 'estimated_hours': None},
                'prev_event_sha256': 'GENESIS' if n == 1 else 'PLACEHOLDER',
            }
            e.update(kw)
            return e

        events = [ev(1)]
        events[0]['prev_event_sha256'] = 'GENESIS'
        h1 = event_sha256(events[0])
        events.append(ev(2, prev_event_sha256=h1))
        open(os.path.join(td, 'data', 'claim-events.jsonl'), 'w', encoding='utf-8').write(
            '\n'.join(json.dumps(e, ensure_ascii=False) for e in events) + '\n')
        assert len(validate_stream(td)) == 2
        # poison: edit an earlier event breaks chain
        bad = [dict(events[0], actor='other'), events[1]]
        open(os.path.join(td, 'data', 'claim-events.jsonl'), 'w', encoding='utf-8').write(
            '\n'.join(json.dumps(e, ensure_ascii=False) for e in bad) + '\n')
        try:
            validate_stream(td)
            raise AssertionError('broken chain did not fail')
        except CheckError:
            pass
        # poison: OVERCLAIM must be strictly higher
        bad_ev = ev(1, typ='OVERCLAIM', claim_ceiling='NO_CLAIM', claimed_level='NO_CLAIM', receipt_class='draft')
        try:
            validate_event(bad_ev, td, 1)
            raise AssertionError('non-overclaim event did not fail')
        except CheckError:
            pass
        # ok: genuine overclaim event validates
        good = ev(1, typ='OVERCLAIM', claim_ceiling='CALIBRATION_ONLY', claimed_level='WITNESS_REQUIRED', receipt_class='witness_pass')
        validate_event(good, td, 1)
        # poison: GATE_BLOCK requires gate_id/rule
        bad2 = ev(1, typ='GATE_BLOCK', gate_id='G1')
        try:
            validate_event(bad2, td, 1)
            raise AssertionError('GATE_BLOCK without rule did not fail')
        except CheckError:
            pass
        # real stream
        validate_stream(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
    print('CLAIM-EVENT-SELFTEST OK 6 checks')


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('root', nargs='?', default='.')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--selftest', action='store_true')
    args = ap.parse_args(argv)
    root = os.path.abspath(args.root)
    if args.selftest:
        selftest()
        return 0
    try:
        events = validate_stream(root)
        by_type = {}
        for e in events:
            by_type[e['type']] = by_type.get(e['type'], 0) + 1
        if events:
            print('CLAIM-EVENT CHECK OK events=%d by_type=%s chain=ok' % (len(events), json.dumps(by_type, sort_keys=True)))
        else:
            print('CLAIM-EVENT CHECK OK events=0 chain=ok')
        return 0
    except CheckError as ex:
        print('CLAIM-EVENT REFUSED: %s' % ex)
        return 1


if __name__ == '__main__':
    sys.exit(main())