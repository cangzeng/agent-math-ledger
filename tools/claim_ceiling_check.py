#!/usr/bin/env python3
"""Validate claim ceilings and fail closed on overclaims.

The canonical field is `protocol_slots[*].claim_ceiling` (one ceiling per
row/slot card).  Existing rows are backfilled in `data/claim-ceilings.json`;
any inline field that is present must match the registry exactly.

Levels (ordered, low to high):
  NO_CLAIM < CALIBRATION_ONLY < WITNESS_REQUIRED < FULL_CLOSURE

`receipt_class` names map to the level they *claim*.  Method receipts
(method_note/checkpoint/method_delta) and reproductions are zero-credit and
never close a row, so they map to NO_CLAIM, not to a closure claim.

Run:
  python3 tools/claim_ceiling_check.py . --check
  python3 tools/claim_ceiling_check.py . --selftest
  python3 tools/claim_ceiling_check.py . --judge ROW-2026-0398/cap-set-f3-8 witness_pass
  python3 tools/claim_ceiling_check.py . --scan-receipts
"""
import argparse
import collections
import glob
import hashlib
import json
import os
import sys

SCHEMA = 'aml-claim-ceilings/v1'
LEVELS = ['NO_CLAIM', 'CALIBRATION_ONLY', 'WITNESS_REQUIRED', 'FULL_CLOSURE']
RANK = {k: i for i, k in enumerate(LEVELS)}

# receipt_class (lower-cased) -> level the receipt claims
RECEIPT_CLASS_TO_LEVEL = {
    # zero-claim / non-closure receipts
    'no_claim': 'NO_CLAIM',
    'draft': 'NO_CLAIM',
    'candidate_draft': 'NO_CLAIM',
    'ambiguity_report': 'NO_CLAIM',
    'method_note': 'NO_CLAIM',
    'checkpoint': 'NO_CLAIM',
    'method_delta': 'NO_CLAIM',
    'reproduction': 'NO_CLAIM',
    'reproduced': 'NO_CLAIM',
    # calibration / statement-only receipts
    'calibration': 'CALIBRATION_ONLY',
    'calibration_only_not_closure': 'CALIBRATION_ONLY',
    'artifact_stated': 'CALIBRATION_ONLY',
    's1_only': 'CALIBRATION_ONLY',
    # witness / refutation / recompute receipts
    'witness_pass': 'WITNESS_REQUIRED',
    'refutation_pass': 'WITNESS_REQUIRED',
    'recompute_pass': 'WITNESS_REQUIRED',
    'witness_closure': 'WITNESS_REQUIRED',
    # full closure receipts
    'full_closure': 'FULL_CLOSURE',
    'lean_closure': 'FULL_CLOSURE',
    'closure': 'FULL_CLOSURE',
    'closed': 'FULL_CLOSURE',
}


class CheckError(Exception):
    pass


def load_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def _norm_rc(receipt_class):
    return str(receipt_class or '').strip().lower()


def classify_receipt(receipt_class):
    """Map a receipt_class to its claim level; unknown classes fail closed."""
    key = _norm_rc(receipt_class)
    if not key or key not in RECEIPT_CLASS_TO_LEVEL:
        raise CheckError('unknown receipt_class %r (fail closed)' % (receipt_class,))
    return RECEIPT_CLASS_TO_LEVEL[key]


def judge_claim(ceiling, receipt_class):
    """Return (ok, claimed_level, reason)."""
    if ceiling not in RANK:
        raise CheckError('unknown claim_ceiling %r' % (ceiling,))
    claimed = classify_receipt(receipt_class)
    if RANK[claimed] > RANK[ceiling]:
        return False, claimed, 'OVERCLAIM: receipt claims %s > ceiling %s' % (claimed, ceiling)
    return True, claimed, 'ok: %s <= %s' % (claimed, ceiling)


def validate_registry(root, registry, audit):
    if not isinstance(registry, dict) or registry.get('schema') != SCHEMA:
        raise CheckError('registry schema must be %s' % SCHEMA)
    if registry.get('levels') != LEVELS:
        raise CheckError('registry levels must be %s' % LEVELS)
    entries = registry.get('entries')
    if not isinstance(entries, list) or not entries:
        raise CheckError('registry entries must be a non-empty list')
    audit_cards = audit.get('cards')
    if not isinstance(audit_cards, list):
        raise CheckError('audit cards missing')
    audit_by_id = {}
    for c in audit_cards:
        cid = c.get('card_id')
        if not cid or cid in audit_by_id:
            raise CheckError('audit duplicate/empty card_id %r' % (cid,))
        audit_by_id[cid] = c
    seen = {}
    counts = collections.Counter()
    by_tier = collections.defaultdict(collections.Counter)
    for e in entries:
        if not isinstance(e, dict):
            raise CheckError('registry entry must be an object')
        cid = e.get('card_id')
        if not cid or cid in seen:
            raise CheckError('registry duplicate/empty card_id %r' % (cid,))
        if cid not in audit_by_id:
            raise CheckError('registry card not in audit snapshot: %s' % cid)
        ac = audit_by_id[cid]
        for k in ('row_id', 'register', 'tier'):
            if e.get(k) != ac.get(k):
                raise CheckError('%s: %s %r != audit %r' % (cid, k, e.get(k), ac.get(k)))
        lvl = e.get('claim_ceiling')
        if lvl not in RANK:
            raise CheckError('%s: illegal claim_ceiling %r' % (cid, lvl))
        if not isinstance(e.get('rationale'), str) or not e['rationale'].strip():
            raise CheckError('%s: rationale required' % cid)
        detail = e.get('claim_ceiling_detail')
        if lvl == 'WITNESS_REQUIRED':
            if not isinstance(detail, dict):
                raise CheckError('%s: WITNESS_REQUIRED needs claim_ceiling_detail' % cid)
            n = detail.get('min_witness_passes')
            if not isinstance(n, int) or isinstance(n, bool) or n < 1:
                raise CheckError('%s: min_witness_passes must be int >= 1' % cid)
            for k in ('predicate', 'required_gate'):
                if not isinstance(detail.get(k), str) or not detail[k].strip():
                    raise CheckError('%s: detail.%s required' % (cid, k))
        elif detail is not None:
            raise CheckError('%s: detail only allowed for WITNESS_REQUIRED' % cid)
        seen[cid] = e
        counts[lvl] += 1
        by_tier[e['tier']][lvl] += 1
    missing = set(audit_by_id) - set(seen)
    if missing:
        raise CheckError('registry missing %d audit cards: %s' % (len(missing), sorted(missing)[:5]))
    if dict(counts) != registry.get('counts'):
        raise CheckError('registry counts drift: computed %s vs stored %s' % (dict(counts), registry.get('counts')))
    stored_by_tier = registry.get('by_tier')
    if stored_by_tier is not None:
        computed_by_tier = {t: dict(c) for t, c in by_tier.items()}
        if computed_by_tier != stored_by_tier:
            raise CheckError('registry by_tier drift')
    return seen


def validate_inline_fields(root, registry_entries):
    checked = 0
    for path in sorted(glob.glob(os.path.join(root, 'rows', '*.json'))):
        row = load_json(path)
        rid = row.get('row_id')
        ps = row.get('protocol_slots')
        if not isinstance(ps, list):
            continue
        for slot in ps:
            if not isinstance(slot, dict) or 'claim_ceiling' not in slot:
                continue
            sid = slot.get('id')
            cid = '%s/%s' % (rid, sid)
            if cid not in registry_entries:
                raise CheckError('%s: inline claim_ceiling on unregistered card' % cid)
            if slot.get('claim_ceiling') != registry_entries[cid]['claim_ceiling']:
                raise CheckError('%s: inline claim_ceiling %r != registry %r' % (
                    cid, slot.get('claim_ceiling'), registry_entries[cid]['claim_ceiling']))
            if 'claim_ceiling_detail' in slot and slot.get('claim_ceiling_detail') != registry_entries[cid].get('claim_ceiling_detail'):
                raise CheckError('%s: inline claim_ceiling_detail != registry' % cid)
            checked += 1
    return checked


def scan_receipt_judges(root, registry_entries):
    """Scan submissions/**/judge.json for receipt_class claims above ceiling."""
    audit = load_json(os.path.join(root, 'data', 'admissibility-audit.json'))
    by_row = collections.defaultdict(list)
    for c in audit['cards']:
        by_row[c['row_id']].append(c['card_id'])
    found = []
    for path in sorted(glob.glob(os.path.join(root, 'submissions', '**', 'judge.json'), recursive=True)):
        try:
            doc = load_json(path)
        except Exception:
            continue
        rc = doc.get('receipt_class')
        if not rc:
            continue
        tid = doc.get('task_id') or ''
        card = tid if tid in registry_entries else None
        if card is None:
            cands = by_row.get(tid) or []
            if len(cands) == 1:
                card = cands[0]
        if card is None:
            continue
        ok, claimed, why = judge_claim(registry_entries[card]['claim_ceiling'], rc)
        if not ok:
            found.append({
                'card_id': card,
                'row_id': registry_entries[card]['row_id'],
                'artifact': os.path.relpath(path, root).replace('\\', '/'),
                'receipt_class': rc,
                'claimed_level': claimed,
                'claim_ceiling': registry_entries[card]['claim_ceiling'],
                'reason': why,
            })
    return found


def load_overclaim_events(root):
    path = os.path.join(root, 'data', 'claim-events.jsonl')
    out = []
    if not os.path.isfile(path):
        return out
    with open(path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                ev = json.loads(line)
            except Exception:
                continue
            if isinstance(ev, dict) and ev.get('type') == 'OVERCLAIM':
                out.append(ev)
    return out


def check_tree(root, verbose=True):
    registry = load_json(os.path.join(root, 'data', 'claim-ceilings.json'))
    audit = load_json(os.path.join(root, 'data', 'admissibility-audit.json'))
    entries = validate_registry(root, registry, audit)
    inline = validate_inline_fields(root, entries)
    overclaims = scan_receipt_judges(root, entries)
    events = load_overclaim_events(root)
    unlogged = []
    for o in overclaims:
        matched = any(
            (e.get('card_id') == o['card_id'] or e.get('row_id') == o['row_id']) and
            e.get('claimed_level') == o['claimed_level'] and
            e.get('claim_ceiling') == o['claim_ceiling'] and
            e.get('receipt_class') == o['receipt_class']
            for e in events)
        if not matched:
            unlogged.append(o)
    if unlogged:
        raise CheckError('unlogged OVERCLAIM events (%d): %s' % (
            len(unlogged), json.dumps(unlogged, ensure_ascii=False)))
    if verbose:
        print('CLAIM-CEILING CHECK OK cards=%d levels=%s inline=%d scanned_overclaims=%d logged_overclaim_events=%d' % (
            len(entries), json.dumps(registry.get('counts'), sort_keys=True), inline,
            len(overclaims), len(events)))
    return entries


def selftest():
    # 1. ordered levels
    assert LEVELS == ['NO_CLAIM', 'CALIBRATION_ONLY', 'WITNESS_REQUIRED', 'FULL_CLOSURE']
    assert RANK['NO_CLAIM'] < RANK['CALIBRATION_ONLY'] < RANK['WITNESS_REQUIRED'] < RANK['FULL_CLOSURE']
    # 2. calibration allowed at calibration ceiling, witness refused
    ok, lvl, _ = judge_claim('CALIBRATION_ONLY', 'calibration_only_not_closure')
    assert ok and lvl == 'CALIBRATION_ONLY'
    ok, lvl, why = judge_claim('CALIBRATION_ONLY', 'witness_pass')
    assert not ok and lvl == 'WITNESS_REQUIRED' and 'OVERCLAIM' in why
    # 3. NO_CLAIM blocks closure but allows zero-claim method receipts
    ok, _, _ = judge_claim('NO_CLAIM', 'checkpoint')
    assert ok
    ok, _, _ = judge_claim('NO_CLAIM', 'full_closure')
    assert not ok
    # 4. FULL_CLOSURE accepts full closure; WITNESS_REQUIRED accepts witness closure not full closure
    assert judge_claim('FULL_CLOSURE', 'lean_closure')[0]
    assert judge_claim('WITNESS_REQUIRED', 'witness_pass')[0]
    assert not judge_claim('WITNESS_REQUIRED', 'lean_closure')[0]
    # 5. unknown receipt class fails closed
    try:
        classify_receipt('made_up_class')
        raise AssertionError('unknown class did not fail')
    except CheckError:
        pass
    # 6. real tree passes registry coverage and inline checks
    check_tree(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')), verbose=False)
    print('CLAIM-CEILING-SELFTEST OK 6 checks')


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('root', nargs='?', default='.')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--judge', nargs=2, metavar=('CARD_ID', 'RECEIPT_CLASS'))
    ap.add_argument('--scan-receipts', action='store_true')
    args = ap.parse_args(argv)
    root = os.path.abspath(args.root)
    if args.selftest:
        selftest()
        return 0
    try:
        if args.judge:
            registry = load_json(os.path.join(root, 'data', 'claim-ceilings.json'))
            audit = load_json(os.path.join(root, 'data', 'admissibility-audit.json'))
            entries = validate_registry(root, registry, audit)
            cid, rc = args.judge
            if cid not in entries:
                raise CheckError('unknown card_id %s' % cid)
            ok, lvl, why = judge_claim(entries[cid]['claim_ceiling'], rc)
            print(json.dumps({'card_id': cid, 'receipt_class': rc, 'claimed_level': lvl,
                              'claim_ceiling': entries[cid]['claim_ceiling'], 'allowed': ok,
                              'reason': why}, ensure_ascii=False))
            return 0 if ok else 3
        if args.scan_receipts:
            registry = load_json(os.path.join(root, 'data', 'claim-ceilings.json'))
            audit = load_json(os.path.join(root, 'data', 'admissibility-audit.json'))
            entries = validate_registry(root, registry, audit)
            found = scan_receipt_judges(root, entries)
            print(json.dumps(found, ensure_ascii=False, indent=2))
            return 0 if not found else 3
        if args.check or True:
            check_tree(root)
            return 0
    except CheckError as ex:
        print('CLAIM-CEILING REFUSED: %s' % ex)
        return 1


if __name__ == '__main__':
    sys.exit(main())