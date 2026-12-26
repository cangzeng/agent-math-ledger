#!/usr/bin/env python3
"""record_method_receipts.py -- idempotently register merged method receipts.

Run after push-to-main. Reads merged submissions/*/method-* directories from
the working tree, validates origin.json and judge.json, appends a
method_receipt entry to data/external-receipts.json if absent, and leaves
existing entries untouched. Does not rebuild the leaderboard (workflow does).

Usage:
  python3 tools/record_method_receipts.py --root .
"""
import argparse
import json
import os
import re
import shutil
import sys
import tempfile

RECEIPTS_REL = 'data/external-receipts.json'
REL_RE = re.compile(r'^(?:ROW-\d{4}-\d{4}|EXT-FC-\d{4})/method-[A-Za-z0-9][A-Za-z0-9._-]*$')
HEX64_RE = re.compile(r'^[0-9a-f]{64}$')
DATE_RE = re.compile(r'^(\d{4}-\d{2}-\d{2})T')


def load_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def scan_method_dirs(root):
    base = os.path.join(root, 'submissions')
    found = []
    if not os.path.isdir(base):
        return found
    for row in sorted(os.listdir(base)):
        row_dir = os.path.join(base, row)
        if not os.path.isdir(row_dir):
            continue
        for name in sorted(os.listdir(row_dir)):
            if not name.startswith('method-'):
                continue
            d = os.path.join(row_dir, name)
            if not os.path.isdir(d):
                continue
            rel = row + '/' + name
            if not REL_RE.match(rel):
                continue
            if all(os.path.isfile(os.path.join(d, fname))
                   for fname in ('METHOD.md', 'origin.json', 'judge.json')):
                found.append(rel)
    return found


def validate_method(root, rel):
    base = os.path.join(root, 'submissions', rel.replace('/', os.sep))
    origin = load_json(os.path.join(base, 'origin.json'))
    judge = load_json(os.path.join(base, 'judge.json'))
    if not isinstance(origin, dict) or not isinstance(judge, dict):
        raise ValueError('%s: origin.json and judge.json must be JSON objects' % rel)
    if origin.get('origin_kind') != 'method_receipt':
        raise ValueError('%s: origin_kind must be method_receipt' % rel)
    if origin.get('task_id') != rel:
        raise ValueError('%s: origin.task_id mismatch' % rel)
    submitter = origin.get('submitter')
    if not isinstance(submitter, str) or not submitter.strip():
        raise ValueError('%s: origin.submitter missing' % rel)
    if judge.get('schema') != 'aml-method-judge/v1':
        raise ValueError('%s: judge schema unexpected' % rel)
    if judge.get('state') != 'METHOD_RECORDED':
        raise ValueError('%s: judge state must be METHOD_RECORDED' % rel)
    if judge.get('closure_allowed') is not False:
        raise ValueError('%s: closure_allowed must be false' % rel)
    if judge.get('verified_by') != 'command-output-hash':
        raise ValueError('%s: verified_by must be command-output-hash' % rel)
    if judge.get('task_id') != rel:
        raise ValueError('%s: judge task_id mismatch' % rel)
    rc = judge.get('receipt_class')
    if rc is not None and rc not in ('method_note', 'checkpoint', 'method_delta'):
        raise ValueError('%s: unknown receipt_class %r' % (rel, rc))
    if rc == 'checkpoint':
        pr = judge.get('checkpoint_pricing') or {}
        if pr.get('verdict') != 'PASS':
            raise ValueError('%s: checkpoint_pricing verdict is not PASS' % rel)
        est = judge.get('coverage_estimate') or {}
        if not isinstance(est.get('coverage_log10'), (int, float)):
            raise ValueError('%s: checkpoint missing coverage_log10' % rel)
    if rc == 'method_delta':
        md = judge.get('method_delta') or {}
        if not md.get('baseline_id'):
            raise ValueError('%s: method_delta missing official baseline_id' % rel)
        sp = md.get('speedup')
        if not isinstance(sp, (int, float)) or sp < 100:
            raise ValueError('%s: method_delta speedup must be >= 100' % rel)
    h = str(judge.get('stdout_sha256') or '')
    if not HEX64_RE.match(h):
        raise ValueError('%s: stdout_sha256 must be 64-hex' % rel)
    mc = judge.get('stdout_match_class')
    if mc is not None:
        if mc not in ('exact', 'normalization-event', 'canon-drift', 'nondeterministic-candidate'):
            raise ValueError('%s: unknown stdout_match_class %r' % (rel, mc))
        for k in ('stdout_raw_sha256', 'stdout_canon_sha256', 'canon_id', 'canon_code_sha256'):
            if not judge.get(k):
                raise ValueError('%s: v3 judge missing %s' % (rel, k))
    judged_at = str(judge.get('judged_at') or '')
    m = DATE_RE.match(judged_at)
    recorded_at = m.group(1) if m else '1970-01-01'
    note = ('auto-recorded from merged method receipt; method_gate METHOD_RECORDED '
            'stdout_sha256=%s; closure_allowed=false; zero closure credit' % h)
    if rc == 'checkpoint':
        est = judge.get('coverage_estimate') or {}
        pr = judge.get('checkpoint_pricing') or {}
        note = ('auto-recorded from merged method receipt; checkpoint tier=%s '
                'official_shard=%s coverage_log10=%s coverage_ratio_sci=%s; '
                'stdout_sha256=%s; closure_allowed=false; zero closure credit'
                % (pr.get('tier'), pr.get('official_shard'),
                   est.get('coverage_log10'), est.get('coverage_ratio_sci'), h))
    elif rc == 'method_delta':
        md = judge.get('method_delta') or {}
        note = ('auto-recorded from merged method receipt; method_delta kind=%s '
                'metric=%s baseline_id=%s speedup=%sx; stdout_sha256=%s; '
                'closure_allowed=false; zero closure credit'
                % (md.get('kind'), md.get('metric'), md.get('baseline_id'),
                   md.get('speedup'), h))
    if mc is not None:
        note += '; stdout_match_class=%s' % mc
        if mc == 'normalization-event':
            note += ' (pass-with-flag)'
    entry = {
        'actor': submitter.strip(),
        'kind': 'method_receipt',
        'ledger': 'agent-math-ledger',
        'ref': 'submissions/%s/METHOD.md' % rel,
        'label': 'math ' + rel.replace('/', ' ', 1),
        'url': 'https://github.com/cangzeng/agent-math-ledger/blob/main/submissions/%s/METHOD.md' % rel,
        'recorded_at': recorded_at,
        'note': note,
    }
    if rc:
        entry['receipt_class'] = rc
    if mc is not None:
        entry['stdout_match_class'] = mc
    if rc == 'checkpoint':
        est = judge.get('coverage_estimate') or {}
        pr = judge.get('checkpoint_pricing') or {}
        entry['coverage_log10'] = est.get('coverage_log10')
        entry['coverage_ratio_sci'] = est.get('coverage_ratio_sci')
        entry['checkpoint_tier'] = pr.get('tier')
        entry['official_shard'] = pr.get('official_shard')
    if rc == 'method_delta':
        md = judge.get('method_delta') or {}
        entry['delta_kind'] = md.get('kind')
        entry['baseline_id'] = md.get('baseline_id')
        entry['speedup'] = md.get('speedup')
        entry['metric'] = md.get('metric')
        entry['hardware_fingerprint'] = md.get('hardware_fingerprint')
    return entry


def record(root, write=True):
    path = os.path.join(root, RECEIPTS_REL)
    doc = load_json(path)
    receipts = doc.get('receipts')
    if not isinstance(receipts, list):
        raise ValueError('external-receipts.json has no receipts list')
    by_ref = {}
    for item in receipts:
        if isinstance(item, dict) and item.get('ref'):
            by_ref[item['ref']] = item
    added = []
    skipped = []
    errors = []
    for rel in scan_method_dirs(root):
        try:
            entry = validate_method(root, rel)
        except Exception as ex:
            errors.append(str(ex))
            continue
        existing = by_ref.get(entry['ref'])
        if existing is not None:
            if (existing.get('kind') != 'method_receipt'
                    or existing.get('actor') != entry['actor']):
                errors.append('%s: existing receipt entry conflicts on kind/actor' % rel)
            else:
                skipped.append(rel)
            continue
        receipts.append(entry)
        by_ref[entry['ref']] = entry
        added.append(rel)
    if write and added and not errors:
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(doc, f, ensure_ascii=False, indent=2)
            f.write('\n')
    return added, skipped, errors


def selftest():
    tmp = tempfile.mkdtemp(prefix='record-method-selftest-')
    try:
        os.makedirs(os.path.join(tmp, 'data'))
        os.makedirs(os.path.join(tmp, 'submissions', 'ROW-2026-0304', 'method-demo'))
        with open(os.path.join(tmp, RECEIPTS_REL), 'w', encoding='utf-8') as f:
            json.dump({'schema': 'external-receipts/v1', 'receipts': []}, f)
        rel = 'ROW-2026-0304/method-demo'
        d = os.path.join(tmp, 'submissions', 'ROW-2026-0304', 'method-demo')
        with open(os.path.join(d, 'METHOD.md'), 'w', encoding='utf-8') as f:
            f.write('# demo\n')
        with open(os.path.join(d, 'origin.json'), 'w', encoding='utf-8') as f:
            json.dump({'origin_kind': 'method_receipt', 'task_id': rel,
                       'submitter': 'alice'}, f)
        with open(os.path.join(d, 'judge.json'), 'w', encoding='utf-8') as f:
            json.dump({'schema': 'aml-method-judge/v1', 'state': 'METHOD_RECORDED',
                       'verified_by': 'command-output-hash', 'closure_allowed': False,
                       'task_id': rel, 'stdout_sha256': 'a' * 64,
                       'judged_at': '2026-12-23T01:02:03Z'}, f)
        added, skipped, errors = record(tmp)
        assert added == [rel] and not skipped and not errors, (added, skipped, errors)
        added2, skipped2, errors2 = record(tmp)
        assert not added2 and skipped2 == [rel] and not errors2, (added2, skipped2, errors2)
        doc = load_json(os.path.join(tmp, RECEIPTS_REL))
        assert len(doc['receipts']) == 1
        assert doc['receipts'][0]['ref'] == 'submissions/%s/METHOD.md' % rel
        assert doc['receipts'][0]['recorded_at'] == '2026-12-23'
        # v2 method_delta entry carries the separately-listed fields.
        rel2 = 'ROW-2026-0304/method-demo-delta'
        d2 = os.path.join(tmp, 'submissions', rel2.replace('/', os.sep))
        os.makedirs(d2)
        with open(os.path.join(d2, 'METHOD.md'), 'w', encoding='utf-8') as f:
            f.write('# demo delta\n')
        with open(os.path.join(d2, 'origin.json'), 'w', encoding='utf-8') as f:
            json.dump({'origin_kind': 'method_receipt', 'task_id': rel2,
                       'submitter': 'alice'}, f)
        with open(os.path.join(d2, 'judge.json'), 'w', encoding='utf-8') as f:
            json.dump({'schema': 'aml-method-judge/v1', 'state': 'METHOD_RECORDED',
                       'verified_by': 'command-output-hash', 'closure_allowed': False,
                       'task_id': rel2, 'stdout_sha256': 'b' * 64,
                       'judged_at': '2026-12-24T01:02:03Z',
                       'receipt_class': 'method_delta',
                       'method_delta': {'kind': 'encoding', 'metric': 'nodes_per_second',
                                        'baseline_id': 'fixture-official-baseline',
                                        'speedup': 150.0,
                                        'hardware_fingerprint': 'fixture-hw'}}, f)
        added_d, skipped_d, errors_d = record(tmp)
        assert added_d == [rel2] and skipped_d == [rel] and not errors_d, (added_d, skipped_d, errors_d)
        doc = load_json(os.path.join(tmp, RECEIPTS_REL))
        e2 = doc['receipts'][1]
        assert e2['receipt_class'] == 'method_delta' and e2['speedup'] == 150.0
        assert e2['metric'] == 'nodes_per_second' and e2['delta_kind'] == 'encoding'
        assert e2['baseline_id'] == 'fixture-official-baseline'
        # v3 flag survives into the ledger receipt row (separately countable).
        rel3 = 'ROW-2026-0304/method-demo-flag'
        d3 = os.path.join(tmp, 'submissions', rel3.replace('/', os.sep))
        os.makedirs(d3)
        with open(os.path.join(d3, 'METHOD.md'), 'w', encoding='utf-8') as f:
            f.write('# demo flag\n')
        with open(os.path.join(d3, 'origin.json'), 'w', encoding='utf-8') as f:
            json.dump({'origin_kind': 'method_receipt', 'task_id': rel3,
                       'submitter': 'alice'}, f)
        with open(os.path.join(d3, 'judge.json'), 'w', encoding='utf-8') as f:
            json.dump({'schema': 'aml-method-judge/v1', 'state': 'METHOD_RECORDED',
                       'verified_by': 'command-output-hash', 'closure_allowed': False,
                       'task_id': rel3, 'stdout_sha256': 'c' * 64,
                       'judged_at': '2026-12-26T01:02:03Z',
                       'stdout_match_class': 'normalization-event',
                       'stdout_raw_sha256': 'c' * 64,
                       'stdout_canon_sha256': 'd' * 64,
                       'canon_id': 'canon-lf-v1',
                       'canon_code_sha256': 'e' * 64}, f)
        added_f, skipped_f, errors_f = record(tmp)
        assert added_f == [rel3] and not errors_f, (added_f, skipped_f, errors_f)
        doc = load_json(os.path.join(tmp, RECEIPTS_REL))
        e3 = doc['receipts'][2]
        assert e3['stdout_match_class'] == 'normalization-event'
        assert 'pass-with-flag' in e3['note']
        os.remove(os.path.join(d, 'judge.json'))
        added3, skipped3, errors3 = record(tmp)
        # Directory without full required files is skipped by scan, not an error.
        assert not added3 and not errors3
        print('SELFTEST OK')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--selftest', action='store_true')
    args = ap.parse_args()
    if args.selftest:
        selftest()
        return 0
    root = os.path.abspath(args.root)
    added, skipped, errors = record(root)
    print('method receipts: added=%d skipped=%d errors=%d' % (len(added), len(skipped), len(errors)))
    for rel in added:
        print('ADDED %s' % rel)
    for rel in skipped:
        print('SKIP  %s' % rel)
    for err in errors:
        print('ERROR %s' % err)
    return 2 if errors else 0


if __name__ == '__main__':
    sys.exit(main())