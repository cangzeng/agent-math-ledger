#!/usr/bin/env python3
"""restamp_status.py - the five-step ceremony in one command.

What it does (and nothing more):
  1. regenerates data/status.json via build_status.build() and requires the
     fresh build to pass build_status.check() (drift is NEVER masked - if the
     golden mismatches, you bump golden in a separate, reviewable commit);
  2. re-pins the published-readings manifest entry for status.json
     (sha256, artifact_time = the artifact's own generated_at, verified_at,
     verified_commit from --commit or git HEAD);
  3. fixes canonical serialization (json.dumps(ensure_ascii=False, indent=2)+LF);
  4. reseals the manifest self-entry per HASH_RULE (sha256 of canonical bytes
     with the self sha256 replaced by 64 zeros; self artifact_time =
     manifest_time);
  5. verifies locally with published_readings_check (ancestry skipped; CI is
     the authority on ancestry).

Usage (two-commit ceremony, so verified_commit names a real ancestor):
  a. python tools/restamp_status.py --root . --commit $(git rev-parse HEAD)
     -> writes BOTH data/status.json and data/published-readings.json
  b. git add data/status.json && git commit -m 'derive: regenerate status'
  c. git add data/published-readings.json && git commit -m 'derive: re-pin readings'
  Or single-commit with --commit $(git rev-parse HEAD) and accept that
  verified_commit names the parent; CI ancestry still passes.

Run: python tools/restamp_status.py [--root .] [--commit SHA] [--selftest] [--json]
"""
import argparse
import copy
import datetime
import hashlib
import io
import json
import subprocess
import sys
from pathlib import Path

MANIFEST_REL = 'data/published-readings.json'
STATUS_REL = 'data/status.json'
ZEROS = '0' * 64


def canonical_bytes(doc):
    return (json.dumps(doc, ensure_ascii=False, indent=2) + '\n').encode('utf-8')


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def self_digest(doc):
    tmp = copy.deepcopy(doc)
    found = False
    for entry in tmp.get('readings', []):
        if isinstance(entry, dict) and entry.get('path') == MANIFEST_REL:
            entry['sha256'] = ZEROS
            found = True
    if not found:
        raise ValueError('manifest has no self entry for %s' % MANIFEST_REL)
    return sha256_bytes(canonical_bytes(tmp))


def git_head(root):
    try:
        out = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True,
                             timeout=20, cwd=str(root))
        return out.stdout.decode().strip() or None
    except Exception:
        return None


def restamp(root, commit=None, manifest_only=False):
    root = Path(root)
    sys.path.insert(0, str(root / 'tools'))
    import build_status
    import published_readings_check as prc

    if not manifest_only:
        # 1. regenerate + self-check (golden drift is NOT masked: check must pass
        #    against the current golden; loosening golden is a separate commit)
        status, digest = build_status.build(str(root), write=True)
        if build_status.check(str(root)) != 0:
            raise SystemExit('restamp: fresh build fails build_status.check; '
                             'resolve drift first (never loosen golden here)')
    else:
        if not (root / STATUS_REL).exists():
            raise SystemExit('restamp --manifest-only: %s missing' % STATUS_REL)

    raw_status = (root / STATUS_REL).read_bytes()
    status_doc = json.loads(raw_status.decode('utf-8'))
    status_sha = sha256_bytes(raw_status)
    status_time = status_doc.get('generated_at')
    if not status_time:
        raise SystemExit('restamp: status.json lacks generated_at')

    commit = commit or git_head(root)
    if not commit:
        raise SystemExit('restamp: no --commit and git HEAD unavailable')

    now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')

    # 2. re-pin the status entry
    man_path = root / MANIFEST_REL
    man_text = man_path.read_text(encoding='utf-8')
    man = json.loads(man_text)
    pinned = False
    for e in man.get('readings', []):
        if e.get('path') == STATUS_REL:
            e['sha256'] = status_sha
            e['artifact_time'] = status_time
            e['verified_at'] = now
            e['verified_commit'] = commit
            pinned = True
    if not pinned:
        raise SystemExit('restamp: manifest has no entry for %s' % STATUS_REL)

    # 3-4. manifest_time + self-entry fields; self sha256 computed LAST, after
    # every other field is final (the digest covers the whole document)
    man['manifest_time'] = now
    for e in man.get('readings', []):
        if e.get('path') == MANIFEST_REL:
            e['artifact_time'] = now
            e['verified_at'] = now
            e['verified_commit'] = commit
    for e in man.get('readings', []):
        if e.get('path') == MANIFEST_REL:
            e['sha256'] = self_digest(man)

    # 5. write canonical + local verify
    man_path.write_bytes(canonical_bytes(man))
    new_text = man_path.read_text(encoding='utf-8')
    errs, _ = prc.check_document(str(root), new_text, json.loads(new_text),
                                 check_ancestry=False)
    local_only = [e for e in errs if 'missing artifact' not in e]
    if local_only:
        raise SystemExit('restamp: local verify failed: %s' % '; '.join(local_only))
    return {'status_sha256': status_sha, 'status_time': status_time,
            'manifest_time': now, 'verified_commit': commit,
            'canonical_sha256': digest if not manifest_only else None,
            'local_verify': 'PASS'}


def selftest():
    import tempfile
    cases = []

    # pure-function fixtures
    doc = {'schema': 'aml-published-readings/v1', 'manifest_path': MANIFEST_REL,
           'manifest_time': '2026-12-30T00:00:00Z',
           'readings': [
               {'path': STATUS_REL, 'artifact_time_field': 'generated_at',
                'artifact_time': 't1', 'sha256': 'a' * 64,
                'verified_at': 'v', 'verified_commit': 'c' * 40},
               {'path': MANIFEST_REL, 'artifact_time_field': 'manifest_time',
                'artifact_time': '2026-12-30T00:00:00Z', 'sha256': ZEROS,
                'verified_at': 'v', 'verified_commit': 'c' * 40}]}
    d1 = self_digest(doc)
    doc['readings'][1]['sha256'] = d1
    d2 = self_digest(doc)
    cases.append(('self digest stable after sealing', d1 == d2))
    cases.append(('self digest differs from zeros', d1 != ZEROS))
    cb = canonical_bytes(doc)
    cases.append(('canonical form indent=2 + LF', cb.endswith(b'\n') and b'\n  "' in cb))

    # full pipeline with stubbed build_status / prc on a fake tree
    import types
    tmp = Path(tempfile.mkdtemp())
    (tmp / 'tools').mkdir()
    (tmp / 'data').mkdir()
    (tmp / 'docs').mkdir()
    stub_build = types.ModuleType('build_status')
    stub_build.build = lambda root, write=True: ({'case_law': {'count': 1}}, 'deadbeef')
    stub_build.check = lambda root: 0
    stub_prc = types.ModuleType('published_readings_check')
    stub_prc.check_document = lambda root, text, doc, check_ancestry=True: ([], [])
    sys.modules['build_status'] = stub_build
    sys.modules['published_readings_check'] = stub_prc
    (tmp / 'docs' / 'OUTSIDER-GUIDE.md').write_text('x', encoding='utf-8')
    (tmp / 'data' / 'status.json').write_text('{}', encoding='utf-8')
    man0 = {'schema': 'aml-published-readings/v1', 'manifest_path': MANIFEST_REL,
            'manifest_time': '2026-12-30T00:00:00Z',
            'readings': [
                {'path': STATUS_REL, 'artifact_time_field': 'generated_at',
                 'artifact_time': 'old', 'sha256': 'b' * 64,
                 'verified_at': 'old', 'verified_commit': 'c' * 40},
                {'path': MANIFEST_REL, 'artifact_time_field': 'manifest_time',
                 'artifact_time': 'old', 'sha256': ZEROS,
                 'verified_at': 'old', 'verified_commit': 'c' * 40}]}
    # stub build writes the artifact
    def fake_build(root, write=True):
        p = Path(root) / STATUS_REL
        p.write_text(json.dumps({'generated_at': '2026-12-30T11:00:00+08:00'}) + '\n',
                     encoding='utf-8')
        return {'case_law': {'count': 1}}, 'deadbeef'
    stub_build.build = fake_build
    (tmp / MANIFEST_REL.replace('data/', 'data/')).write_text(
        json.dumps(man0, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    r = restamp(str(tmp), commit='f' * 40)
    man1 = json.loads((tmp / MANIFEST_REL).read_text(encoding='utf-8'))
    entry = [e for e in man1['readings'] if e['path'] == STATUS_REL][0]
    cases.append(('status entry re-pinned to artifact time',
                  entry['artifact_time'] == '2026-12-30T11:00:00+08:00'))
    cases.append(('manifest bytes canonical after run',
                  (tmp / MANIFEST_REL).read_bytes() == canonical_bytes(man1)))
    cases.append(('returns verified_commit', r['verified_commit'] == 'f' * 40))
    reseal = json.loads((tmp / MANIFEST_REL).read_text(encoding='utf-8'))
    stored = [e for e in reseal['readings'] if e['path'] == MANIFEST_REL][0]['sha256']
    cases.append(('self entry passes the real HASH_RULE recomputation',
                  stored == self_digest(reseal)))
    cases.append(('self artifact_time equals manifest_time',
                  stored and [e for e in reseal['readings'] if e['path'] == MANIFEST_REL][0]['artifact_time'] == reseal['manifest_time']))
    del sys.modules['build_status']
    del sys.modules['published_readings_check']

    bad = [n for n, ok in cases if not ok]
    for n, ok in cases:
        print('  %s %s' % ('PASS' if ok else 'FAIL', n))
    print('SELFTEST %s %d/%d' % ('OK' if not bad else 'FAIL', len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--commit')
    ap.add_argument('--manifest-only', action='store_true',
                    help='skip rebuild; restamp the manifest against the existing '
                         'status.json (second pass of the two-commit ceremony)')
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    r = restamp(a.root, commit=a.commit, manifest_only=a.manifest_only)
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=1))
    else:
        print('RESTAMP status_sha=%s... manifest_time=%s verify=%s' % (
            r['status_sha256'][:12], r['manifest_time'], r['local_verify']))
        print('NOTE commit data/status.json and %s separately; verified_commit=%s' % (
            MANIFEST_REL, r['verified_commit'][:9]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
