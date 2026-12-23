#!/usr/bin/env python3
"""method_gate.py -- S1-only method receipt gate for the collaboration lane.

A method receipt is a documented, machine-reproducible method note. It records
visibility/credit but NEVER closes a row and NEVER earns closure demand.

Layout:  submissions/<task_id>/method-<slug>/
  METHOD.md   one fenced ```method-receipt JSON block with:
              schema, pinned_command, pinned_environment,
              expected_exit_code, expected_stdout_sha256, scope
  origin.json task_id must equal the repo-relative submission path exactly
  judge.json  written by this gate after the pinned command reproduces stdout

Usage:
  python tools/method_gate.py submissions/ROW-2026-0304/method-example --root . --run --write-judge
  python tools/method_gate.py --root . --poison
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

SCHEMA = 'aml-method-receipt/v1'
JUDGE_SCHEMA = 'aml-method-judge/v1'
FENCE_RE = re.compile(r'```method-receipt\s*\n(.*?)\n```', re.S)
REQUIRED = ('pinned_command', 'pinned_environment', 'expected_exit_code',
            'expected_stdout_sha256', 'scope')
CANONICAL_JUDGE_FIELDS = (
    'schema', 'state', 'verified_by', 'closure_allowed', 'task_id', 'method_id',
    'pinned_command', 'pinned_environment', 'exit_code', 'stdout_sha256',
    'scope', 'note',
)


def canonical_judge(doc):
    """Return only fields that must be reproducible across judge runs.

    judged_at is intentionally excluded: it is the wall-clock time of the run.
    """
    if not isinstance(doc, dict):
        return {}
    return {key: doc.get(key) for key in CANONICAL_JUDGE_FIELDS}


def judge_diffs(committed, fresh):
    """List canonical field names whose committed and fresh values differ."""
    a = canonical_judge(committed)
    b = canonical_judge(fresh)
    return [key for key in CANONICAL_JUDGE_FIELDS if a.get(key) != b.get(key)]


def read_method_block(md_path):
    text = open(md_path, encoding='utf-8').read()
    blocks = FENCE_RE.findall(text)
    if len(blocks) != 1:
        return None, 'METHOD.md must contain exactly one ```method-receipt block (found %d)' % len(blocks)
    try:
        doc = json.loads(blocks[0])
    except Exception as ex:
        return None, 'method-receipt block is not valid JSON: %s' % ex
    if not isinstance(doc, dict) or doc.get('schema') != SCHEMA:
        return None, 'method-receipt schema must be %s' % SCHEMA
    for key in REQUIRED:
        if doc.get(key) in (None, ''):
            return None, 'method-receipt missing %s' % key
    if not isinstance(doc.get('expected_exit_code'), int):
        return None, 'expected_exit_code must be an int'
    h = str(doc.get('expected_stdout_sha256') or '')
    if len(h) != 64 or any(c not in '0123456789abcdef' for c in h):
        return None, 'expected_stdout_sha256 must be 64-hex lowercase'
    return doc, None


def validate_submission(root, rel):
    root = os.path.abspath(root)
    base = os.path.join(root, 'submissions')
    d = os.path.join(base, rel.replace('/', os.sep))
    errs = []
    if not os.path.isdir(d):
        return None, ['submission directory not found: %s' % d]
    md = os.path.join(d, 'METHOD.md')
    if not os.path.isfile(md):
        return None, ['METHOD.md missing']
    method, err = read_method_block(md)
    if err:
        return None, [err]
    origin_p = os.path.join(d, 'origin.json')
    if not os.path.isfile(origin_p):
        errs.append('origin.json missing')
        origin = None
    else:
        try:
            origin = json.load(open(origin_p, encoding='utf-8'))
        except Exception as ex:
            errs.append('origin.json invalid JSON: %s' % ex)
            origin = None
    if isinstance(origin, dict):
        if origin.get('task_id') != rel:
            errs.append('origin.json task_id %r != directory path %r' % (origin.get('task_id'), rel))
        if origin.get('origin_kind') != 'method_receipt':
            errs.append("origin.json origin_kind must be 'method_receipt'")
    return {'dir': d, 'method': method, 'origin': origin}, errs


def run_command(root, method, timeout=600):
    cmd = method['pinned_command']
    p = subprocess.run(cmd, cwd=os.path.abspath(root), shell=True,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
    out_sha = hashlib.sha256(p.stdout).hexdigest()
    return p.returncode, out_sha, p.stdout, p.stderr


def gate(root, rel, run=False, write_judge=False, timeout=600):
    rec, errs = validate_submission(root, rel)
    if errs:
        return False, errs, rec
    method = rec['method']
    if not run:
        return True, ['STRUCTURE OK (run --run to execute pinned command)'], rec
    try:
        rc, out_sha, stdout, stderr = run_command(root, method, timeout)
    except Exception as ex:
        return False, ['pinned command failed to run: %s' % ex], rec
    if rc != method['expected_exit_code']:
        return False, ['exit_code=%d != expected %d' % (rc, method['expected_exit_code'])], rec
    if out_sha != method['expected_stdout_sha256']:
        return False, ['stdout sha256=%s != expected %s' % (out_sha, method['expected_stdout_sha256'])], rec
    judge = {
        'schema': JUDGE_SCHEMA,
        'state': 'METHOD_RECORDED',
        'verified_by': 'command-output-hash',
        'closure_allowed': False,
        'task_id': rel,
        'method_id': method.get('method_id') or os.path.basename(rel),
        'pinned_command': method['pinned_command'],
        'pinned_environment': method['pinned_environment'],
        'exit_code': rc,
        'stdout_sha256': out_sha,
        'judged_at': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'scope': method['scope'],
        'note': 'S1-only method receipt; never closes a row; final truth verdict belongs to the closure lane.',
    }
    rec['judge'] = judge
    if write_judge:
        with open(os.path.join(rec['dir'], 'judge.json'), 'w', encoding='utf-8', newline='\n') as f:
            json.dump(judge, f, ensure_ascii=False, indent=2); f.write('\n')
    return True, ['METHOD RECORDED stdout_sha256=%s' % out_sha], rec


def poison(root):
    ok = True

    def make_fixture(td, *, with_origin=True, task_id='ROW-TEST/method-good', good_sha=None):
        d = os.path.join(td, 'submissions', 'ROW-TEST', 'method-good')
        os.makedirs(d, exist_ok=True)
        block = {
            'schema': SCHEMA, 'method_id': 'method-good',
            'pinned_command': 'python -c "import sys; sys.stdout.write(\'method-ok\')"',
            'pinned_environment': 'python3',
            'expected_exit_code': 0,
            'expected_stdout_sha256': good_sha or hashlib.sha256(b'method-ok').hexdigest(),
            'scope': 'fixture only; S1-only',
        }
        with open(os.path.join(d, 'METHOD.md'), 'w', encoding='utf-8', newline='\n') as f:
            f.write('# method fixture\n\n```method-receipt\n' + json.dumps(block, ensure_ascii=False, indent=2) + '\n```\n')
        if with_origin:
            with open(os.path.join(d, 'origin.json'), 'w', encoding='utf-8', newline='\n') as f:
                json.dump({'origin_kind': 'method_receipt', 'task_id': task_id, 'row_id': 'ROW-TEST'}, f, indent=2)
                f.write('\n')

    def case(label, expect_ok, **kw):
        nonlocal ok
        td = tempfile.mkdtemp(prefix='method-gate-poison-')
        try:
            make_fixture(td, **kw)
            good, msgs, _ = gate(td, 'ROW-TEST/method-good', run=True)
            passed = (good == expect_ok)
            ok = ok and passed
            print('%s  %-40s %s' % ('PASS' if passed else 'FAIL', label, '; '.join(msgs)[:160]))
        finally:
            shutil.rmtree(td, ignore_errors=True)

    case('positive control: method receipt runs', True)
    case('poison: missing origin.json', False, with_origin=False)
    case('poison: task_id mismatched', False, task_id='ROW-OTHER/method-good')
    case('poison: wrong expected stdout sha', False, good_sha='0' * 64)
    print('POISON', 'OK' if ok else 'BROKEN')
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('submission', nargs='?', help='repo-relative path under submissions/')
    ap.add_argument('--root', default='.')
    ap.add_argument('--run', action='store_true')
    ap.add_argument('--write-judge', action='store_true')
    ap.add_argument('--timeout', type=int, default=600)
    ap.add_argument('--poison', action='store_true')
    a = ap.parse_args()
    if a.poison:
        return poison(a.root)
    if not a.submission:
        ap.error('submission path required unless --poison')
    rel = a.submission.replace('\\', '/').strip('/')
    if rel.startswith('submissions/'):
        rel = rel[len('submissions/'):]
    good, msgs, rec = gate(a.root, rel, run=a.run, write_judge=a.write_judge, timeout=a.timeout)
    for m in msgs:
        print(('OK: ' if good else 'REFUSED: ') + m)
    return 0 if good else 1


if __name__ == '__main__':
    sys.exit(main())