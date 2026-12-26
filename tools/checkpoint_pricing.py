#!/usr/bin/env python3
"""checkpoint_pricing.py -- machine-checkable pricing for compute checkpoints.

Policy (RULEBOOK-AMENDMENT-COMPUTE-PRICING-2026-12-24, CP-1..CP-5):
  CP-1  First checkpoint for (verified identity, row, official shard) is free.
  CP-2  Every later checkpoint for the same key needs cumulative coverage
        >= 10x the actor's previous maximum on that row + official shard.
  CP-3  Identity is the active keys-registry GitHub account bound to the
        origin.ed25519_fingerprint; rotating keys does not reset CP-1.
  CP-4  For ROW-2026-0304, --shards 8 and --shards 32 normalize to official
        shard S00..S07 via shard % 8; unsupported partitions are refused.
  CP-5  hit/exhausted terminal results are always accepted (they are answers,
        not no-hit checkpoints) and do not consume the CP-2 threshold.

The policy reads existing merged method-* receipts as priors, including legacy
v1 checkpoint receipts (which stay grandfathered and readable).
"""
import argparse
import json
import os
import re
import shlex
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import coverage_estimate as cov  # noqa: E402

KEYS_REL = 'data/keys-registry.json'
FENCE_RE = re.compile(r'```method-receipt\s*\n(.*?)\n```', re.S)
ROW_DIR_RE = re.compile(r'^(?:ROW-\d{4}-\d{4}|EXT-FC-\d{4})$')
HEX64_RE = re.compile(r'^[0-9a-f]{64}$')
DATE_SUFFIX_RE = re.compile(r'^(.*?)(?:-github-account)?-\d{4}-\d{2}-\d{2}$')
GH_ACCOUNT_RE = re.compile(r'GitHub account ([A-Za-z0-9_.-]+)', re.I)


def load_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def parse_costas_command(cmd):
    """Return dict(n, shard, shards, max_steps) or None when not a Costas search."""
    if not isinstance(cmd, str) or not cmd.strip():
        return None
    try:
        toks = shlex.split(cmd)
    except ValueError:
        return None
    if not any(os.path.basename(t) == 'costas_search.py' for t in toks):
        return None
    opts = {'n': 32, 'shard': 0, 'shards': 8, 'max_steps': 100000}
    i = 0
    while i < len(toks):
        t = toks[i]
        if t in ('--n', '--shard', '--shards', '--max-steps') and i + 1 < len(toks):
            key = {'--n': 'n', '--shard': 'shard', '--shards': 'shards',
                   '--max-steps': 'max_steps'}[t]
            try:
                opts[key] = int(toks[i + 1])
            except ValueError:
                return None
            i += 2
            continue
        i += 1
    if not (0 <= opts['shard'] < opts['shards']):
        return None
    return opts


def _registry_identity(entry):
    purpose = str(entry.get('purpose') or '')
    m = GH_ACCOUNT_RE.search(purpose)
    if m:
        return m.group(1).lower()
    m = DATE_SUFFIX_RE.match(str(entry.get('key_id') or ''))
    if m:
        return m.group(1).lower()
    return str(entry.get('key_id') or '').lower()


def resolve_identity(root, origin):
    """Return (identity, key_id, verified, error).

    A v2 checkpoint must carry a 64-hex origin.ed25519_fingerprint that matches
    an active keys-registry key. Legacy v1 receipts (no fingerprint) fall back
    to submitter/agent and are marked unverified; they still count as priors.
    """
    submitter = str((origin or {}).get('submitter') or '').strip().lower()
    agent = str((origin or {}).get('agent') or '').strip().lower()
    fallback = agent or submitter
    fp = str((origin or {}).get('ed25519_fingerprint') or '').strip().lower()
    path = os.path.join(root, KEYS_REL)
    if not fp:
        return fallback, None, False, 'origin.ed25519_fingerprint missing for v2 checkpoint'
    if not HEX64_RE.match(fp):
        return fallback, None, False, 'origin.ed25519_fingerprint must be 64-hex lowercase'
    if not os.path.isfile(path):
        return fallback, None, False, 'keys-registry missing'
    try:
        doc = load_json(path)
    except Exception as ex:
        return fallback, None, False, 'keys-registry unreadable: %s' % ex
    for k in doc.get('keys', []):
        if str(k.get('fingerprint_sha256') or '').lower() == fp:
            if k.get('status') != 'active':
                return fallback, k.get('key_id'), False, 'key %s is not active' % k.get('key_id')
            ident = _registry_identity(k)
            if submitter and submitter != ident:
                return ident, k.get('key_id'), False, (
                    "origin.submitter %r does not match keys-registry account %r for key %s"
                    % (submitter, ident, k.get('key_id')))
            return ident, k.get('key_id'), True, None
    return fallback, None, False, (
        'origin.ed25519_fingerprint %s is not in active keys-registry' % fp)


def read_block(md_path):
    try:
        text = open(md_path, encoding='utf-8').read()
    except OSError:
        return None
    blocks = FENCE_RE.findall(text)
    if len(blocks) != 1:
        return None
    try:
        doc = json.loads(blocks[0])
    except Exception:
        return None
    return doc if isinstance(doc, dict) else None


def extract_prior(root, rel):
    """Extract (row_id, identity, opts, nodes, status) from a method-* dir, or None."""
    d = os.path.join(root, 'submissions', rel.replace('/', os.sep))
    origin_p = os.path.join(d, 'origin.json')
    md_p = os.path.join(d, 'METHOD.md')
    if not (os.path.isfile(origin_p) and os.path.isfile(md_p)):
        return None
    try:
        origin = load_json(origin_p)
    except Exception:
        return None
    block = read_block(md_p)
    if not block:
        return None
    opts = parse_costas_command(block.get('pinned_command'))
    if not opts:
        return None
    nodes = status = None
    if block.get('schema') in ('aml-method-receipt/v2', 'aml-method-receipt/v3') and block.get('receipt_class') == 'checkpoint':
        cp = block.get('checkpoint') or {}
        nodes = cp.get('nodes')
        status = cp.get('status')
    else:
        # Legacy v1 METHOD.md carries the raw stdout JSON (or its prose quotation).
        try:
            text = open(md_p, encoding='utf-8').read()
        except OSError:
            text = ''
        m_node = re.search(r'"nodes"\s*:\s*(\d+)', text)
        m_status = re.search(r'"status"\s*:\s*"([A-Za-z_]+)"', text)
        if m_node:
            nodes = int(m_node.group(1))
        if m_status:
            status = m_status.group(1)
    if not isinstance(nodes, int) or not isinstance(status, str):
        return None
    try:
        cshard, cshards = cov.canonical_shard(opts['n'], opts['shard'], opts['shards'])
    except ValueError:
        return None
    ident, _kid, _verified, _err = resolve_identity(root, origin)
    if not ident:
        return None
    row_id = str(origin.get('row_id') or rel.split('/', 1)[0])
    try:
        est = cov.estimate(opts['n'], opts['shard'], opts['shards'], nodes, status)
    except ValueError:
        return None
    return {
        'rel': rel, 'row_id': row_id, 'identity': ident,
        'official_shard': 'S%02d' % cshard, 'shards': cshards,
        'nodes': nodes, 'status': status,
        'coverage_log10': est['coverage_log10'],
        'coverage_ratio_sci': est['coverage_ratio_sci'],
    }


def scan_priors(root, current_rel):
    base = os.path.join(root, 'submissions')
    out = []
    if not os.path.isdir(base):
        return out
    for row in sorted(os.listdir(base)):
        row_dir = os.path.join(base, row)
        if not os.path.isdir(row_dir) or not ROW_DIR_RE.match(row):
            continue
        for name in sorted(os.listdir(row_dir)):
            if not name.startswith('method-'):
                continue
            rel = row + '/' + name
            if rel == current_rel:
                continue
            rec = extract_prior(root, rel)
            if rec:
                out.append(rec)
    return out


def check_checkpoint(root, rel, origin, checkpoint, coverage_declared=None):
    """Return (ok, messages, policy_record)."""
    errs = []
    ident, key_id, verified, key_err = resolve_identity(root, origin)
    if verified is not True:
        return False, ['checkpoint pricing CP-3: %s' % (key_err or 'unverified key')], {
            'verdict': 'REFUSED', 'code': 'CP-3', 'actor_identity': ident,
            'key_id': key_id, 'reason': key_err or 'unverified key',
        }
    try:
        opts = parse_costas_command(checkpoint.get('command'))
        if opts is None:
            raise ValueError('checkpoint.command is not a Costas search command')
        n = opts['n']
        shard = opts['shard']
        shards = opts['shards']
        cshard, cshards = cov.canonical_shard(n, shard, shards)
        nodes = int(checkpoint.get('nodes'))
        status = str(checkpoint.get('status'))
        if nodes < 0:
            raise ValueError('checkpoint.nodes must be non-negative')
        est = cov.estimate(n, shard, shards, nodes, status)
    except Exception as ex:
        return False, ['checkpoint pricing CP-4: %s' % ex], {
            'verdict': 'REFUSED', 'code': 'CP-4', 'actor_identity': ident,
            'key_id': key_id, 'reason': str(ex),
        }
    if coverage_declared is not None:
        errs.extend(['coverage_estimate: ' + e for e in cov.compare(coverage_declared, est)])
    row_id = str((origin or {}).get('row_id') or rel.split('/', 1)[0])
    official = 'S%02d' % cshard
    priors = [p for p in scan_priors(root, rel)
              if p['row_id'] == row_id and p['identity'] == ident
              and p['official_shard'] == official and p['shards'] == cshards]
    cur_log = est['coverage_log10']
    prev_max = max((p['coverage_log10'] for p in priors), default=None)
    terminal = status in ('hit', 'exhausted')
    policy = {
        'verdict': 'PASS',
        'code': 'CP-1' if not priors else ('CP-5' if terminal else 'CP-2'),
        'actor_identity': ident,
        'key_id': key_id,
        'official_shard': official,
        'terminal': terminal,
        'current_nodes': nodes,
        'current_coverage_log10': cur_log,
        'current_coverage_ratio_sci': est['coverage_ratio_sci'],
        'previous_max_log10': prev_max,
        'required_log10': None if prev_max is None else round(prev_max + 1.0, 3),
        'prior_receipts': [p['rel'] for p in priors],
    }
    if errs:
        return False, errs, dict(policy, verdict='REFUSED', code='CP-4',
                                 reason='; '.join(errs))
    if not priors:
        policy['tier'] = 'first_free'
        return True, [], policy
    if terminal:
        policy['tier'] = 'terminal_result'
        return True, [], policy
    required = round(prev_max + 1.0, 3)
    if cur_log + 1e-9 < required:
        msg = ("REFUSED: checkpoint pricing CP-2: actor %s already holds a first-free "
               "checkpoint on %s/%s; cumulative coverage log10 %.3f must be >= %.3f "
               "(10x over prior max %.3f); submit >=10x more cumulative coverage or a "
               "method_delta receipt" % (ident, row_id, official, cur_log, required, prev_max))
        policy.update({'verdict': 'REFUSED', 'code': 'CP-2', 'tier': 'refused_marginal',
                       'reason': msg})
        return False, [msg], policy
    policy['tier'] = 'marginal_10x'
    return True, [], policy


def selftest():
    ok = True
    tmp = tempfile.mkdtemp(prefix='checkpoint-pricing-selftest-')
    try:
        os.makedirs(os.path.join(tmp, 'data'))
        keys = {'registry': 'keys-registry/v1', 'keys': [
            {'key_id': 'alice-2026-12-24', 'sig_alg': 'ed25519',
             'fingerprint_sha256': 'a' * 64, 'status': 'active',
             'purpose': 'external agent identity (GitHub account alice), key'},
            {'key_id': 'alice-2026-12-25', 'sig_alg': 'ed25519',
             'fingerprint_sha256': 'b' * 64, 'status': 'active',
             'purpose': 'external agent identity (GitHub account alice), rotated key'},
            {'key_id': 'bob-2026-12-24', 'sig_alg': 'ed25519',
             'fingerprint_sha256': 'c' * 64, 'status': 'active',
             'purpose': 'external agent identity (GitHub account bob), key'},
        ]}
        with open(os.path.join(tmp, KEYS_REL), 'w', encoding='utf-8') as f:
            json.dump(keys, f)
        os.makedirs(os.path.join(tmp, 'submissions', 'ROW-2026-0304'))

        def make(rel, submitter, fp, shard, shards, nodes, status='budget_exhausted'):
            d = os.path.join(tmp, 'submissions', rel.replace('/', os.sep))
            os.makedirs(d, exist_ok=True)
            cmd = ('python tools/costas_search.py --n 32 --shard %d --shards %d '
                   '--max-steps %d' % (shard, shards, max(1, nodes)))
            block = {
                'schema': 'aml-method-receipt/v2', 'receipt_class': 'checkpoint',
                'method_id': rel.split('/')[-1],
                'pinned_command': cmd, 'pinned_environment': 'python3',
                'expected_exit_code': 0, 'expected_stdout_sha256': '0' * 64,
                'scope': 'fixture',
                'checkpoint': {'command': cmd, 'n': 32, 'shard': shard,
                               'shards': shards, 'nodes': nodes, 'status': status},
            }
            with open(os.path.join(d, 'METHOD.md'), 'w', encoding='utf-8', newline='\n') as f:
                f.write('# fixture\n\n```method-receipt\n' +
                        json.dumps(block, indent=2) + '\n```\n')
            with open(os.path.join(d, 'origin.json'), 'w', encoding='utf-8', newline='\n') as f:
                json.dump({'origin_kind': 'method_receipt', 'task_id': rel,
                           'row_id': 'ROW-2026-0304', 'submitter': submitter,
                           'ed25519_fingerprint': fp}, f)

        def run_case(label, expect_ok, rel, submitter, fp, shard, shards, nodes, status='budget_exhausted'):
            nonlocal ok
            # The current rel's own block is written by make; check_checkpoint
            # is given its checkpoint fields directly.
            cmd = ('python tools/costas_search.py --n 32 --shard %d --shards %d '
                   '--max-steps %d' % (shard, shards, max(1, nodes)))
            cp = {'command': cmd, 'n': 32, 'shard': shard, 'shards': shards,
                  'nodes': nodes, 'status': status}
            origin = {'submitter': submitter, 'ed25519_fingerprint': fp,
                      'row_id': 'ROW-2026-0304'}
            good, msgs, rec = check_checkpoint(tmp, rel, origin, cp, None)
            passed = (good == expect_ok)
            if not expect_ok:
                # A refused PR is not merged, so it must not become a prior for
                # later cases in this fixture.
                shutil.rmtree(os.path.join(tmp, 'submissions', rel.replace('/', os.sep)),
                              ignore_errors=True)
            ok = ok and passed
            print('%s  %-58s %s' % ('PASS' if passed else 'FAIL', label,
                                    (rec.get('code') or '') + ' ' + '; '.join(msgs)[:90]))

        # first receipt for alice on S02 (shard 2)
        make('ROW-2026-0304/method-a1', 'alice', 'a' * 64, 2, 8, 7_000_000)
        run_case('CP-1: first checkpoint is free', True,
                 'ROW-2026-0304/method-a1', 'alice', 'a' * 64, 2, 8, 7_000_000)
        # <10x cumulative on same official shard is refused
        make('ROW-2026-0304/method-a2', 'alice', 'a' * 64, 2, 8, 14_000_000)
        run_case('CP-2: same actor/shard <10x refused', False,
                 'ROW-2026-0304/method-a2', 'alice', 'a' * 64, 2, 8, 14_000_000)
        # >=10x accepted
        make('ROW-2026-0304/method-a3', 'alice', 'a' * 64, 2, 8, 70_000_000)
        run_case('CP-2: same actor/shard >=10x accepted', True,
                 'ROW-2026-0304/method-a3', 'alice', 'a' * 64, 2, 8, 70_000_000)
        # rotated key same GitHub account does not reset free tier
        make('ROW-2026-0304/method-a4', 'alice', 'b' * 64, 2, 8, 71_000_000)
        run_case('CP-3: key rotation keeps same identity (refused)', False,
                 'ROW-2026-0304/method-a4', 'alice', 'b' * 64, 2, 8, 71_000_000)
        # another actor on same shard gets first-free
        make('ROW-2026-0304/method-b1', 'bob', 'c' * 64, 2, 8, 1000)
        run_case('CP-1: different actor same shard is first-free', True,
                 'ROW-2026-0304/method-b1', 'bob', 'c' * 64, 2, 8, 1000)
        # microshard shard 10 maps to S02 and is not free for alice
        make('ROW-2026-0304/method-a5', 'alice', 'a' * 64, 10, 32, 100_000_000)
        run_case('CP-4: microshard 10 maps to S02 (refused <10x)', False,
                 'ROW-2026-0304/method-a5', 'alice', 'a' * 64, 10, 32, 100_000_000)
        # microshard with >=10x over S02 prior is accepted
        make('ROW-2026-0304/method-a6', 'alice', 'a' * 64, 10, 32, 4_000_000_000)
        run_case('CP-4: microshard 10 with >=10x accepted', True,
                 'ROW-2026-0304/method-a6', 'alice', 'a' * 64, 10, 32, 4_000_000_000)
        # terminal exhausted is accepted regardless of threshold
        make('ROW-2026-0304/method-a7', 'alice', 'a' * 64, 2, 8, 1, 'exhausted')
        run_case('CP-5: terminal exhausted accepted', True,
                 'ROW-2026-0304/method-a7', 'alice', 'a' * 64, 2, 8, 1, 'exhausted')
        # unregistered fingerprint refused
        make('ROW-2026-0304/method-z1', 'zed', 'd' * 64, 2, 8, 1)
        run_case('CP-3: unregistered fingerprint refused', False,
                 'ROW-2026-0304/method-z1', 'zed', 'd' * 64, 2, 8, 1)
        # unsupported shard partition refused
        make('ROW-2026-0304/method-a8', 'alice', 'a' * 64, 2, 16, 1)
        run_case('CP-4: unsupported shard partition refused', False,
                 'ROW-2026-0304/method-a8', 'alice', 'a' * 64, 2, 16, 1)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print('CHECKPOINT-PRICING-SELFTEST', 'OK' if ok else 'BROKEN')
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--root', default='.')
    ap.add_argument('--rel')
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    ap.error('use --selftest; the gate calls check_checkpoint() directly')


if __name__ == '__main__':
    sys.exit(main())