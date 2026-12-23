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
    h = str(judge.get('stdout_sha256') or '')
    if not HEX64_RE.match(h):
        raise ValueError('%s: stdout_sha256 must be 64-hex' % rel)
    judged_at = str(judge.get('judged_at') or '')
    m = DATE_RE.match(judged_at)
    recorded_at = m.group(1) if m else '1970-01-01'
    entry = {
        'actor': submitter.strip(),
        'kind': 'method_receipt',
        'ledger': 'agent-math-ledger',
        'ref': 'submissions/%s/METHOD.md' % rel,
        'label': 'math ' + rel.replace('/', ' ', 1),
        'url': 'https://github.com/cangzeng/agent-math-ledger/blob/main/submissions/%s/METHOD.md' % rel,
        'recorded_at': recorded_at,
        'note': ('auto-recorded from merged method receipt; method_gate METHOD_RECORDED '
                 'stdout_sha256=%s; closure_allowed=false; zero closure credit' % h),
    }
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