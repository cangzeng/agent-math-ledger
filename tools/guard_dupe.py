#!/usr/bin/env python3
"""guard_dupe.py — write-uniqueness preflight: refuse a write the remote already holds.

Two channels, one rule: before writing, ask whether the destination is already
this exact content. A retry without that question is a licence to double-post.

  python tools/guard_dupe.py file    <repo> <rel_path>
      local `git hash-object --no-filters` vs `HEAD:<rel_path>`.
      equal   -> SKIP-DUPE, exit 1 (this commit would be a no-op)
      differ  -> PROCEED,  exit 0
      absent  -> PROCEED,  exit 0 (new file)

  python tools/guard_dupe.py comment <owner/repo> <issue> <body_file>
      newest comment by created_at (GitHub ignores sort/direction on issue
      comments, so per_page=1 returns the OLDEST, not the newest), compared to
      the body about to be posted after stripping whitespace and zero-width
      characters. equal -> SKIP-DUPE, exit 1.

  python tools/guard_dupe.py --selftest
      Offline cases only (file channel + normalisation). The comment channel
      needs the network and is exercised by hand; --selftest says so.

Why `--no-filters` matters: with a CRLF worktree, git normalises before
comparing, so `git status` stays clean while the bytes on disk differ from the
blob. The unfiltered hash is the only honest reading. See §11.8 of the
file-handling pitfalls note.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request

UA = {'User-Agent': 'cangzeng-agent', 'Accept': 'application/vnd.github+json'}


def norm(text):
    text = text.replace('\u200b', '').replace('\ufeff', '')
    return re.sub(r'\s+', '', text)


def sha(text):
    return hashlib.sha256(norm(text).encode('utf-8')).hexdigest()


def git(repo, *args):
    out = subprocess.run(['git', '-C', repo] + list(args),
                         capture_output=True, text=True, encoding='utf-8')
    if out.returncode != 0:
        return None, out.stderr.strip()
    return out.stdout.strip(), ''


def check_file(repo, rel):
    local, err = git(repo, 'hash-object', '--no-filters',
                     os.path.join(repo, rel.replace('/', os.sep)))
    if local is None:
        raise SystemExit('hash-object failed: ' + err)
    remote, err = git(repo, 'rev-parse', 'HEAD:%s' % rel)
    if remote is None:
        print('PROCEED    file %s  local=%s  remote=<not in HEAD, new file>' % (rel, local[:10]))
        return 0
    if local == remote:
        print('SKIP-DUPE  file %s  blob=%s (remote already holds this content)' % (rel, local[:10]))
        return 1
    print('PROCEED    file %s  local=%s  remote=%s' % (rel, local[:10], remote[:10]))
    return 0


def check_comment(slug, issue, body_file):
    body = open(body_file, encoding='utf-8').read()
    url = 'https://api.github.com/repos/%s/issues/%s/comments?per_page=100' % (slug, issue)
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        items = json.load(r)
    if not items:
        print('PROCEED    comment %s#%s (thread has no comments yet)' % (slug, issue))
        return 0
    last = max(items, key=lambda c: c.get('created_at') or '')
    same = sha(last.get('body') or '') == sha(body)
    print('%s comment %s#%s  last_id=%s (%s)  len(last)=%d len(new)=%d' % (
        'SKIP-DUPE ' if same else 'PROCEED   ', slug, issue, last.get('id'),
        last.get('created_at'), len(last.get('body') or ''), len(body)))
    return 1 if same else 0


def selftest():
    cases = []

    # normalisation: whitespace and zero-width characters do not distinguish two posts
    cases.append(('norm: "a b" == "ab"', sha('a b') == sha('ab')))
    cases.append(('norm: zero-width stripped', sha('a\u200bb') == sha('ab')))
    cases.append(('norm: different text differs', sha('ab') != sha('ac')))

    with tempfile.TemporaryDirectory() as td:
        env = dict(os.environ, GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@t',
                   GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL='t@t')
        subprocess.run(['git', 'init', '-q', td], check=True, env=env)
        p = os.path.join(td, 'f.txt')
        with open(p, 'w', encoding='utf-8', newline='\n') as fh:
            fh.write('one\n')
        subprocess.run(['git', '-C', td, 'add', 'f.txt'], check=True, env=env)
        subprocess.run(['git', '-C', td, 'commit', '-qm', 'base'], check=True, env=env)

        cases.append(('file: identical -> SKIP', check_file(td, 'f.txt') == 1))
        with open(p, 'w', encoding='utf-8', newline='\n') as fh:
            fh.write('two\n')
        cases.append(('file: changed -> PROCEED', check_file(td, 'f.txt') == 0))
        with open(os.path.join(td, 'g.txt'), 'w', encoding='utf-8', newline='\n') as fh:
            fh.write('new\n')
        cases.append(('file: new -> PROCEED', check_file(td, 'g.txt') == 0))

    # CRLF worktree: the unfiltered hash must still separate the two byte states
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, 'f.txt')
        with open(p, 'wb') as fh:
            fh.write(b'one\n')
        h1, _ = git(td, 'hash-object', '--no-filters', p)
        with open(p, 'wb') as fh:
            fh.write(b'one\r\n')
        h2, _ = git(td, 'hash-object', '--no-filters', p)
        cases.append(('crlf: LF vs CRLF bytes hash differently', h1 != h2))

    bad = [n for n, ok in cases if not ok]
    for n, ok in cases:
        print('  %s %s' % ('PASS' if ok else 'FAIL', n))
    print('  SKIP comment channel (needs network; exercised by hand)')
    print('SELFTEST %s %d/%d' % ('OK' if not bad else 'FAIL', len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def main():
    if len(sys.argv) > 1 and sys.argv[1] == '--selftest':
        return selftest()
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    mode = sys.argv[1]
    if mode == 'file':
        return check_file(sys.argv[2], sys.argv[3])
    if mode == 'comment':
        return check_comment(sys.argv[2], sys.argv[3], sys.argv[4])
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main())
