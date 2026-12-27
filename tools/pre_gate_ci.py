#!/usr/bin/env python3
"""pre_gate_ci.py -- unprivileged form gate for submissions PRs.

Runs only on a secretless runner. Writes a small verdict artifact; the
privileged workflow_run closer reads that artifact, never PR code.

Usage:
  python3 tools/pre_gate_ci.py --root . --out pre-gate-result.json \
      --base "$BASE" --head "$HEAD" --event pull_request --head-sha "$HEAD"
"""
import argparse
import json
import os
import re
import subprocess
import sys

SCHEMA = 'aml-pre-gate/v1'
EXT_FC_RE = re.compile(r'^EXT-FC-\d{4}$')

try:
    import judge_verdict_v4 as jv4
except Exception:
    try:
        from tools import judge_verdict_v4 as jv4
    except Exception:
        jv4 = None


def tri_state(verdict):
    """Map legacy pre-gate verdicts onto PASS / FAIL / UNDETERMINED."""
    if verdict == 'PASS':
        rec = {'verdict': 'PASS', 'undetermined': None}
    elif verdict == 'REFUSED':
        rec = {'verdict': 'FAIL', 'undetermined': None}
    elif verdict == 'HUMAN_QUEUE':
        rec = {'verdict': 'UNDETERMINED', 'undetermined': {
            'account': 'unresolved_conflict',
            'cost_bearer': 'independent_arbiter',
            'next_action': 'route the scope conflict to an independent arbiter'}}
    else:
        rec = {'verdict': 'UNDETERMINED', 'undetermined': {
            'account': 'missing_data',
            'cost_bearer': 'acquisition_channel',
            'next_action': 'inspect runner error and rerun the gate'}}
    if jv4 is not None:
        if rec['verdict'] == 'UNDETERMINED':
            acct = rec['undetermined']['account']
            return jv4.attach({}, 'UNDETERMINED', acct, rec['undetermined']['next_action'])
        return jv4.attach({}, rec['verdict'])
    rec['judge_verdict_schema'] = 'aml-judge-verdict/v4'
    return rec


def classify_check(returncode, stdout, stderr):
    """Classify check_submission.py output without guessing from exit code alone."""
    combined = (stdout or '') + (stderr or '')
    if returncode == 0:
        return 'PASS', 'check_submission.py reports all submission directories well formed'
    if 'Traceback (most recent call last)' in combined:
        return 'ERROR', 'check_submission.py crashed'
    if returncode == 1 and (('RESULT:' in (stdout or '')) or ('::error' in combined)):
        return 'REFUSED', 'check_submission.py found malformed submission layout'
    return 'ERROR', 'unexpected check_submission.py exit code %s' % returncode


def changed_files(root, base, head):
    """Return [(status, path)] from git diff, or None if the diff is unavailable."""
    if not base or not head or set(base) <= {'0'} or set(head) <= {'0'}:
        return None
    for spec in ('%s...%s' % (base, head), '%s %s' % (base, head)):
        argv = ['git', '-C', root, 'diff', '--name-status', '--no-renames']
        argv.extend(spec.split())
        p = subprocess.run(argv, capture_output=True, text=True, timeout=60)
        if p.returncode != 0:
            continue
        rows = []
        for line in p.stdout.splitlines():
            if not line.strip():
                continue
            parts = line.split('\t')
            if len(parts) >= 2:
                rows.append((parts[0].strip(), parts[-1].strip()))
        return rows
    return None


def is_ext_fc_card_file(path):
    """True when a changed path belongs to an EXT-FC card overlay (not method-*)."""
    parts = path.split('/')
    if len(parts) < 3 or parts[0] != 'submissions' or not EXT_FC_RE.match(parts[1]):
        return False
    if parts[2].startswith('method-'):
        return False
    return True


def evaluate_scope(event, changes):
    """Return (ok, reason, lean_needed)."""
    if changes is None:
        return True, 'changed files unavailable; conservative lean_needed=true', True
    if event == 'pull_request':
        outside = [path for _status, path in changes if not path.startswith('submissions/')]
        if outside:
            return False, 'PR touches paths outside submissions/: %s' % ', '.join(outside[:10]), False
    return True, '', any(is_ext_fc_card_file(path) for _status, path in changes)


def run_check_submission(root):
    script = os.path.join(root, 'tools', 'check_submission.py')
    if not os.path.isfile(script):
        return 'ERROR', 'tools/check_submission.py missing', 2, ''
    try:
        p = subprocess.run([sys.executable, script, '--root', root],
                           capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        return 'ERROR', 'check_submission.py timed out', 124, ''
    except Exception as ex:
        return 'ERROR', 'check_submission.py could not run: %s' % ex, 2, ''
    verdict, reason = classify_check(p.returncode, p.stdout, p.stderr)
    return verdict, reason, p.returncode, (p.stdout or '') + (p.stderr or '')


def selftest():
    assert classify_check(0, 'RESULT: 2 submission directories well formed\n', '')[0] == 'PASS'
    assert classify_check(1, 'RESULT: 1 submission directory failed\n', '')[0] == 'REFUSED'
    assert classify_check(1, 'Traceback (most recent call last):\n...', '')[0] == 'ERROR'
    assert classify_check(1, '', 'boom')[0] == 'ERROR'
    assert classify_check(2, 'RESULT: 1 failed\n', '')[0] == 'ERROR'
    assert is_ext_fc_card_file('submissions/EXT-FC-0077/Statement.lean')
    assert not is_ext_fc_card_file('submissions/EXT-FC-0077/method-foo/judge.json')
    assert not is_ext_fc_card_file('submissions/ROW-2026-0304/METHOD.md')
    ok, _reason, lean = evaluate_scope('pull_request', [('A', 'submissions/ROW-2026-0304/method-x/METHOD.md')])
    assert ok and not lean
    ok, _reason, lean = evaluate_scope('pull_request', [('A', 'submissions/EXT-FC-0077/Statement.lean')])
    assert ok and lean
    ok, _reason, lean = evaluate_scope('pull_request', [('M', 'tools/method_gate.py')])
    assert not ok and not lean
    assert tri_state('PASS')['verdict'] == 'PASS'
    assert tri_state('REFUSED')['verdict'] == 'FAIL'
    assert tri_state('ERROR')['verdict'] == 'UNDETERMINED'
    assert tri_state('HUMAN_QUEUE')['verdict'] == 'UNDETERMINED'
    print('SELFTEST OK')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--out', default='pre-gate-result.json')
    ap.add_argument('--base', default='')
    ap.add_argument('--head', default='')
    ap.add_argument('--event', default='pull_request')
    ap.add_argument('--head-sha', default='')
    ap.add_argument('--selftest', action='store_true')
    args = ap.parse_args()
    if args.selftest:
        selftest()
        return 0

    root = os.path.abspath(args.root)
    changes = changed_files(root, args.base, args.head)
    scope_ok, scope_reason, lean_needed = evaluate_scope(args.event, changes)
    if not scope_ok:
        verdict, reason, rc, log = 'HUMAN_QUEUE', scope_reason, 2, ''
    else:
        verdict, reason, rc, log = run_check_submission(root)
        if verdict != 'PASS':
            lean_needed = False
    if changes is None:
        files = []
    else:
        files = [path for _status, path in changes]
    head_sha = args.head_sha
    if not head_sha:
        p = subprocess.run(['git', '-C', root, 'rev-parse', 'HEAD'],
                           capture_output=True, text=True)
        head_sha = p.stdout.strip() if p.returncode == 0 else ''

    tri = tri_state(verdict)
    result = {
        'schema': SCHEMA,
        'verdict': verdict,
        'verdict_tri': tri.get('verdict'),
        'judge_verdict_schema': tri.get('judge_verdict_schema'),
        'undetermined': tri.get('undetermined'),
        'reason': reason,
        'exit_code': rc,
        'head_sha': head_sha,
        'base_sha': args.base,
        'event': args.event,
        'changed_files_known': changes is not None,
        'changed_files': files,
        'lean_needed': bool(lean_needed) if verdict == 'PASS' else False,
        'log_tail': log[-3000:],
    }
    out_path = os.path.abspath(args.out)
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print('PRE-GATE verdict=%s reason=%s lean_needed=%s' % (verdict, reason, result['lean_needed']))
    if log:
        print(log[-1500:])
    return 0 if verdict == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main())