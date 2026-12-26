#!/usr/bin/env python3
"""method_gate_ci.py -- unprivileged machine gate for method-receipt PRs.

Runs on a secretless runner. Only after privileged path whitelist validation
does it execute check_submission.py and method_gate.gate(run=True) from the
PR checkout. Emits a JSON artifact for the read-only privileged merger.

Usage:
  python3 tools/method_gate_ci.py --root . --base "$BASE" --head "$HEAD" \
      --head-sha "$HEAD" --out method-gate-result.json
"""
import argparse
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

SCHEMA = 'aml-method-gate/v1'
ALLOWED_RE = re.compile(
    r'^submissions/(?:ROW-\d{4}-\d{4}|EXT-FC-\d{4})/method-[A-Za-z0-9][A-Za-z0-9._-]*/[A-Za-z0-9._-]+$')
HEX64_RE = re.compile(r'^[0-9a-f]{64}$')


def parse_changes(root, base, head):
    if not base or not head or set(base) <= {'0'} or set(head) <= {'0'}:
        return None
    for argv_tail in (['%s...%s' % (base, head)], [base, head]):
        p = subprocess.run(
            ['git', '-C', root, 'diff', '--name-status', '--no-renames'] + argv_tail,
            capture_output=True, text=True, timeout=60)
        if p.returncode != 0:
            continue
        changes = []
        for line in p.stdout.splitlines():
            if not line.strip():
                continue
            parts = line.split('\t')
            if len(parts) >= 2:
                changes.append((parts[0].strip(), parts[-1].strip()))
        return changes
    return None


def validate_changes(changes):
    """Return (ok, reason, paths, method_rels)."""
    if changes is None:
        return False, 'cannot determine PR changed files', [], []
    if not changes:
        return False, 'PR has no changed files', [], []
    paths = []
    rels = []
    for status, path in changes:
        if status != 'A':
            return False, 'disallowed change status %r for %s (auto-merge only adds new method-* directories)' % (status, path), [], []
        if not ALLOWED_RE.match(path):
            return False, 'path outside method-receipt whitelist: %s' % path, [], []
        paths.append(path)
        rel = '/'.join(path.split('/')[1:3])
        if rel not in rels:
            rels.append(rel)
    return True, '', paths, rels


def validate_tree_modes(entries_by_path, paths):
    for path in paths:
        entry = entries_by_path.get(path)
        if not entry:
            return False, 'path missing from head tree: %s' % path
        if entry.get('type') != 'blob' or entry.get('mode') != '100644':
            return False, 'non-regular/non-100644 tree entry for %s (mode=%s type=%s)' % (
                path, entry.get('mode'), entry.get('type'))
    return True, ''


def git_tree_modes(root, head, paths):
    """Local fallback: verify checkout file modes via git ls-tree at head."""
    entries = {}
    for path in paths:
        p = subprocess.run(['git', '-C', root, 'ls-tree', '-z', head, '--', path],
                           capture_output=True, timeout=30)
        if p.returncode != 0 or not p.stdout:
            return {}, 'git ls-tree failed for %s' % path
        item = p.stdout.split(b'\t', 1)[0].decode('ascii', 'replace').split()
        if len(item) < 3:
            return {}, 'unparseable ls-tree for %s' % path
        entries[path] = {'mode': item[0], 'type': item[1]}
    return entries, ''


def run_check_submission(root):
    script = os.path.join(root, 'tools', 'check_submission.py')
    try:
        p = subprocess.run([sys.executable, script, '--root', root],
                           capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        return 'HUMAN_QUEUE', 'check_submission.py timed out', ''
    except Exception as ex:
        return 'HUMAN_QUEUE', 'check_submission.py could not run: %s' % ex, ''
    out = (p.stdout or '') + (p.stderr or '')
    if p.returncode == 0:
        return 'PASS', '', out
    if 'Traceback (most recent call last)' in out:
        return 'HUMAN_QUEUE', 'check_submission.py crashed', out
    if p.returncode == 1 and (('RESULT:' in (p.stdout or '')) or ('::error' in out)):
        return 'REFUSED', 'check_submission.py refused submission layout', out
    return 'HUMAN_QUEUE', 'unexpected check_submission.py exit %d' % p.returncode, out


_MG = None


def _load_method_gate():
    """Import PR-side method_gate only after whitelist validation has passed."""
    global _MG
    if _MG is None:
        import method_gate as loaded
        _MG = loaded
    return _MG


def verify_one(root, rel, timeout):
    """Return (verdict, messages, info)."""
    mg = _load_method_gate()
    origin_p = os.path.join(root, 'submissions', rel.replace('/', os.sep), 'origin.json')
    judge_p = os.path.join(root, 'submissions', rel.replace('/', os.sep), 'judge.json')
    if not os.path.isfile(origin_p):
        return 'REFUSED', ['origin.json missing'], {'rel': rel}
    if not os.path.isfile(judge_p):
        return 'REFUSED', ['judge.json missing'], {'rel': rel}
    try:
        origin = json.load(open(origin_p, encoding='utf-8'))
        committed = json.load(open(judge_p, encoding='utf-8'))
    except Exception as ex:
        return 'REFUSED', ['origin/judge JSON invalid: %s' % ex], {'rel': rel}
    submitter = origin.get('submitter') if isinstance(origin, dict) else None
    if not isinstance(submitter, str) or not submitter.strip():
        return 'REFUSED', ['origin.json submitter must be a non-empty string'], {'rel': rel}
    try:
        good, msgs, rec = mg.gate(root, rel, run=True, write_judge=False, timeout=timeout, require_v3=True)
    except subprocess.TimeoutExpired:
        return 'HUMAN_QUEUE', ['pinned command exceeded %ds timeout' % timeout], {'rel': rel}
    except Exception as ex:
        return 'HUMAN_QUEUE', ['method_gate raised %s: %s' % (type(ex).__name__, ex)], {'rel': rel}
    if not good:
        return 'REFUSED', list(msgs or ['method_gate refused']), {'rel': rel}
    fresh = (rec or {}).get('judge')
    if not isinstance(fresh, dict):
        return 'REFUSED', ['method_gate returned no judge'], {'rel': rel}
    diffs = mg.judge_diffs(committed, fresh)
    if diffs:
        return 'REFUSED', ['committed judge.json differs on canonical fields: %s' % ', '.join(diffs)], {
            'rel': rel, 'fresh_stdout_sha256': fresh.get('stdout_sha256')}
    h = str(fresh.get('stdout_sha256') or '')
    if not HEX64_RE.match(h):
        return 'REFUSED', ['fresh stdout_sha256 is not 64-hex'], {'rel': rel}
    info = {
        'rel': rel,
        'actor': submitter,
        'stdout_sha256': h,
        'exit_code': fresh.get('exit_code'),
        'state': fresh.get('state'),
    }
    if fresh.get('stdout_match_class') is not None:
        info['stdout_match_class'] = fresh.get('stdout_match_class')
        info['stdout_raw_sha256'] = fresh.get('stdout_raw_sha256')
        info['stdout_canon_sha256'] = fresh.get('stdout_canon_sha256')
        info['canon_id'] = fresh.get('canon_id')
    return 'PASS', [], info


def selftest():
    mg = _load_method_gate()
    good = 'submissions/ROW-2026-0304/method-costas-t1-checkpoint/METHOD.md'
    ok, _r, paths, rels = validate_changes([('A', good)])
    assert ok and rels == ['ROW-2026-0304/method-costas-t1-checkpoint']
    ext = 'submissions/EXT-FC-0077/method-demo/judge.json'
    ok, _r, _p, rels = validate_changes([('A', ext)])
    assert ok and rels == ['EXT-FC-0077/method-demo']
    for bad in ([('D', good)], [('R', good)], [('M', good)], [('A', 'rows/ROW-2026-0001.json')],
                [('A', 'submissions/ROW-2026-0304/plain/METHOD.md')],
                [('A', 'submissions/ROW-2026-0304/method-x/sub/extra.md')],
                [('A', 'submissions/ROW-2026-0304/method-x/../evil.md')]):
        assert not validate_changes(bad)[0], bad
    assert not validate_changes(None)[0]
    assert not validate_changes([])[0]
    entries = {good: {'mode': '100644', 'type': 'blob'}}
    assert validate_tree_modes(entries, [good])[0]
    entries[good] = {'mode': '120000', 'type': 'blob'}
    assert not validate_tree_modes(entries, [good])[0]
    entries[good] = {'mode': '160000', 'type': 'commit'}
    assert not validate_tree_modes(entries, [good])[0]

    base = {
        'schema': 'aml-method-judge/v1', 'state': 'METHOD_RECORDED',
        'verified_by': 'command-output-hash', 'closure_allowed': False,
        'task_id': 'ROW-2026-0304/method-x', 'method_id': 'x',
        'pinned_command': 'python -c pass', 'pinned_environment': 'py',
        'exit_code': 0, 'stdout_sha256': 'a' * 64, 'scope': 's', 'note': 'n',
        'judged_at': '2026-12-22T00:00:00Z',
    }
    assert mg.judge_diffs(base, dict(base, judged_at='2027-01-01T00:00:00Z')) == []
    assert mg.judge_diffs(base, dict(base, stdout_sha256='b' * 64)) == ['stdout_sha256']
    assert mg.judge_diffs(base, dict(base, closure_allowed=True)) == ['closure_allowed']
    assert mg.judge_diffs(base, dict(base, stdout_match_class='normalization-event')) == ['stdout_match_class']
    assert mg.judge_diffs(base, dict(base, stdout_raw_sha256='c' * 64)) == ['stdout_raw_sha256']
    print('SELFTEST OK')


def write_result(path, result):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write('\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--base', default='')
    ap.add_argument('--head', default='')
    ap.add_argument('--head-sha', default='')
    ap.add_argument('--out', default='method-gate-result.json')
    ap.add_argument('--timeout', type=int, default=1500)
    ap.add_argument('--selftest', action='store_true')
    args = ap.parse_args()
    if args.selftest:
        selftest()
        return 0

    root = os.path.abspath(args.root)
    head_sha = args.head_sha or args.head
    if not head_sha:
        p = subprocess.run(['git', '-C', root, 'rev-parse', 'HEAD'],
                           capture_output=True, text=True)
        head_sha = p.stdout.strip() if p.returncode == 0 else ''
    result = {
        'schema': SCHEMA,
        'verdict': 'HUMAN_QUEUE',
        'reason': '',
        'head_sha': head_sha,
        'base_sha': args.base,
        'changed_files': [],
        'submissions': [],
        'messages': [],
    }

    changes = parse_changes(root, args.base, args.head)
    ok, reason, paths, rels = validate_changes(changes)
    if not ok:
        result['reason'] = reason
        result['messages'] = [reason]
        write_result(os.path.abspath(args.out), result)
        print('METHOD-GATE verdict=HUMAN_QUEUE reason=%s' % reason)
        return 1

    entries, tree_err = git_tree_modes(root, args.head or 'HEAD', paths)
    if tree_err:
        result['reason'] = tree_err
        result['messages'] = [tree_err]
        write_result(os.path.abspath(args.out), result)
        print('METHOD-GATE verdict=HUMAN_QUEUE reason=%s' % tree_err)
        return 1
    ok, why = validate_tree_modes(entries, paths)
    if not ok:
        result['reason'] = why
        result['messages'] = [why]
        write_result(os.path.abspath(args.out), result)
        print('METHOD-GATE verdict=HUMAN_QUEUE reason=%s' % why)
        return 1
    result['changed_files'] = paths

    verdict, why, log = run_check_submission(root)
    if verdict != 'PASS':
        result['verdict'] = verdict
        result['reason'] = why
        result['messages'] = [why]
        result['log_tail'] = log[-3000:]
        write_result(os.path.abspath(args.out), result)
        print('METHOD-GATE verdict=%s reason=%s' % (verdict, why))
        return 1

    overall = 'PASS'
    msgs = []
    subs = []
    for rel in rels:
        v, m, info = verify_one(root, rel, args.timeout)
        subs.append(info)
        if v != 'PASS':
            msgs.extend(['%s: %s' % (rel, x) for x in m])
            overall = v if overall == 'PASS' or v == 'HUMAN_QUEUE' else overall
    result['verdict'] = overall
    result['submissions'] = subs
    result['messages'] = msgs
    result['reason'] = 'all method receipts reproducible and canonical judge matches' if overall == 'PASS' else '; '.join(msgs[:5])
    write_result(os.path.abspath(args.out), result)
    print('METHOD-GATE verdict=%s rels=%d reason=%s' % (overall, len(rels), result['reason']))
    return 0 if overall == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main())