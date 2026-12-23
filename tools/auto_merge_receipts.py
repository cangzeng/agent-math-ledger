#!/usr/bin/env python3
"""auto_merge_receipts.py -- privileged read-only auto-merger for method receipts.

Triggered by workflow_run after the secretless method-gate workflow. Runs on
the trusted default branch; never checks out or executes PR code. Re-verifies
the PR file list, head tree modes, and required check-runs through the GitHub
API before squash-merging with a fine-grained token.

The merge itself uses GraphQL mergePullRequest with expectedHeadOid. The REST
PUT /pulls/{n}/merge endpoint returns HTTP 403 for fork PRs with a fine-grained
PAT scoped to the base repository (and with GITHUB_TOKEN), even when
contents=write is accepted; GraphQL mergePullRequest succeeds with the same
token and retains the head-SHA guard.
"""
import argparse
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import github_ci_common as gh

ALLOWED_RE = re.compile(
    r'^submissions/(?:ROW-\d{4}-\d{4}|EXT-FC-\d{4})/method-[A-Za-z0-9][A-Za-z0-9._-]*/[A-Za-z0-9._-]+$')
REQUIRED_CHECKS = ('structure', 'pre-gate', 'method-gate')
FAIL_CONCLUSIONS = {'failure', 'cancelled', 'timed_out', 'action_required', 'startup_failure'}

MERGE_MUTATION = """
mutation($input: MergePullRequestInput!) {
  mergePullRequest(input: $input) {
    pullRequest { merged mergedAt url }
  }
}
"""


def parse_merge_result(data):
    if not isinstance(data, dict):
        return False, 'GraphQL returned a non-object response'
    errors = data.get('errors')
    if isinstance(errors, list) and errors:
        msgs = [str(e.get('message', e)) if isinstance(e, dict) else str(e) for e in errors]
        return False, '; '.join(msgs)
    merged = (((data.get('data') or {}).get('mergePullRequest') or {})
              .get('pullRequest') or {})
    if merged.get('merged') is True:
        return True, ''
    return False, 'GraphQL merge did not confirm merged=true'


def merge_pr(repo, token, number, node_id, head_sha, commit_title, commit_message):
    if not node_id:
        return False, 'PR node_id missing'
    variables = {'input': {
        'pullRequestId': node_id,
        'mergeMethod': 'SQUASH',
        'commitHeadline': commit_title,
        'commitBody': commit_message,
        'expectedHeadOid': head_sha,
    }}
    status, data = gh.api_request(
        repo, token, 'POST', 'https://api.github.com/graphql',
        {'query': MERGE_MUTATION, 'variables': variables})
    if status != 200:
        msg = data.get('message') if isinstance(data, dict) else str(data)
        return False, 'HTTP %s: %s' % (status, msg)
    return parse_merge_result(data)


def validate_api_files(files):
    if not files:
        return False, 'API returned no PR files', []
    paths = []
    for f in files:
        name = f.get('filename') or ''
        status = f.get('status')
        if status != 'added':
            return False, 'disallowed PR file status %r for %s (only new method-* directories)' % (status, name), []
        if f.get('previous_filename') or f.get('rename_from') or f.get('rename_to'):
            return False, 'rename metadata present for %s' % name, []
        if not ALLOWED_RE.match(name):
            return False, 'path outside method-receipt whitelist: %s' % name, []
        paths.append(name)
    return True, '', paths


def validate_artifact_paths(artifact):
    if artifact.get('schema') != 'aml-method-gate/v1':
        return False, 'unexpected artifact schema', []
    if artifact.get('verdict') != 'PASS':
        return False, 'artifact verdict is %r' % artifact.get('verdict'), []
    paths = artifact.get('changed_files')
    if not isinstance(paths, list) or not paths:
        return False, 'artifact changed_files missing', []
    for p in paths:
        if not isinstance(p, str) or not ALLOWED_RE.match(p):
            return False, 'artifact path outside whitelist: %r' % (p,), []
    return True, '', paths


def validate_tree(entries, paths):
    for p in paths:
        e = entries.get(p)
        if not e:
            return False, 'path missing from head tree: %s' % p
        if e.get('type') != 'blob' or e.get('mode') != '100644':
            return False, 'path mode/type not 100644 blob: %s (%s/%s)' % (
                p, e.get('mode'), e.get('type'))
    return True, ''


def wait_for_required_checks(repo, token, head_sha, wait_seconds=600, interval=15):
    deadline = time.time() + wait_seconds
    while True:
        runs = gh.get_check_runs(repo, token, head_sha)
        if runs is None:
            if time.time() >= deadline:
                return False, 'cannot read check-runs for head %s' % head_sha
            time.sleep(interval)
            continue
        latest = gh.latest_check_runs(runs)
        for name, run in latest.items():
            if run.get('status') == 'completed' and run.get('conclusion') in FAIL_CONCLUSIONS:
                return False, 'check %s concluded %s' % (name, run.get('conclusion'))
        pending = []
        for name in REQUIRED_CHECKS:
            run = latest.get(name)
            if not run or run.get('status') != 'completed':
                pending.append(name)
            elif run.get('conclusion') != 'success':
                return False, 'required check %s concluded %s' % (name, run.get('conclusion'))
        if not pending:
            return True, ''
        if time.time() >= deadline:
            return False, 'required checks not complete: %s' % ', '.join(pending)
        time.sleep(interval)


def comment_and_label(repo, token, number, body):
    gh.add_comment(repo, token, number, body)
    gh.ensure_label(repo, token, number, 'human-queue')


def selftest():
    good = {'filename': 'submissions/ROW-2026-0304/method-x/judge.json', 'status': 'added'}
    ok, _r, paths = validate_api_files([good])
    assert ok and paths == [good['filename']]
    for bad in (
        [{'filename': 'rows/ROW-2026-0001.json', 'status': 'modified'}],
        [{'filename': good['filename'], 'status': 'modified'}],
        [{'filename': good['filename'], 'status': 'removed'}],
        [{'filename': good['filename'], 'status': 'added', 'previous_filename': 'x'}],
        [],
    ):
        assert not validate_api_files(bad)[0]
    art = {
        'schema': 'aml-method-gate/v1', 'verdict': 'PASS',
        'changed_files': [good['filename']],
    }
    ok, _r, paths = validate_artifact_paths(art)
    assert ok and paths == [good['filename']]
    assert not validate_artifact_paths(dict(art, verdict='REFUSED'))[0]
    assert not validate_artifact_paths(dict(art, schema='other'))[0]
    assert not validate_artifact_paths(dict(art, changed_files=['tools/x.py']))[0]
    entries = {good['filename']: {'mode': '100644', 'type': 'blob'}}
    assert validate_tree(entries, [good['filename']])[0]
    entries[good['filename']] = {'mode': '120000', 'type': 'blob'}
    assert not validate_tree(entries, [good['filename']])[0]
    entries[good['filename']] = {'mode': '160000', 'type': 'commit'}
    assert not validate_tree(entries, [good['filename']])[0]
    assert parse_merge_result(
        {'data': {'mergePullRequest': {'pullRequest': {'merged': True}}}})[0]
    assert not parse_merge_result(
        {'data': {'mergePullRequest': {'pullRequest': {'merged': False}}}})[0]
    assert not parse_merge_result(
        {'errors': [{'message': 'Head branch was modified'}]})[0]
    assert not parse_merge_result(None)[0]
    print('SELFTEST OK')


def process(repo, token, run_id, head_sha, conclusion, event, artifact_dir):
    if event != 'pull_request':
        print('skip: not pull_request event (%s)' % event)
        return 0
    if conclusion == 'cancelled':
        print('skip: workflow run was cancelled (superseded/aborted)')
        return 0
    pr = gh.resolve_open_pr(repo, token, head_sha)
    if not pr:
        print('skip: no open PR at head %s' % head_sha)
        return 0
    number = pr['number']

    artifact_path = os.path.join(artifact_dir, 'method-gate-result.json')
    artifact, art_err = gh.read_json_artifact(artifact_path)

    if conclusion != 'success' or art_err or not artifact:
        detail = art_err or ('workflow conclusion=%s' % conclusion)
        if artifact:
            msgs = artifact.get('messages') or []
            detail += '; verdict=%s' % artifact.get('verdict')
            if msgs:
                detail += '; ' + '; '.join(str(x) for x in msgs[:5])
        comment_and_label(repo, token, number,
                          '自动收单未通过，未合并，已转 `human-queue` 人审。\n\n- 原因：%s' % detail)
        print('human-queue: %s' % detail)
        return 0

    if artifact.get('head_sha') and artifact.get('head_sha') != head_sha:
        comment_and_label(repo, token, number,
                          '自动收单未通过：机器门 artifact 的 head_sha 与工作流不一致，已转 `human-queue`。')
        print('human-queue: artifact head_sha mismatch')
        return 0

    ok, why, art_paths = validate_artifact_paths(artifact)
    if not ok:
        comment_and_label(repo, token, number,
                          '自动收单未通过：%s，已转 `human-queue`。' % why)
        print('human-queue: %s' % why)
        return 0

    files = gh.list_pr_files(repo, token, number)
    if files is None:
        comment_and_label(repo, token, number,
                          '自动收单未通过：无法读取 PR 文件清单，已转 `human-queue`。')
        return 0
    ok, why, api_paths = validate_api_files(files)
    if not ok:
        comment_and_label(repo, token, number,
                          '自动收单未通过：%s，已转 `human-queue` 人审。' % why)
        print('human-queue: %s' % why)
        return 0
    if set(api_paths) != set(art_paths):
        comment_and_label(repo, token, number,
                          '自动收单未通过：PR 文件清单与机器门 artifact 不一致，已转 `human-queue`。')
        print('human-queue: file list mismatch')
        return 0

    tree, tree_err = gh.get_repo_tree(repo, token, head_sha)
    if tree_err:
        comment_and_label(repo, token, number,
                          '自动收单未通过：%s，已转 `human-queue`。' % tree_err)
        return 0
    ok, why = validate_tree(tree, api_paths)
    if not ok:
        comment_and_label(repo, token, number,
                          '自动收单未通过：%s，已转 `human-queue`。' % why)
        print('human-queue: %s' % why)
        return 0

    ok, why = wait_for_required_checks(repo, token, head_sha)
    if not ok:
        comment_and_label(repo, token, number,
                          '自动收单未通过：必需检查未全绿（%s），未合并，已转 `human-queue`。' % why)
        print('human-queue: %s' % why)
        return 0

    rels = sorted({('/'.join(p.split('/')[1:3])) for p in api_paths})
    hashes = {}
    for s in artifact.get('submissions') or []:
        if isinstance(s, dict) and s.get('rel') and s.get('stdout_sha256'):
            hashes[s['rel']] = s['stdout_sha256']
    info_lines = []
    for rel in rels:
        h = hashes.get(rel, '?')
        info_lines.append('- `%s` 复跑 `stdout_sha256=%s`' % (rel, h))

    status, pr_now = gh.api_request(repo, token, 'GET', '/repos/%s/pulls/%d' % (repo, number))
    if (status != 200 or not isinstance(pr_now, dict) or pr_now.get('state') != 'open'
            or (pr_now.get('head') or {}).get('sha') != head_sha):
        print('skip: PR state or head changed before merge')
        return 0
    commit_title = '%s (#%d)' % (pr.get('title') or 'method receipt', number)
    commit_message = ('自动收单：三门全绿，登记官零接触。\n\n' + '\n'.join(info_lines) +
                      '\n\n路径白名单、tree mode、structure/pre-gate/method-gate 均已复验。')
    ok, why = merge_pr(repo, token, number, pr.get('node_id'), head_sha,
                       commit_title, commit_message)
    if not ok:
        comment_and_label(repo, token, number,
                          '自动收单合并接口失败（%s），未合并，已转 `human-queue`。' % why)
        print('merge failed %s' % why)
        return 1
    gh.add_comment(repo, token, number,
                   '自动收单：三门全绿，登记官零接触。\n\n' + '\n'.join(info_lines))
    print('merged #%d rels=%s' % (number, ','.join(rels)))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', default=os.environ.get('REPO', ''))
    ap.add_argument('--run-id', default=os.environ.get('RUN_ID', ''))
    ap.add_argument('--head-sha', default=os.environ.get('HEAD_SHA', ''))
    ap.add_argument('--conclusion', default=os.environ.get('CONCLUSION', ''))
    ap.add_argument('--event', default=os.environ.get('EVENT', ''))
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
                   args.conclusion, args.event, args.artifact_dir)


if __name__ == '__main__':
    sys.exit(main())