#!/usr/bin/env python3
"""pre_gate_close.py -- privileged workflow_run closer for formal form refusals.

Runs on the trusted default branch. Downloads no PR code; only reads the
pre-gate JSON artifact and GitHub API metadata. A PR is closed only when the
artifact is an explicit REFUSED verdict AND every changed file is confined to
submissions/ without deletion/rename. Anything else goes to human-queue.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import github_ci_common as gh


def strict_submission_files(files):
    """Return (ok, reason) for API file entries from pulls/{n}/files."""
    if not files:
        return False, 'no changed files reported by API'
    allowed_status = {'added', 'modified'}
    for f in files:
        name = f.get('filename') or ''
        status = f.get('status')
        if status not in allowed_status:
            return False, 'non-add/modify status %r for %s' % (status, name)
        if f.get('previous_filename') or f.get('rename_from') or f.get('rename_to'):
            return False, 'rename metadata present for %s' % name
        if not name.startswith('submissions/') or name.startswith('submissions/../'):
            return False, 'path outside submissions/: %s' % name
        parts = name.split('/')
        if len(parts) < 3 or any(p in ('', '.', '..') for p in parts):
            return False, 'malformed submission path: %s' % name
    return True, ''


def comment_body(result):
    reason = result.get('reason') or '形式门拒收'
    tail = (result.get('log_tail') or '').strip()
    if len(tail) > 1800:
        tail = tail[-1800:]
    body = [
        '未过形式门：`check_submission.py` 检出以下问题，PR 已自动关闭。',
        '',
        '- 结论：`%s`' % reason,
        '- 修复后可重新开 PR（本次拒收不扣分，留痕在案）。',
    ]
    if tail:
        body.extend(['', '```text', tail, '```'])
    return '\n'.join(body)


def process(repo, token, run_id, head_sha, event, conclusion, artifact_dir):
    if event != 'pull_request':
        print('skip: not a pull_request workflow_run (%s)' % event)
        return 0
    if conclusion == 'cancelled':
        print('skip: workflow run was cancelled (superseded/aborted)')
        return 0
    pr = gh.resolve_open_pr(repo, token, head_sha)
    if not pr:
        print('skip: no open PR for head %s' % head_sha)
        return 0
    number = pr['number']
    files = gh.list_pr_files(repo, token, number)
    if files is None:
        print('human-queue: cannot list PR files for #%d' % number)
        gh.ensure_label(repo, token, number, 'human-queue')
        return 0
    ok, why = strict_submission_files(files)
    if not ok:
        print('human-queue: %s' % why)
        gh.ensure_label(repo, token, number, 'human-queue')
        return 0

    artifact_path = os.path.join(artifact_dir, 'pre-gate-result.json')
    result, err = gh.read_json_artifact(artifact_path)
    if err:
        print('human-queue: %s' % err)
        gh.ensure_label(repo, token, number, 'human-queue')
        gh.add_comment(repo, token, number,
                       '形式门运行异常（结论缺失：%s），已转 `human-queue` 人审，不自动关闭。' % err)
        return 0
    if result.get('head_sha') and result.get('head_sha') != head_sha:
        print('human-queue: artifact head_sha mismatch')
        gh.ensure_label(repo, token, number, 'human-queue')
        return 0
    verdict = result.get('verdict')
    if verdict == 'REFUSED' and conclusion == 'failure':
        body = comment_body(result)
        commented = gh.add_comment(repo, token, number, body)
        closed = gh.close_pr(repo, token, number)
        print('closed #%d: comment=%s close=%s' % (number, commented, closed))
        return 0
    if verdict == 'HUMAN_QUEUE' or verdict == 'ERROR' or conclusion != 'success':
        if verdict == 'PASS' and conclusion == 'failure':
            # Pre-gate itself passed; a later expensive job failed. That is a
            # substantive gate outcome, not a form-refusal closer matter.
            print('no action: pre-gate PASS; workflow conclusion failure belongs to substantive lane')
            return 0
        print('human-queue: verdict=%s conclusion=%s' % (verdict, conclusion))
        gh.ensure_label(repo, token, number, 'human-queue')
        if verdict == 'HUMAN_QUEUE' or verdict == 'ERROR':
            gh.add_comment(repo, token, number,
                           '形式门未给出明确拒收结论（`%s`，%s），已转 `human-queue` 人审，不自动关闭。'
                           % (verdict, result.get('reason') or conclusion))
        return 0
    print('no action: verdict=%s conclusion=%s' % (verdict, conclusion))
    return 0


def selftest():
    ok, _ = strict_submission_files([
        {'filename': 'submissions/ROW-2026-0304/method-x/METHOD.md', 'status': 'added'},
        {'filename': 'submissions/ROW-2026-0304/method-x/judge.json', 'status': 'modified'},
    ])
    assert ok
    bad_cases = [
        [{'filename': 'tools/method_gate.py', 'status': 'modified'}],
        [{'filename': 'submissions/ROW-2026-0304/method-x/METHOD.md', 'status': 'removed'}],
        [{'filename': 'submissions/ROW-2026-0304/method-x/METHOD.md', 'status': 'added',
          'previous_filename': 'submissions/old.md'}],
        [],
    ]
    for case in bad_cases:
        assert not strict_submission_files(case)[0]
    print('SELFTEST OK')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', default=os.environ.get('REPO', ''))
    ap.add_argument('--run-id', default=os.environ.get('RUN_ID', ''))
    ap.add_argument('--head-sha', default=os.environ.get('HEAD_SHA', ''))
    ap.add_argument('--event', default=os.environ.get('EVENT', ''))
    ap.add_argument('--conclusion', default=os.environ.get('CONCLUSION', ''))
    ap.add_argument('--artifact-dir', default='artifact')
    ap.add_argument('--selftest', action='store_true')
    args = ap.parse_args()
    if args.selftest:
        selftest()
        return 0
    token = os.environ.get('GH_TOKEN', '')
    if not token or not args.repo or not args.head_sha:
        print('missing token/repo/head_sha')
        return 2
    return process(args.repo, token, args.run_id, args.head_sha,
                   args.event, args.conclusion, args.artifact_dir)


if __name__ == '__main__':
    sys.exit(main())