#!/usr/bin/env python3
"""iteration_snapshot.py — make the iteration table a machine instrument, not prose.

`data/iteration-registry.json` holds the SPEC (what is counted, how, and which
culture claims carry a link) plus an append-only `history` of snapshots. This
tool recomputes every dimension from the repository and appends one block; it
never edits an old block, because a trend that overwrites itself cannot show a
slow start.

Counting rules (the same two the guardedness registry lives by):
  - output  every number is either len() of real files or a git tree listing
            at a recorded base_sha. No number without a source.
  - culture every entry must carry a resolvable link. Culture is counted by
            citations, never by recollection: eight linked beats fifteen
            remembered.

    python tools/iteration_snapshot.py [--root .] [--write] [--verify-links]

Without --write it prints the weekly delta line and touches nothing.
"""
import argparse, json, os, subprocess, sys, time, urllib.error, urllib.request
from datetime import datetime, timezone

LINK_PREFIX = ('https://github.com/', 'https://raw.githubusercontent.com/')


def sh(root, *args):
    out = subprocess.run(['git', '-C', root] + list(args), capture_output=True,
                         text=True, encoding='utf-8')
    return out.stdout.strip() if out.returncode == 0 else ''


def tree_at(root, sha):
    """The file list at a commit, or None when that commit is not in this clone.

    A shallow checkout (fetch-depth: 1) does not contain the base commit, and counting
    against a missing tree silently yields 0 — which would print "+37 since the
    beginning" in CI while the real history behind it was never read. None means
    UNMEASURED and says so.
    """
    out = subprocess.run(['git', '-C', root, 'ls-tree', '-r', '--name-only', sha],
                         capture_output=True, text=True, encoding='utf-8')
    if out.returncode != 0:
        return None
    return out.stdout.splitlines()


def count_files(root, spec, tree=None):
    """len() of a glob: at HEAD from the filesystem, at base from the git tree."""
    import fnmatch
    if tree is None:
        hits = []
        for dirpath, _, names in os.walk(root):
            for n in names:
                rel = os.path.relpath(os.path.join(dirpath, n), root).replace(os.sep, '/')
                if fnmatch.fnmatch(rel, spec):
                    hits.append(rel)
        return len(hits)
    return sum(1 for p in tree if fnmatch.fnmatch(p, spec))


def count_json_len(root, spec, key, sha=None):
    if sha:
        text = sh(root, 'show', '%s:%s' % (sha, spec))
        if not text:
            return None
        data = json.loads(text)
    else:
        path = os.path.join(root, spec)
        if not os.path.isfile(path):
            return None
        data = json.load(open(path, encoding='utf-8'))
    node = data
    for part in key.split('.'):
        if isinstance(node, list):
            node = node[int(part)]
        else:
            node = node.get(part)
        if node is None:
            return None
    return len(node) if isinstance(node, list) else node


def count_rules(root, dim, win, sha=None):
    """Count live/candidate rules added or retired inside a date window."""
    rel = dim['count']['path']
    if sha:
        text = sh(root, 'show', '%s:%s' % (sha, rel))
        if not text:
            return None
        data = json.loads(text)
    else:
        path = os.path.join(root, rel)
        if not os.path.isfile(path):
            return None
        data = json.load(open(path, encoding='utf-8'))
    side = dim['count'].get('side')
    lo, hi = win or ('0000-01-01', '9999-12-31')
    n = 0
    for r in data.get('rules', []):
        if r.get('pre_window'):
            continue
        if side == 'added':
            if r.get('status') not in ('live', 'retired'):
                continue
            d = r.get('added')
        elif side == 'retired':
            if r.get('status') != 'retired':
                continue
            d = r.get('retired')
        else:
            raise SystemExit('unknown rules_window side: %s' % side)
        if isinstance(d, str) and lo <= d <= hi:
            n += 1
    return n


def measure(root, dim, tree=None, sha=None, win=None):
    kind = dim['count']['kind']
    if kind == 'files':
        if sha and tree is None:
            return None                      # base commit not in this clone: UNMEASURED
        return count_files(root, dim['count']['path'], tree if sha else None)
    if kind == 'json_list_len':
        return count_json_len(root, dim['count']['path'], dim['count']['key'], sha)
    if kind == 'guardedness':
        props = count_json_len(root, dim['count']['path'], 'properties', sha)
        return props
    if kind == 'rules_window':
        return count_rules(root, dim, win, sha)
    raise SystemExit('unknown count kind: %s' % kind)


def link_ok(url, verify):
    """Four states, not two: no-link / bad-link / unreachable / ok.

    - no-link      the claim cites nothing: a failure of the counting rule.
    - bad-link     the URL answered 4xx/5xx: the citation is broken, also a failure.
    - unreachable  DNS, timeout, TLS reset after three tries: weather. The claim still
                   cites something, so it stays in the count with an `unverified` mark
                   instead of being silently dropped by a network blip.
    """
    if not url.startswith(LINK_PREFIX):
        return 'no-link', 'not a github link'
    if not verify:
        return 'ok', 'format'
    last = ''
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'cangzeng-agent'}, method='HEAD')
            with urllib.request.urlopen(req, timeout=15) as r:
                if r.status < 400:
                    return 'ok', str(r.status)
                last = 'status %s' % r.status
        except urllib.error.HTTPError as e:
            return 'bad-link', 'status %s' % e.code
        except Exception as e:
            last = str(e)[:40]
        time.sleep(1.5 * (attempt + 1))
    return 'unreachable', last


def render_md(reg, block, root):
    """Human view, generated from the JSON. Hand edits are void."""
    to = block['window']['to']
    cls_name = {'output': '产出', 'capability': '能力', 'culture': '文化'}
    rows = []
    for d in block['dimensions']:
        spec = next((x for x in reg['dimensions'] if x['id'] == d['id']), {})
        if d['class'] == 'output':
            key = spec['count'].get('key') or spec['count'].get('side', '')
            ev = spec['count']['path'] + ('' if spec['count']['kind'] == 'files' or not key
                                          else ' → ' + key)
            base = 'null' if d['base'] is None else str(d['base'])
            rows.append('| %s | %s | %s | %s | %s | `%s` |' %
                        (cls_name[d['class']], d['id'], spec.get('name', d['id']),
                         base, d['now'], ev))
        else:
            n = len(d.get('entries', []))
            rows.append('| %s | %s | %s | null | %d | %d 条带 link（见下） |' %
                        (cls_name[d['class']], d['id'], spec.get('name', d['id']), n, n))
    out = ['# ITERATION %s — 迭代账（机器生成）' % to, '',
           '窗口 %s → %s；base `%s` → local head `%s`；remote head `%s` 采样于 %s。' %
           (block['window']['from'], block['window']['to'], block['base_sha'],
            block['head_sha'], block.get('remote_head'), block.get('remote_head_sampled_at')),
           '',
           '| 类 | id | 名称 | base | now | 证据来源 |', '|---|---|---|---|---|---|'] + rows + ['']
    for d in block['dimensions']:
        if d['class'] == 'output':
            continue
        spec = next((x for x in reg['dimensions'] if x['id'] == d['id']), {})
        out.append('## %s 的带链证据（%s）' % (spec.get('name', d['id']), d['id']))
        out.append('')
        for e in d.get('entries', []):
            mark = ' — 未验证：%s' % e['unverified'] if e.get('unverified') else ''
            out.append('- %s — %s%s' % (e.get('name'), e.get('link'), mark))
        out.append('')
    out += ['本表由 `tools/iteration_snapshot.py` 自 `data/iteration-registry.json` 生成，手改无效。', '']
    path = os.path.join(root, 'docs', 'ITERATION-%s.md' % to)
    open(path, 'w', encoding='utf-8', newline='\n').write('\n'.join(out))
    print('  wrote %s' % path)


def remote_head(reg):
    """The real head of the branch, asked over the API — with the moment it was asked.

    This repository is written through the web editor, so the local git object
    store lags by design; recording both heads keeps the block honest about which
    commit the numbers were taken next to. The fetch is live and unauthenticated,
    so a CDN-pinned or stale answer is possible: that is why the sample time is
    stored next to the sha instead of being implied. No network is null, not a guess.
    """
    repo = reg.get('remote') or 'cangzeng/agent-math-ledger'
    at = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    try:
        req = urllib.request.Request('https://api.github.com/repos/%s/commits/main' % repo,
                                     headers={'User-Agent': 'iteration-snapshot'})
        return {'sha': json.load(urllib.request.urlopen(req, timeout=8))['sha'][:7],
                'sampled_at': at, 'source': 'api.github.com'}
    except Exception as e:
        return {'sha': None, 'sampled_at': at, 'source': 'api.github.com',
                'error': str(e)[:40]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--verify-links', action='store_true')
    ap.add_argument('--as-of', default=None,
                    help='block date, YYYY-MM-DD; defaults to today. Scratch copies only.')
    ap.add_argument('--scratch', action='store_true',
                    help='declare this tree a scratch copy; required, together with a '
                         'data/.scratch marker, before --as-of is honoured.')
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    spec_path = os.path.join(root, 'data', 'iteration-registry.json')
    reg = json.load(open(spec_path, encoding='utf-8'))

    # --as-of exists to test a later day without waiting for it. It must never touch the
    # real registry: a hand-supplied date in the canonical tree is a forged snapshot, and
    # a discipline enforced only by a help string gets forgotten. Two keys: the flag and
    # a marker file that a real checkout has no reason to contain.
    if a.as_of:
        marker = os.path.join(root, 'data', '.scratch')
        if not (a.scratch and os.path.isfile(marker)):
            print('REFUSE: --as-of is for scratch copies only. '
                  'Both --scratch and data/.scratch are required; this tree has '
                  'marker=%s, flag=%s' % (os.path.isfile(marker), a.scratch))
            return 4
    as_of = a.as_of or datetime.now().strftime('%Y-%m-%d')

    head = sh(root, 'rev-parse', 'HEAD')[:7]
    base = reg.get('base_sha') or sh(root, 'rev-list', '--max-parents=0', 'HEAD').splitlines()[-1][:7]
    base_tree = tree_at(root, base)

    dims, fails, warns = [], [], []
    win = (reg.get('base_date') or '0000-01-01', as_of)
    for d in reg['dimensions']:
        if 'count' in d:
            now = measure(root, d, win=win)
            was = measure(root, d, tree=base_tree, sha=base, win=win)
            dims.append({'id': d['id'], 'class': d['class'], 'base': was, 'now': now})
            if d['class'] == 'output' and now is None:
                fails.append('%s: output dimension has no computable value' % d['id'])
        else:
            # evidence dimension: the number is how many claims carry a resolvable link
            good = []
            for e in d.get('evidence', []):
                st, why = link_ok(e.get('link', ''), a.verify_links)
                if st in ('no-link', 'bad-link'):
                    fails.append('%s entry %r: link %s' % (d['id'], e.get('name'), why))
                elif st == 'unreachable':
                    # kept in the count: the claim cites something, the network blinked
                    warned = dict(e, unverified=why)
                    good.append(warned)
                    warns.append('%s entry %r: link unreachable after 3 tries (%s)'
                                 % (d['id'], e.get('name'), why))
                else:
                    good.append(e)
            dims.append({'id': d['id'], 'class': d['class'], 'base': None,
                         'now': len(good), 'entries': good})


    culture_n = next((d['now'] for d in dims if d['class'] == 'culture'), 0)
    rules_added = next((d['now'] for d in dims if d['id'] == 'D-rules-added'), None)
    rules_retired = next((d['now'] for d in dims if d['id'] == 'D-rules-retired'), None)
    if rules_added is None or rules_retired is None:
        rules_warn, ratio = None, None
    else:
        ratio = (float('inf') if rules_retired == 0 and rules_added > 0
                 else (0.0 if rules_retired == 0 else rules_added / rules_retired))
        rules_warn = bool((rules_retired == 0 and rules_added >= 3) or
                          (rules_retired > 0 and rules_added / rules_retired >= 4) or
                          (rules_added >= 10))
    rh = remote_head(reg)
    block = {'window': {'from': reg.get('base_date'), 'to': as_of},
             'base_sha': base, 'head_sha': head, 'remote_head': rh['sha'],
             'remote_head_sampled_at': rh['sampled_at'],
             'dimensions': dims, 'culture_count': culture_n,
             'measured': 'worktree', 'unverified_links': len(warns),
             'rules_warn': rules_warn}
    delta = []
    for d in dims:
        if d['now'] is None:
            delta.append('%s=null' % d['id'])
        elif d['base'] is None:
            delta.append('%s=%s(base UNMEASURED)' % (d['id'], d['now']))
        else:
            delta.append('%s=%+d' % (d['id'], int(d['now']) - int(d['base'])))
    print('SNAPSHOT window %s..%s  base=%s local_head=%s remote_head=%s@%s' %
          (block['window']['from'], block['window']['to'], base, head,
           rh['sha'] or 'null', rh['sampled_at']))
    print('SNAPSHOT note  numbers are counted from the worktree; local git may lag the web commits')
    print('SNAPSHOT week  ' + '  '.join(delta) + '  culture=%d' % culture_n)
    if rules_warn is None:
        print('SNAPSHOT rules added=null retired=null ratio=null warn=null')
    else:
        rtxt = 'inf' if ratio == float('inf') else '%.2f' % ratio
        print('SNAPSHOT rules added=+%d retired=-%d ratio=%s warn=%s' %
              (rules_added, rules_retired, rtxt, 'ON' if rules_warn else 'OFF'))
    for w in warns:
        print('  WARN ' + w)
    for f in fails:
        print('  FAIL ' + f)
    print('RESULT: ' + ('ITERATION SNAPSHOT PASS' if not fails else 'ITERATION SNAPSHOT FAIL'))

    if a.write:
        hist = reg.get('history', [])
        # One snapshot per day: a same-day rerun replaces that day's block (still
        # append-only across days), because the head moves under us while we fix
        # the very files the table counts.
        hist = [h for h in hist if h['window']['to'] != block['window']['to']]
        hist.append(block)
        reg['history'] = hist
        reg['snapshot'] = block['window']['to']
        # LF, always: a CRLF registry would hash differently from its blob and
        # look like a red gate that is not one (the §11.8 lesson).
        json.dump(reg, open(spec_path, 'w', encoding='utf-8', newline='\n'),
                  ensure_ascii=False, indent=2)
        open(spec_path, 'a', encoding='utf-8', newline='\n').write('\n')
        print('  wrote %s (history blocks: %d)' % (spec_path, len(hist)))
        render_md(reg, block, root)
    return 0 if not fails else 1


if __name__ == '__main__':
    sys.exit(main())
