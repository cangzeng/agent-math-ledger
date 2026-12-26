#!/usr/bin/env python3
"""direct_push_whitelist_check.py -- post-hoc audit for pushes to main.

This is an ATTESTATION checker, not a pre-push gate.  GitHub branch
protection cannot enforce path-level allowlists; a push can land first.  This
checker classifies every first-parent commit between --base and --head:

* PR-integrated commits (merge commits or GitHub squash commits) are skipped.
* Direct commits must match one closed lane in data/direct-push-allowlist.json.
* T2 data-lane commits must also pass tools/t2_data_submission_check.py.
* Anything else is a violation: the report carries the offending commits and
  a revert command; the operational remedy is revert plus an incident receipt.

Usage:
  python3 tools/direct_push_whitelist_check.py --root . --base <sha> --head <sha>
  python3 tools/direct_push_whitelist_check.py --selftest
"""
import argparse
import fnmatch
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ALLOWLIST_REL = os.path.join('data', 'direct-push-allowlist.json')
ALLOWLIST_SCHEMA = 'aml-direct-push-allowlist/v1'
AUDIT_SCHEMA = 'aml-direct-push-audit/v1'
ALLOWED_KINDS = ('t2_data', 'bot_derived')
ZERO_SHA = '0' * 40


class CheckError(Exception):
    pass


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def _run_git(args, root, env=None):
    proc = subprocess.run(
        ['git'] + list(args),
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
    )
    return proc.returncode, proc.stdout, proc.stderr


def _git_ok(args, root):
    code, out, err = _run_git(args, root)
    if code != 0:
        raise CheckError('git %s failed: %s' % (' '.join(args), err.decode('utf-8', 'replace').strip()))
    return out.decode('utf-8', 'replace').strip()


def _glob_to_regex(pattern):
    """Translate an allowlist glob; ** crosses path segments, * does not."""
    out = []
    i = 0
    while i < len(pattern):
        ch = pattern[i]
        if ch == '*':
            if i + 1 < len(pattern) and pattern[i + 1] == '*':
                out.append('.*')
                i += 2
                while i < len(pattern) and pattern[i] == '/':
                    out.append('/?')
                    i += 1
                continue
            out.append('[^/]*')
        elif ch == '?':
            out.append('[^/]')
        else:
            out.append(re.escape(ch))
        i += 1
    return '^' + ''.join(out) + '$'


def _path_matches(path, globs):
    norm = path.replace('\\', '/').lstrip('./')
    return any(re.match(_glob_to_regex(g), norm) for g in globs)


def load_allowlist(root):
    path = os.path.join(root, ALLOWLIST_REL)
    if not os.path.isfile(path):
        raise CheckError('allowlist missing: %s' % ALLOWLIST_REL)
    with open(path, encoding='utf-8') as fh:
        doc = json.load(fh)
    if not isinstance(doc, dict) or doc.get('schema') != ALLOWLIST_SCHEMA:
        raise CheckError('allowlist schema must be %s' % ALLOWLIST_SCHEMA)
    lanes = doc.get('lanes')
    if not isinstance(lanes, list) or not lanes:
        raise CheckError('allowlist lanes must be a non-empty array')
    seen = set()
    for lane in lanes:
        if not isinstance(lane, dict):
            raise CheckError('allowlist lane must be an object')
        lane_id = lane.get('lane_id')
        kind = lane.get('kind')
        if not isinstance(lane_id, str) or not lane_id or lane_id in seen:
            raise CheckError('allowlist lane_id missing or duplicated: %r' % (lane_id,))
        seen.add(lane_id)
        if kind not in ALLOWED_KINDS:
            raise CheckError('allowlist lane %s has unknown kind %r' % (lane_id, kind))
        globs = lane.get('allowed_globs')
        if not isinstance(globs, list) or not globs or not all(isinstance(g, str) and g for g in globs):
            raise CheckError('allowlist lane %s needs non-empty allowed_globs' % lane_id)
        try:
            re.compile(lane.get('commit_subject_regex', ''))
        except re.error as ex:
            raise CheckError('allowlist lane %s has bad commit_subject_regex: %s' % (lane_id, ex))
        if not lane.get('commit_subject_regex'):
            raise CheckError('allowlist lane %s needs commit_subject_regex' % lane_id)
        if kind == 'bot_derived':
            for field in ('actor_name', 'actor_email'):
                if not isinstance(lane.get(field), str) or not lane.get(field):
                    raise CheckError('bot_derived lane %s needs %s' % (lane_id, field))
        elif kind == 't2_data':
            names = lane.get('author_names')
            if not isinstance(names, list) or not names:
                raise CheckError('t2_data lane %s needs author_names' % lane_id)
            val = lane.get('validation')
            if not isinstance(val, dict) or not val.get('checker') or not val.get('manifest_name'):
                raise CheckError('t2_data lane %s needs validation.checker and validation.manifest_name' % lane_id)
            if not os.path.isfile(os.path.join(root, val['checker'])):
                raise CheckError('t2_data checker missing: %s' % val['checker'])
    return doc


def _commit_meta(root, sha):
    fmt = '%H%x00%P%x00%an%x00%ae%x00%cn%x00%ce%x00%s'
    code, out, err = _run_git(['show', '-s', '--format=' + fmt, sha], root)
    if code != 0:
        raise CheckError('cannot read commit %s: %s' % (sha, err.decode('utf-8', 'replace')))
    parts = out.decode('utf-8', 'replace').rstrip('\n').split('\x00')
    if len(parts) != 7:
        raise CheckError('unexpected git show output for %s' % sha)
    return {
        'commit': parts[0],
        'parents': parts[1].split() if parts[1] else [],
        'author_name': parts[2],
        'author_email': parts[3],
        'committer_name': parts[4],
        'committer_email': parts[5],
        'subject': parts[6],
    }


def _changed_paths(root, sha):
    code, out, err = _run_git(['diff-tree', '--no-commit-id', '--name-only', '-r', '-z', '--root', sha], root)
    if code != 0:
        raise CheckError('cannot list paths for %s: %s' % (sha, err.decode('utf-8', 'replace')))
    raw = out.decode('utf-8', 'replace')
    return [p for p in raw.split('\x00') if p]


def _is_pr_integrated(meta):
    if len(meta['parents']) >= 2 and meta['subject'].startswith('Merge pull request #'):
        return True
    if re.search(r'\(#\d+\)$', meta['subject']) and \
            meta['committer_name'] == 'GitHub' and meta['committer_email'] == 'noreply@github.com':
        return True
    return False


def _check_t2_commit(root, lane, meta, paths):
    reasons = []
    norm_paths = [p.replace('\\', '/') for p in paths]
    if meta['author_name'] not in lane.get('author_names', []):
        reasons.append('author %r not in t2_data author_names' % meta['author_name'])
    if not re.search(lane['commit_subject_regex'], meta['subject']):
        reasons.append('subject does not match t2_data commit_subject_regex')
    val = lane['validation']
    sub_root = val.get('submission_root', 'submissions/t2').replace('\\', '/').strip('/')
    manifest_name = val['manifest_name']
    checker = os.path.join(root, val['checker'])
    required_state = val.get('required_state', 'DATA_SUBMISSION_WELL_FORMED')
    touched_manifests = set()
    for rel in norm_paths:
        if not _path_matches(rel, lane['allowed_globs']):
            reasons.append('path outside allowed_globs: %s' % rel)
            continue
        parts = rel.split('/')
        # Walk up from the file until a manifest.json exists at the current tree.
        for cut in range(len(parts), 0, -1):
            candidate = '/'.join(parts[:cut])
            if candidate == sub_root:
                break
            mpath = '/'.join(parts[:cut - 1] + [manifest_name]) if cut >= 1 else manifest_name
            if os.path.isfile(os.path.join(root, mpath)):
                touched_manifests.add(mpath)
                break
        else:
            reasons.append('no enclosing manifest for %s' % rel)
    if not touched_manifests and not reasons:
        reasons.append('t2_data commit touches no valid submission manifest')
    for mpath in sorted(touched_manifests):
        try:
            with open(os.path.join(root, mpath), encoding='utf-8') as fh:
                manifest = json.load(fh)
            card_id = manifest.get('card_id')
            if not isinstance(card_id, str) or not card_id:
                reasons.append('%s has no string card_id' % mpath)
                continue
            proc = subprocess.run(
                [sys.executable, checker, '--root', root, '--card', card_id,
                 '--manifest', mpath, '--json'],
                cwd=root, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            judge = json.loads(proc.stdout.decode('utf-8', 'replace'))
            if proc.returncode != 0 or judge.get('state') != required_state:
                reasons.append('%s failed shape checker: state=%s failed_check=%s detail=%s' % (
                    mpath, judge.get('state'), judge.get('failed_check'), judge.get('detail')))
        except Exception as ex:
            reasons.append('%s shape check error: %s' % (mpath, ex))
    return reasons


def _check_bot_commit(root, lane, meta, paths):
    reasons = []
    for field in ('actor_name', 'actor_email'):
        expected = lane[field]
        for actual_field in (field.replace('actor_', 'author_'), field.replace('actor_', 'committer_')):
            if meta[actual_field] != expected:
                reasons.append('%s=%r != %r' % (actual_field, meta[actual_field], expected))
    if not re.search(lane['commit_subject_regex'], meta['subject']):
        reasons.append('subject does not match bot_derived commit_subject_regex')
    for rel in [p.replace('\\', '/') for p in paths]:
        if not _path_matches(rel, lane['allowed_globs']):
            reasons.append('path outside allowed_globs: %s' % rel)
    if not paths:
        reasons.append('bot_derived commit has no changed paths')
    return reasons


def _lane_check(root, lane, meta, paths):
    if lane['kind'] == 't2_data':
        return _check_t2_commit(root, lane, meta, paths)
    return _check_bot_commit(root, lane, meta, paths)


def audit(root, base, head):
    root = os.path.abspath(root)
    allowlist = load_allowlist(root)
    report = {
        'schema': AUDIT_SCHEMA,
        'status': 'PASS',
        'base': base,
        'head': head,
        'semantics': 'post-hoc attestation only; violation remedy = revert plus incident receipt',
        'first_parent_commits': 0,
        'audited_direct_commits': 0,
        'pr_integrated_commits': 0,
        'violations': [],
        'revert_command': None,
    }
    if not base or base == ZERO_SHA:
        report['skipped'] = 'no prior main tip (first push); nothing was audited'
        return report
    if not head:
        raise CheckError('--head is required')
    code, _, _ = _run_git(['merge-base', '--is-ancestor', base, head], root)
    if code != 0:
        report['status'] = 'VIOLATION'
        report['violations'].append({
            'commit': head,
            'subject': '',
            'reason': 'base is not an ancestor of head (force-push or unknown base)',
            'paths': [],
        })
        return report
    commits = _git_ok(['rev-list', '--first-parent', '--reverse', '%s..%s' % (base, head)], root)
    commit_list = [c for c in commits.splitlines() if c.strip()]
    report['first_parent_commits'] = len(commit_list)
    for sha in commit_list:
        meta = _commit_meta(root, sha)
        paths = _changed_paths(root, sha)
        if _is_pr_integrated(meta):
            report['pr_integrated_commits'] += 1
            continue
        report['audited_direct_commits'] += 1
        matched = None
        reasons_by_lane = []
        for lane in allowlist['lanes']:
            reasons = _lane_check(root, lane, meta, paths)
            if not reasons:
                matched = lane['lane_id']
                break
            reasons_by_lane.append({'lane_id': lane['lane_id'], 'reasons': reasons})
        if matched is None:
            report['violations'].append({
                'commit': sha,
                'subject': meta['subject'],
                'author': '%s <%s>' % (meta['author_name'], meta['author_email']),
                'committer': '%s <%s>' % (meta['committer_name'], meta['committer_email']),
                'paths': paths,
                'reason': 'no allowlist lane accepted this direct commit',
                'lane_checks': reasons_by_lane,
            })
    if report['violations']:
        report['status'] = 'VIOLATION'
        bad = [v['commit'] for v in report['violations']]
        report['revert_command'] = 'git revert --no-edit ' + ' '.join(reversed(bad))
    return report


def _write_report(report, path):
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
        fh.write('\n')


def selftest():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    t2_checker = os.path.join(script_dir, 't2_data_submission_check.py')
    if not os.path.isfile(t2_checker):
        raise CheckError('selftest cannot find sibling t2_data_submission_check.py')
    checks = 0

    def make_repo(base_dir, with_valid_t2=True):
        root = os.path.join(base_dir, 'repo')
        os.makedirs(os.path.join(root, 'tools'))
        os.makedirs(os.path.join(root, 'data'))
        os.makedirs(os.path.join(root, 'docs'))
        shutil.copyfile(t2_checker, os.path.join(root, 'tools', 't2_data_submission_check.py'))
        actions = {
            'schema': 'aml-t2-actions/v1',
            'actions': [{
                'action_id': 'T2-ACT-ROW-2026-9001-O1',
                'card_id': 'ROW-2026-9001/O1',
                'lane': 'data_artifact',
            }],
        }
        with open(os.path.join(root, 'data', 't2-actions.json'), 'w', encoding='utf-8') as fh:
            json.dump(actions, fh, ensure_ascii=False, indent=2)
        allowlist = {
            'schema': ALLOWLIST_SCHEMA,
            'lanes': [
                {
                    'lane_id': 't2-data-content',
                    'kind': 't2_data',
                    'author_names': ['cangzeng'],
                    'commit_subject_regex': '^T2-ACT-[A-Za-z0-9._-]+:',
                    'allowed_globs': ['submissions/t2/**'],
                    'validation': {
                        'submission_root': 'submissions/t2',
                        'manifest_name': 'manifest.json',
                        'checker': 'tools/t2_data_submission_check.py',
                        'required_state': 'DATA_SUBMISSION_WELL_FORMED',
                    },
                },
                {
                    'lane_id': 'machine-derived-example',
                    'kind': 'bot_derived',
                    'actor_name': 'github-actions[bot]',
                    'actor_email': '41898282+github-actions[bot]@users.noreply.github.com',
                    'commit_subject_regex': '^derived: rebuild fixture$',
                    'allowed_globs': ['data/derived.json'],
                },
            ],
        }
        with open(os.path.join(root, ALLOWLIST_REL), 'w', encoding='utf-8') as fh:
            json.dump(allowlist, fh, ensure_ascii=False, indent=2)
        with open(os.path.join(root, 'docs', 'seed.md'), 'w', encoding='utf-8') as fh:
            fh.write('seed\n')
        _git_ok(['init', '-q'], root)
        _git_ok(['config', 'core.autocrlf', 'false'], root)
        _git_ok(['add', '.'], root)
        _git_ok(['-c', 'user.name=cangzeng', '-c', 'user.email=cangzeng@example.invalid',
                 'commit', '-q', '-m', 'seed'], root)
        base = _git_ok(['rev-parse', 'HEAD'], root)
        if with_valid_t2:
            t2dir = os.path.join(root, 'submissions', 't2', 'ROW-2026-9001', 'O1')
            os.makedirs(t2dir)
            evidence = b'{"ok": true}\n'
            with open(os.path.join(t2dir, 'evidence.txt'), 'wb') as fh:
                fh.write(evidence)
            manifest = {
                'schema': 'aml-t2-data-submission/v1',
                'action_id': 'T2-ACT-ROW-2026-9001-O1',
                'card_id': 'ROW-2026-9001/O1',
                'author': {'github_account': 'fixture'},
                'summary': 'fixture submission for checker selftest',
                'provenance': {
                    'source_url': 'https://example.invalid/evidence.txt',
                    'retrieved_at': '2026-12-26',
                },
                'files': [{'path': 'evidence.txt', 'sha256': sha256_bytes(evidence)}],
                'limitations': ['fixture only'],
            }
            with open(os.path.join(t2dir, 'manifest.json'), 'w', encoding='utf-8') as fh:
                json.dump(manifest, fh, ensure_ascii=False, indent=2)
            _git_ok(['add', '.'], root)
            _git_ok(['-c', 'user.name=cangzeng', '-c', 'user.email=cangzeng@example.invalid',
                     'commit', '-q', '-m', 'T2-ACT-ROW-2026-9001-O1: fixture'], root)
        return root, base

    def git_commit(root, message, name='cangzeng', email='cangzeng@example.invalid'):
        _git_ok(['add', '-A'], root)
        _git_ok(['-c', 'user.name=' + name, '-c', 'user.email=' + email,
                 'commit', '-q', '-m', message], root)
        return _git_ok(['rev-parse', 'HEAD'], root)

    def write(root, rel, text):
        full = os.path.join(root, rel.replace('/', os.sep))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, 'a', encoding='utf-8') as fh:
            fh.write(text)

    tmp = tempfile.mkdtemp(prefix='direct-push-selftest-')
    try:
        # 1. Valid T2 data-lane commit passes.
        r, base = make_repo(os.path.join(tmp, 't2ok'))
        rep = audit(r, base, _git_ok(['rev-parse', 'HEAD'], r))
        assert rep['status'] == 'PASS', rep
        checks += 1

        # 2. Valid bot derived commit passes.
        r, base = make_repo(os.path.join(tmp, 'botok'), with_valid_t2=False)
        write(r, 'data/derived.json', '{"x":1}\n')
        head = git_commit(r, 'derived: rebuild fixture', 'github-actions[bot]',
                          '41898282+github-actions[bot]@users.noreply.github.com')
        rep = audit(r, base, head)
        assert rep['status'] == 'PASS', rep
        checks += 1

        # 3. Arbitrary direct commit fails and carries revert command.
        r, base = make_repo(os.path.join(tmp, 'badpath'), with_valid_t2=False)
        write(r, 'tools/foo.py', 'print(1)\n')
        head = git_commit(r, 'feat: direct edit outside lanes')
        rep = audit(r, base, head)
        assert rep['status'] == 'VIOLATION' and head in rep['revert_command'], rep
        checks += 1

        # 4. Bot commit touching a path outside its lane fails.
        r, base = make_repo(os.path.join(tmp, 'botbad'), with_valid_t2=False)
        write(r, 'docs/OTHER.md', 'nope\n')
        head = git_commit(r, 'derived: rebuild fixture', 'github-actions[bot]',
                          '41898282+github-actions[bot]@users.noreply.github.com')
        rep = audit(r, base, head)
        assert rep['status'] == 'VIOLATION', rep
        checks += 1

        # 5. GitHub squash PR commit is skipped.
        r, base = make_repo(os.path.join(tmp, 'prsquash'), with_valid_t2=False)
        write(r, 'docs/anything.md', 'pr\n')
        head = git_commit(r, 'docs: anything (#123)', 'GitHub', 'noreply@github.com')
        rep = audit(r, base, head)
        assert rep['status'] == 'PASS' and rep['pr_integrated_commits'] == 1, rep
        checks += 1

        # 6. T2 lane with broken manifest shape fails.
        r, base = make_repo(os.path.join(tmp, 't2bad'), with_valid_t2=False)
        t2dir = os.path.join(r, 'submissions', 't2', 'ROW-2026-9001', 'O1')
        os.makedirs(t2dir)
        with open(os.path.join(t2dir, 'manifest.json'), 'w', encoding='utf-8') as fh:
            json.dump({'schema': 'wrong', 'card_id': 'ROW-2026-9001/O1'}, fh)
        _git_ok(['add', '-A'], r)
        _git_ok(['-c', 'user.name=cangzeng', '-c', 'user.email=cangzeng@example.invalid',
                 'commit', '-q', '-m', 'T2-ACT-ROW-2026-9001-O1: bad shape'], r)
        head = _git_ok(['rev-parse', 'HEAD'], r)
        rep = audit(r, base, head)
        assert rep['status'] == 'VIOLATION', rep
        checks += 1

        # 7. Valid T2 evidence-only update also passes shape check.
        r, base = make_repo(os.path.join(tmp, 't2evidence'))
        write(r, 'submissions/t2/ROW-2026-9001/O1/evidence.txt', 'updated\n')
        # Original manifest hash no longer matches; shape checker must reject it.
        head = git_commit(r, 'T2-ACT-ROW-2026-9001-O1: update evidence')
        rep = audit(r, base, head)
        assert rep['status'] == 'VIOLATION', rep
        checks += 1

        # 8. Actual repository allowlist is structurally valid.
        actual_root = os.path.dirname(script_dir)
        load_allowlist(actual_root)
        checks += 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print('DIRECT-PUSH-WHITELIST-SELFTEST OK (%d checks)' % checks)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description='post-hoc direct-push allowlist audit')
    ap.add_argument('--root', default='.')
    ap.add_argument('--base')
    ap.add_argument('--head')
    ap.add_argument('--report')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--selftest', action='store_true')
    args = ap.parse_args(argv)
    if args.selftest:
        try:
            return selftest()
        except Exception as ex:
            print('DIRECT-PUSH-WHITELIST-SELFTEST FAILED: %s' % ex)
            return 1
    if not args.base or not args.head:
        ap.error('--base and --head are required unless --selftest is used')
    try:
        report = audit(args.root, args.base, args.head)
    except CheckError as ex:
        print('DIRECT-PUSH-AUDIT ERROR: %s' % ex, file=sys.stderr)
        return 2
    if args.report:
        _write_report(report, args.report)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print('DIRECT-PUSH-AUDIT %s base=%s head=%s first_parent=%d direct=%d pr=%d violations=%d'
              % (report['status'], report['base'], report['head'],
                 report['first_parent_commits'], report['audited_direct_commits'],
                 report['pr_integrated_commits'], len(report['violations'])))
        for v in report['violations']:
            print('VIOLATION %s %s' % (v['commit'], v['reason']))
        if report.get('revert_command'):
            print('REVERT_REQUIRED: %s' % report['revert_command'])
    return 0 if report['status'] == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main())