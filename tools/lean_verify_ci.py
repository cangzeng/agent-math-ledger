#!/usr/bin/env python3
"""Run the CI-side Lean verdict for changed EXT-FC submissions (dual-track).

Invoked by .github/workflows/lean-verify.yml.  The submitter's machine no
longer needs a Lean toolchain: CI builds the submitted Statement/Proof in a
fresh Lake scaffold, fetches Mathlib's cache with bounded retries, runs the
same tools/lean_stage_check.py judge with --lean, and compares the CI verdict
against any judge.json already committed in the submission.

Accepted tracks:
  * CLOSED: Proof.lean compiled, state=CLOSED, verified_by=lean,
    closure_allowed=true (closure track, 10.0 credit);
  * ARTIFACT_STATED: statement-only S1 artifact, state=ARTIFACT_STATED,
    closure_allowed=false, verified_by=structure-only, s1.pass=true,
    s2.pass=false; requires a committed judge.json (zero-credit receipt,
    no closure).

A red run is a refusal, never a merge.  A green run is a machine gate; merge
authority remains with the registrar.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

try:
    import judge_verdict_v4 as jv4
except Exception:
    try:
        from tools import judge_verdict_v4 as jv4
    except Exception:
        jv4 = None

DEFAULT_TOOLCHAIN = 'leanprover/lean4:v4.34.1'
DEFAULT_LAKEFILE = '''import Lake
open Lake DSL

package s2_ci

require mathlib from git
  "https://github.com/leanprover-community/mathlib4" @ "v4.34.1"

@[default_target]
lean_lib Statement where
  roots := #[`Statement]

@[default_target]
lean_lib Proof where
  roots := #[`Proof]
'''
DEFAULT_LAKEFILE_STATEMENT = '''import Lake
open Lake DSL

package s2_ci

require mathlib from git
  "https://github.com/leanprover-community/mathlib4" @ "v4.34.1"

@[default_target]
lean_lib Statement where
  roots := #[`Statement]
'''
CARD_RE = re.compile(r'^EXT-FC-\d{4}$')
LEAN_JUDGE_SCHEMA = 'aml-lean-judge/v3'
KEEP_FIELDS = ('card_id', 's1', 's2', 'state', 'closure_allowed', 'verified_by',
               'notes', 'lean_target_sha256', 'lean_judge_schema',
               'lean_statement_sha256', 'lean_claim_sha256', 'lean_claim_type_sha256',
               'lean_claim_key_sha256', 'lean_aux_sha256',
               'lean_proof_sha256', 'lean_axiom_probe_sha256', 'lean_axioms',
               'lean_axioms_sha256', 'lean_axiom_output_sha256')
# `lean_axiom_cmd` is recorded in the judge receipt but excluded from the
# verdict comparison: `lake env lean` versus `lean` is a host-launcher detail,
# not a claim about the submission.  The probe input and output hashes above
# are the comparable pins.
HASH_FIELDS = ('lean_statement_sha256', 'lean_claim_sha256', 'lean_claim_type_sha256',
               'lean_claim_key_sha256', 'lean_aux_sha256',
               'lean_proof_sha256', 'lean_axiom_probe_sha256',
               'lean_axioms_sha256', 'lean_axiom_output_sha256')


def _is_hex64(value):
    return isinstance(value, str) and bool(re.fullmatch(r'[0-9a-f]{64}', value))


def run(args, cwd, log_path, timeout=1800):
    with open(log_path, 'a', encoding='utf-8') as lf:
        lf.write('$ %s\n' % ' '.join(args))
        lf.flush()
        try:
            p = subprocess.run(args, cwd=cwd, capture_output=True, text=True,
                               timeout=timeout)
        except subprocess.TimeoutExpired as ex:
            lf.write('TIMEOUT after %ss: %s\n' % (timeout, ex))
            return 124, (ex.stdout or '')[:2000], (ex.stderr or '')[:2000]
        except OSError as ex:
            lf.write('OSERROR: %s\n' % ex)
            return 127, '', str(ex)
        lf.write((p.stdout or '')[-8000:])
        lf.write((p.stderr or '')[-8000:])
        lf.write('\n[exit %d]\n' % p.returncode)
        return p.returncode, p.stdout or '', p.stderr or ''


def git_out(root, *args):
    p = subprocess.run(['git', '-C', root] + list(args),
                       capture_output=True, text=True)
    return p.returncode, (p.stdout or '').strip()


def changed_cards(root, base, head):
    diff = ''
    have_diff = False
    if base and not re.fullmatch(r'0+', base):
        rc, out = git_out(root, 'diff', '--name-only', '%s...%s' % (base, head))
        if rc == 0:
            diff = out
            have_diff = True
    if not have_diff:
        rc, out = git_out(root, 'rev-parse', '--verify', '%s^' % head)
        if rc == 0:
            rc2, out2 = git_out(root, 'diff', '--name-only', '%s^...%s' % (head, head))
            if rc2 == 0:
                diff = out2
                have_diff = True
    cards = set()
    if have_diff:
        for line in diff.splitlines():
            parts = line.strip().split('/')
            if len(parts) >= 2 and parts[0] == 'submissions' and CARD_RE.match(parts[1]):
                cards.add(parts[1])
    else:
        subs = os.path.join(root, 'submissions')
        if os.path.isdir(subs):
            for name in os.listdir(subs):
                if CARD_RE.match(name) and os.path.isdir(os.path.join(subs, name)):
                    cards.add(name)
    return sorted(cards)


def stage_card(root, card_id, workdir):
    src = os.path.join(root, 'submissions', card_id)
    if not os.path.isdir(src):
        raise ValueError('submission directory missing: %s' % src)
    work = os.path.join(workdir, card_id)
    os.makedirs(work, exist_ok=True)
    # Keep the GitHub Actions cache of .lake across runs; refresh every source
    # file from the PR so a changed proof can never hide behind a cached olean.
    for name in os.listdir(work):
        if name == '.lake':
            continue
        p = os.path.join(work, name)
        if os.path.isdir(p):
            shutil.rmtree(p)
        else:
            os.remove(p)
    # Keep the expensive Mathlib packages/oleans from the CI cache, but drop
    # the submission's own build outputs so a changed proof is always compiled.
    shutil.rmtree(os.path.join(work, '.lake', 'build'), ignore_errors=True)
    for name in os.listdir(src):
        sp = os.path.join(src, name)
        if name == '.lake' or name in ('judge.json', 'acceptance_check_output.json'):
            continue
        if os.path.isfile(sp):
            shutil.copy2(sp, os.path.join(work, name))
    if not os.path.isfile(os.path.join(work, 'lean-toolchain')):
        with open(os.path.join(work, 'lean-toolchain'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(DEFAULT_TOOLCHAIN + '\n')
    if not os.path.isfile(os.path.join(work, 'lakefile.lean')):
        template = (DEFAULT_LAKEFILE if os.path.isfile(os.path.join(work, 'Proof.lean'))
                    else DEFAULT_LAKEFILE_STATEMENT)
        with open(os.path.join(work, 'lakefile.lean'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(template)
    return work


def needs_mathlib(work):
    for name in ('Proof.lean', 'Statement.lean'):
        p = os.path.join(work, name)
        if os.path.isfile(p) and re.search(r'^\s*import\s+Mathlib\b',
                                           open(p, encoding='utf-8', errors='replace').read(),
                                           re.M):
            return True
    lf = os.path.join(work, 'lakefile.lean')
    return os.path.isfile(lf) and 'mathlib' in open(lf, encoding='utf-8',
                                                     errors='replace').read().lower()


def fetch_cache_with_retries(work, log_path):
    if not needs_mathlib(work):
        return True, 'mathlib not required'
    last = ''
    for attempt in range(1, 4):
        with open(log_path, 'a', encoding='utf-8') as lf:
            lf.write('=== cache get attempt %d/3 ===\n' % attempt)
        rc, out, err = run(['lake', 'exe', 'cache', 'get'], work, log_path, timeout=1800)
        if rc == 0:
            return True, 'cache get ok on attempt %d' % attempt
        last = (err or out or '')[-600:]
        # Corrupt partial cache is environment noise: wipe and retry, bounded.
        shutil.rmtree(os.path.join(work, '.lake'), ignore_errors=True)
    return False, 'cache get failed after 3 attempts: %s' % last


def comparable(judge):
    out = {k: judge.get(k) for k in KEEP_FIELDS}
    # judge() always initializes notes=[]; older committed judge.json files may omit it.
    out['notes'] = judge.get('notes') or []
    return out


def classify_judge(judge):
    """Dual-track CI acceptance: CLOSED needs Lean + LEAN-CLAIM-KEY v3; ARTIFACT_STATED is zero-credit."""
    if jv4 is not None:
        verrs, vstatus = jv4.validate_record(judge)
        if vstatus == 'invalid':
            return None, ('judge refused: aml-judge-verdict/v4 invalid: ' + '; '.join(verrs))
    state = judge.get('state')
    if judge.get('lean_judge_schema') != LEAN_JUDGE_SCHEMA:
        return None, ('judge refused: lean_judge_schema=%r != %s (LEAN-CLAIM-KEY v3 required)'
                      % (judge.get('lean_judge_schema'), LEAN_JUDGE_SCHEMA))
    if state == 'CLOSED':
        if judge.get('verified_by') != 'lean' or judge.get('closure_allowed') is not True:
            return None, ('judge refused: state=CLOSED but verified_by=%r closure_allowed=%r'
                          % (judge.get('verified_by'), judge.get('closure_allowed')))
        missing = [k for k in ('lean_target_sha256',) + HASH_FIELDS
                   if not _is_hex64(judge.get(k))]
        if missing:
            return None, ('judge refused: CLOSED missing axiom-pin hash fields: '
                          + ', '.join(missing))
        axioms = judge.get('lean_axioms')
        if not isinstance(axioms, list) or not all(isinstance(a, str) for a in axioms):
            return None, 'judge refused: CLOSED missing lean_axioms list'
        if not isinstance(judge.get('lean_axiom_cmd'), str) or not judge['lean_axiom_cmd'].strip():
            return None, 'judge refused: CLOSED missing lean_axiom_cmd provenance'
        return 'CLOSED', 'CLOSED verified_by=lean (lean-claim-key v3)'
    if state == 'ARTIFACT_STATED':
        s1 = judge.get('s1') or {}
        s2 = judge.get('s2') or {}
        if (judge.get('closure_allowed') is not False
                or judge.get('verified_by') != 'structure-only'
                or s1.get('pass') is not True or s2.get('pass') is not False):
            return None, ('judge refused: state=ARTIFACT_STATED but closure_allowed=%r '
                          'verified_by=%r s1.pass=%r s2.pass=%r'
                          % (judge.get('closure_allowed'), judge.get('verified_by'),
                             s1.get('pass'), s2.get('pass')))
        missing = [k for k in ('lean_statement_sha256', 'lean_claim_sha256',
                               'lean_claim_type_sha256', 'lean_aux_sha256')
                   if not _is_hex64(judge.get(k))]
        if missing:
            return None, ('judge refused: ARTIFACT_STATED missing claim-key fields: '
                          + ', '.join(missing))
        if judge.get('lean_claim_key_sha256') is not None and not _is_hex64(judge.get('lean_claim_key_sha256')):
            return None, 'judge refused: ARTIFACT_STATED lean_claim_key_sha256 is not 64-hex'
        return 'ARTIFACT_STATED', 'ARTIFACT_STATED (S1 only, no closure)'
    return None, ('judge refused: state=%r verified_by=%r closure_allowed=%r %s'
                  % (judge.get('state'), judge.get('verified_by'),
                     judge.get('closure_allowed'),
                     (judge.get('s1') or {}).get('why')
                     or (judge.get('s2') or {}).get('why') or ''))


def check_agreement(root, card_id, judge, require_existing=False):
    """Compare committed judge fields with the CI verdict; return (ok, reason)."""
    ename, existing = existing_judge(root, card_id)
    if ename is None:
        if require_existing:
            return False, 'committed judge.json missing (required for ARTIFACT_STATED)'
        return True, None
    if '_parse_error' in existing:
        return False, 'existing %s invalid: %s' % (ename, existing['_parse_error'])
    if comparable(existing) != comparable(judge):
        return False, ('committed %s differs from ci judge on verdict fields: '
                       'existing=%r ci=%r' % (ename, comparable(existing), comparable(judge)))
    return True, None


def existing_judge(root, card_id):
    sub = os.path.join(root, 'submissions', card_id)
    for name in ('judge.json', 'acceptance_check_output.json'):
        p = os.path.join(sub, name)
        if os.path.isfile(p):
            try:
                return name, json.load(open(p, encoding='utf-8'))
            except ValueError as ex:
                return name, {'_parse_error': str(ex)}
    return None, None


def verify_card(root, card_id, workdir, out_dir):
    card_out = os.path.join(out_dir, card_id)
    os.makedirs(card_out, exist_ok=True)
    log_path = os.path.join(card_out, 'build.log')
    receipt_path = os.path.join(card_out, 'ci-judge.json')
    result = {'card_id': card_id, 'ok': False, 'reason': ''}
    try:
        work = stage_card(root, card_id, workdir)
    except Exception as ex:
        result['reason'] = 'scaffold failed: %s' % ex
        json.dump(result, open(os.path.join(card_out, 'verdict.json'), 'w',
                               encoding='utf-8'), ensure_ascii=False, indent=2)
        return result
    if not shutil.which('lake') and not shutil.which('lean'):
        result['reason'] = 'toolchain-unavailable: neither lake nor lean on PATH'
        json.dump(result, open(os.path.join(card_out, 'verdict.json'), 'w',
                               encoding='utf-8'), ensure_ascii=False, indent=2)
        return result
    ok, detail = fetch_cache_with_retries(work, log_path)
    if not ok:
        result['reason'] = 'toolchain-unavailable: ' + detail
        with open(receipt_path, 'w', encoding='utf-8', newline='\n') as f:
            json.dump({'card_id': card_id, 'state': 'ARTIFACT_OPEN',
                       'closure_allowed': False, 'verified_by': 'toolchain-unavailable',
                       'reason': detail}, f, ensure_ascii=False, indent=2)
            f.write('\n')
        json.dump(result, open(os.path.join(card_out, 'verdict.json'), 'w',
                               encoding='utf-8'), ensure_ascii=False, indent=2)
        return result
    with open(log_path, 'a', encoding='utf-8') as lf:
        lf.write('=== lake build ===\n')
    rc, out, err = run(['lake', 'build'], work, log_path, timeout=1800)
    if rc != 0:
        result['reason'] = 'lake build exit %d' % rc
        with open(receipt_path, 'w', encoding='utf-8', newline='\n') as f:
            json.dump({'card_id': card_id, 'state': 'ARTIFACT_OPEN',
                       'closure_allowed': False, 'verified_by': 'lean-build-failed',
                       'reason': result['reason'],
                       'build_log_tail': (out + err)[-1200:]}, f,
                      ensure_ascii=False, indent=2)
            f.write('\n')
        json.dump(result, open(os.path.join(card_out, 'verdict.json'), 'w',
                               encoding='utf-8'), ensure_ascii=False, indent=2)
        return result
    judge_py = os.path.join(root, 'tools', 'lean_stage_check.py')
    cmd = [sys.executable, judge_py, card_id, work, '--root', root,
           '--lean', '--receipt', receipt_path]
    rc, out, err = run(cmd, root, log_path, timeout=1800)
    judge = None
    if os.path.isfile(receipt_path):
        try:
            judge = json.load(open(receipt_path, encoding='utf-8'))
        except ValueError as ex:
            result['reason'] = 'ci-judge.json invalid: %s' % ex
    if judge is None:
        result['reason'] = 'lean_stage_check produced no judge receipt (exit %d)' % rc
    else:
        track, reason = classify_judge(judge)
        if track is None:
            result['reason'] = reason
        else:
            agreed, why = check_agreement(root, card_id, judge,
                                          require_existing=(track == 'ARTIFACT_STATED'))
            if not agreed:
                result['reason'] = why
            else:
                result['ok'] = True
                result['reason'] = reason
    json.dump(result, open(os.path.join(card_out, 'verdict.json'), 'w',
                           encoding='utf-8'), ensure_ascii=False, indent=2)
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--base', default='')
    ap.add_argument('--head', default='HEAD')
    ap.add_argument('--workdir', default='.lean-verify-work')
    ap.add_argument('--out-dir', default='lean-verify-artifacts')
    ap.add_argument('--cards', default='', help='comma-separated card ids (local tests)')
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    workdir = os.path.join(root, a.workdir)
    out_dir = os.path.join(root, a.out_dir)
    os.makedirs(workdir, exist_ok=True)
    os.makedirs(out_dir, exist_ok=True)
    cards = ([x.strip() for x in a.cards.split(',') if x.strip()]
             if a.cards else changed_cards(root, a.base, a.head))
    summary = {'cards': [], 'ok': True}
    for card in cards:
        r = verify_card(root, card, workdir, out_dir)
        summary['cards'].append(r)
        summary['ok'] = summary['ok'] and bool(r['ok'])
        print('%s %s: %s' % ('PASS' if r['ok'] else 'FAIL', card, r['reason']))
    if not cards:
        print('NO_EXT_FC_CHANGES: nothing to verify')
    json.dump(summary, open(os.path.join(out_dir, 'summary.json'), 'w',
                           encoding='utf-8'), ensure_ascii=False, indent=2)
    return 0 if summary['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())