#!/usr/bin/env python3
"""github_ci_common.py -- small stdlib GitHub API helpers for privileged CI scripts.

No PR code is imported or executed here; callers run on the trusted default branch.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

API = 'https://api.github.com'
MAX_ARTIFACT_BYTES = 262144


def api_request(repo, token, method, path, data=None, timeout=30):
    url = path if path.startswith('http') else API + path
    body = None
    headers = {
        'Accept': 'application/vnd.github+json',
        'X-GitHub-Api-Version': '2022-11-28',
        'User-Agent': 'agent-math-ledger-ci',
        'Authorization': 'Bearer %s' % token,
    }
    if data is not None:
        body = json.dumps(data).encode('utf-8')
        headers['Content-Type'] = 'application/json'
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            if not raw:
                return resp.status, None
            try:
                return resp.status, json.loads(raw.decode('utf-8'))
            except Exception:
                return resp.status, raw.decode('utf-8', 'replace')
    except urllib.error.HTTPError as ex:
        raw = ex.read()
        try:
            parsed = json.loads(raw.decode('utf-8')) if raw else None
        except Exception:
            parsed = raw.decode('utf-8', 'replace')
        return ex.code, parsed


def _pick_pr(candidates, head_sha, base_branch=None):
    picked = []
    for pr in candidates:
        if not isinstance(pr, dict):
            continue
        if pr.get('state') != 'open':
            continue
        if (pr.get('head') or {}).get('sha') != head_sha:
            continue
        if base_branch and (pr.get('base') or {}).get('ref') != base_branch:
            continue
        picked.append(pr)
    if not picked:
        return None
    picked.sort(key=lambda x: x.get('number', 0))
    return picked[0]


def resolve_open_pr(repo, token, head_sha, base_branch=None):
    # Fork head commits often are not reachable through the base repo's
    # commits/{sha}/pulls endpoint; fall back to listing open PRs and matching
    # the head SHA directly.
    status, data = api_request(repo, token, 'GET', '/repos/%s/commits/%s/pulls' % (repo, head_sha))
    if status == 200 and isinstance(data, list):
        pr = _pick_pr(data, head_sha, base_branch)
        if pr:
            return pr
    all_open = []
    for page in range(1, 6):
        status, data = api_request(
            repo, token, 'GET',
            '/repos/%s/pulls?state=open&per_page=100&page=%d' % (repo, page))
        if status != 200 or not isinstance(data, list):
            return None
        all_open.extend(data)
        if len(data) < 100:
            break
    return _pick_pr(all_open, head_sha, base_branch)


def list_pr_files(repo, token, number):
    files = []
    page = 1
    while page <= 10:
        status, data = api_request(
            repo, token, 'GET',
            '/repos/%s/pulls/%d/files?per_page=100&page=%d' % (repo, number, page))
        if status != 200 or not isinstance(data, list):
            return None
        files.extend(data)
        if len(data) < 100:
            break
        page += 1
    return files


def ensure_label(repo, token, number, label):
    status, _ = api_request(repo, token, 'POST', '/repos/%s/issues/%d/labels' % (repo, number),
                            {'labels': [label]})
    if status in (200, 201):
        return True
    # Create the label if it is absent, then retry once.
    api_request(repo, token, 'POST', '/repos/%s/labels' % repo,
                {'name': label, 'color': 'd93f0b',
                 'description': 'needs human registrar review'})
    status, _ = api_request(repo, token, 'POST', '/repos/%s/issues/%d/labels' % (repo, number),
                            {'labels': [label]})
    return status in (200, 201)


def add_comment(repo, token, number, body):
    status, _ = api_request(repo, token, 'POST', '/repos/%s/issues/%d/comments' % (repo, number),
                            {'body': body})
    return status in (200, 201)


def close_pr(repo, token, number):
    status, _ = api_request(repo, token, 'PATCH', '/repos/%s/pulls/%d' % (repo, number),
                            {'state': 'closed'})
    return status == 200


def get_check_runs(repo, token, head_sha):
    status, data = api_request(
        repo, token, 'GET',
        '/repos/%s/commits/%s/check-runs?per_page=100' % (repo, head_sha))
    if status != 200 or not isinstance(data, dict):
        return None
    runs = data.get('check_runs')
    return runs if isinstance(runs, list) else None


def latest_check_runs(runs):
    latest = {}
    for r in runs or []:
        if not isinstance(r, dict):
            continue
        name = r.get('name')
        if not name:
            continue
        prev = latest.get(name)
        if prev is None or (r.get('id') or 0) >= (prev.get('id') or 0):
            latest[name] = r
    return latest


def get_repo_tree(repo, token, tree_sha):
    status, data = api_request(
        repo, token, 'GET',
        '/repos/%s/git/trees/%s?recursive=1' % (repo, tree_sha))
    if status != 200 or not isinstance(data, dict):
        return None, 'tree API returned HTTP %s' % status
    if data.get('truncated'):
        return None, 'tree listing is truncated'
    entries = data.get('tree')
    if not isinstance(entries, list):
        return None, 'tree API returned no entries'
    return {e.get('path'): e for e in entries if isinstance(e, dict)}, ''


def read_json_artifact(path):
    if not os.path.isfile(path):
        return None, 'artifact missing: %s' % path
    try:
        size = os.path.getsize(path)
        if size > MAX_ARTIFACT_BYTES:
            return None, 'artifact too large: %d bytes' % size
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return None, 'artifact JSON is not an object'
        return data, ''
    except Exception as ex:
        return None, 'artifact unreadable: %s' % ex


def sleep_brief(seconds):
    time.sleep(seconds)