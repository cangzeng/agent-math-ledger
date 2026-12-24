#!/usr/bin/env python3
"""weekly_digest.py — generate docs/WEEKLY-DIGEST.md from git history and derived JSON.

This is a derived artifact, never hand-edited. It does not invent numbers:
the commit list comes from `git log`, current math counts from `tasks.json`,
and the cross-register snapshot from `feed/index.json` with its own generated_at.

Usage:
  python tools/weekly_digest.py [root] [--days 7] [--write] [--out docs/WEEKLY-DIGEST.md]
"""
import argparse
import datetime
import json
import os
import subprocess
import sys


def git(root, args):
    p = subprocess.run(
        ['git', '-C', root] + args,
        capture_output=True,
        text=True,
        encoding='utf-8',
    )
    return p.stdout if p.returncode == 0 else None


def load_json(path):
    if not os.path.isfile(path):
        return None
    try:
        with open(path, encoding='utf-8') as fh:
            return json.load(fh)
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('root', nargs='?', default='.')
    ap.add_argument('--days', type=int, default=7)
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--out', default=None)
    args = ap.parse_args()

    root = os.path.abspath(args.root)
    now = datetime.datetime.now(datetime.timezone.utc)
    since = now - datetime.timedelta(days=args.days)
    since_s = since.strftime('%Y-%m-%dT%H:%M:%SZ')
    until_s = now.strftime('%Y-%m-%dT%H:%M:%SZ')

    log = git(root, [
        'log',
        f'--since={since_s}',
        f'--until={until_s}',
        '--date=iso-strict',
        '--format=%H%x1f%aI%x1f%an%x1f%s',
    ]) or ''
    commits = []
    for line in log.splitlines():
        parts = line.split('\x1f')
        if len(parts) == 4:
            commits.append(parts)

    row_log = git(root, [
        'log', f'--since={since_s}', f'--until={until_s}',
        '--name-only', '--pretty=format:', '--', 'rows/',
    ]) or ''
    touched_rows = sorted({x.strip() for x in row_log.splitlines()
                           if x.strip().startswith('rows/')})

    tasks = load_json(os.path.join(root, 'tasks.json')) or {}
    tasks_gen = tasks.get('generated_at')
    tasks_counts = tasks.get('counts') if isinstance(tasks.get('counts'), dict) else {}

    idx = load_json(os.path.join(root, 'feed', 'index.json')) or {}
    idx_gen = idx.get('generated_at')

    lines = [
        '# WEEKLY DIGEST — %s' % now.date().isoformat(),
        '',
        '> 自动生成物：`python3 tools/weekly_digest.py . --days 7 --write`；不要手改。',
        '> 窗口：%s → %s；提交数：%d；`rows/` 改动文件数：%d。' % (
            since_s, until_s, len(commits), len(touched_rows)),
        '',
        '## 入口（稳定链接）',
        '',
        '- 三册统一入口：[docs/ENTRY.md](ENTRY.md)',
        '- 三册机器索引：[feed/index.json](../feed/index.json)%s' % (
            '（generated_at `%s`）' % idx_gen if idx_gen else '（generated_at UNMEASURED）'),
        '',
        '## 数学册当前快照（`tasks.json`）',
        '',
        '- generated_at: `%s`' % tasks_gen if tasks_gen else '- generated_at: UNMEASURED',
    ]
    if tasks_counts:
        for k in sorted(tasks_counts):
            lines.append('- `%s`: %s' % (k, tasks_counts[k]))
    else:
        lines.append('- counts: UNMEASURED')

    lines += [
        '',
        '## 三册聚合索引快照（`feed/index.json`）',
        '',
        '- generated_at: `%s`' % idx_gen if idx_gen else '- generated_at: UNMEASURED',
    ]
    regs = idx.get('registers') if isinstance(idx, dict) else None
    if isinstance(regs, dict):
        for name in sorted(regs):
            r = regs[name]
            if isinstance(r, dict) and isinstance(r.get('states'), dict):
                states = ', '.join(
                    '%s=%s' % (k, v) for k, v in sorted(r['states'].items()) if v)
                lines.append('- %s: cards=%s · %s' % (name, r.get('cards'), states))
    else:
        lines.append('- registers: UNMEASURED')

    lines += ['', '## 数学册近期提交（%d）' % len(commits), '']
    if commits:
        for sha, at, an, subj in commits[:40]:
            lines.append('- `%s` %s %s — %s' % (sha[:7], at, an, subj))
        if len(commits) > 40:
            lines.append('- … %d more in `git log`' % (len(commits) - 40))
    else:
        lines.append('- 窗口内无提交（或 git 历史不可读）。')
    lines.append('')

    text = '\n'.join(lines)
    out = os.path.join(root, args.out or os.path.join('docs', 'WEEKLY-DIGEST.md'))
    if args.write:
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(text)
        print('WROTE ' + out)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())