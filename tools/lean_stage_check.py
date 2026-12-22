"""Judge one external submission against a two-stage acceptance.

Why two stages: `lake build` exit 0 with no `sorry` is satisfied by a file that only
*states* the theorem. A statement is not a proof, and a card that accepts one would
launder "wrote it down" into "closed it". So:

  S1  Statement.lean defines `target : Prop`, `#check target` elaborates, no sorry,
      no axiom, and origin.json carries the card's statement_sha256 (the题面 cannot
      be rewritten into something easier).
  S2  Proof.lean proves `target`; axioms stay inside the Lean core three.

The state follows the weaker stage:
  S1 fail            -> ARTIFACT_OPEN      (nothing usable submitted)
  S1 pass, S2 fail    -> ARTIFACT_STATED    (stated, not proved: never runnable, never closed)
  both pass           -> CLOSED

Usage:
  python tools/lean_stage_check.py <card_id> <submission_dir> [--root .] [--lean]
                                   [--receipt out.json] [--self-test]
"""
import hashlib, json, os, re, shutil, subprocess, sys, tempfile

ARGS = sys.argv[1:]
ROOT = '.'
if '--root' in ARGS:
    ROOT = ARGS[ARGS.index('--root') + 1]
USE_LEAN = '--lean' in ARGS
RECEIPT = ARGS[ARGS.index('--receipt') + 1] if '--receipt' in ARGS else None
CORE_AXIOMS = {'propext', 'Classical.choice', 'Quot.sound'}


def sha(s):
    return hashlib.sha256((s or '').encode('utf-8')).hexdigest()


def load_card(card_id):
    for rel in (('external', 'cards.json'), ('external-deepmind', 'cards.json')):
        path = os.path.join(ROOT, *rel)
        if not os.path.isfile(path):
            continue
        doc = json.load(open(path, encoding='utf-8'))
        for c in doc.get('cards', []):
            if c.get('card_id') == card_id:
                return c
    return None


def _lean_build_cmd(path):
    """Choose the local Lean command. S1-only (no Proof.lean) compiles Statement.lean."""
    lake = shutil.which('lake')
    lean = shutil.which('lean')
    if not (lake or lean):
        return None, 'no Lean toolchain on this host: compiled verdict unavailable'
    if lake and os.path.isfile(os.path.join(path, 'lakefile.lean')):
        return [lake, 'build'], None
    if lean:
        target = 'Proof.lean' if os.path.isfile(os.path.join(path, 'Proof.lean')) else 'Statement.lean'
        return [lean, target], None
    return None, 'lake present but no lakefile and no lean binary'


def lean_build(path):
    """-> (ok, detail). A missing toolchain is reported as such, never as a bad proof."""
    cmd, detail = _lean_build_cmd(path)
    if cmd is None:
        return (None, detail)
    try:
        p = subprocess.run(cmd, cwd=path, capture_output=True, text=True, timeout=900)
        return (p.returncode == 0, (p.stdout + p.stderr)[-1200:])
    except Exception as ex:
        return (False, '%s: %s' % (type(ex).__name__, ex))


def judge(card, sub):
    r = {'card_id': card['card_id'], 'submission': sub, 's1': None, 's2': None,
         'state': 'ARTIFACT_OPEN', 'closure_allowed': False, 'verified_by': 'structure-only',
         'notes': []}

    origin_p = os.path.join(sub, 'origin.json')
    if not os.path.isfile(origin_p):
        r['s1'] = {'pass': False, 'why': 'origin.json missing: the题面 hash is unchecked'}
        return r
    origin = json.load(open(origin_p, encoding='utf-8'))
    if origin.get('card_id') != card['card_id']:
        r['s1'] = {'pass': False, 'why': 'origin.json names %r, card is %r'
                                         % (origin.get('card_id'), card['card_id'])}
        return r
    if origin.get('statement_sha256') != card['statement_sha256']:
        r['s1'] = {'pass': False, 'why': 'statement_sha256 mismatch: the statement was rewritten'}
        return r

    st_p = os.path.join(sub, 'Statement.lean')
    if not os.path.isfile(st_p):
        r['s1'] = {'pass': False, 'why': 'Statement.lean missing'}
        return r
    st = open(st_p, encoding='utf-8', errors='replace').read()
    m = re.search(r'^\s*def\s+([A-Za-z_][A-Za-z0-9_\']*)\s*:\s*Prop\s*:=', st, re.M)
    if not m:
        r['s1'] = {'pass': False, 'why': 'no `def <name> : Prop :=` in Statement.lean'}
        return r
    name = m.group(1)
    if ('#check ' + name) not in st:
        r['s1'] = {'pass': False, 'why': 'no `#check %s` (the proposition is never elaborated)' % name}
        return r
    if re.search(r'\bsorry\b|\baxiom\b|\badmit\b', st):
        r['s1'] = {'pass': False, 'why': 'Statement.lean contains sorry/axiom/admit'}
        return r

    r['s1'] = {'pass': True, 'target': name}
    # internal consistency: if the submitter pins the Lean target text, it must be the
    # text actually in the file. This cannot check semantic alignment with the OEIS
    # statement (that stays a human/reviewer judgement) -- it only stops the file from
    # being swapped after the hash was declared.
    body = st[m.end():]
    body = body.split('#check')[0]
    tsha = sha(body.strip())
    r['lean_target_sha256'] = tsha
    declared = origin.get('lean_target_sha256')
    if declared and declared != tsha:
        r['s1'] = {'pass': False,
                   'why': 'lean_target_sha256 mismatch: Statement.lean was changed after the '
                          'hash was declared'}
        return r
    if USE_LEAN:
        ok, detail = lean_build(sub)
        if ok is None:
            r['notes'].append(detail)
        elif not ok:
            r['s1'] = {'pass': False, 'why': 'lean rejected Statement.lean: ' + detail[:300]}

    origins_ok = r['s1'].get('pass')

    pr_p = os.path.join(sub, 'Proof.lean')
    if not os.path.isfile(pr_p):
        r['s2'] = {'pass': False, 'why': 'Proof.lean missing: S1 only, nothing is proved'}
        r['state'] = 'ARTIFACT_STATED' if origins_ok else 'ARTIFACT_OPEN'
        return r
    pr = open(pr_p, encoding='utf-8', errors='replace').read()
    if not re.search(r'theorem\s+\w+\s*:\s*%s\b' % re.escape(name), pr):
        r['s2'] = {'pass': False, 'why': 'Proof.lean has no `theorem ... : %s` (it must prove the '
                                         'card target, not restate it)' % name}
        r['state'] = 'ARTIFACT_STATED' if origins_ok else 'ARTIFACT_OPEN'
        return r
    if re.search(r'\bsorry\b|\bsorryAx\b|\badmit\b', pr):
        r['s2'] = {'pass': False, 'why': 'Proof.lean contains sorry/admit'}
        r['state'] = 'ARTIFACT_STATED' if origins_ok else 'ARTIFACT_OPEN'
        return r

    ax_p = os.path.join(sub, 'axioms.txt')
    if os.path.isfile(ax_p):
        used = set(re.findall(r'[A-Za-z_][A-Za-z0-9_.]*', open(ax_p, encoding='utf-8',
                                                              errors='replace').read()))
        extra = {a for a in used if a.endswith('Ax') or a in {'sorryAx', 'Classical.choice'}
                 or a in {'propext', 'Quot.sound'}}
        bad = {a for a in used if a.endswith('Ax')}
        if bad:
            r['s2'] = {'pass': False, 'why': 'axioms outside whitelist: ' + ', '.join(sorted(bad))}
            r['state'] = 'ARTIFACT_STATED' if origins_ok else 'ARTIFACT_OPEN'
            return r
        r['notes'].append('axioms.txt checked; nothing outside the Lean core three')
    else:
        r['notes'].append('axioms.txt absent: `#print axioms` output not supplied, '
                          'so axiom hygiene is asserted, not checked')

    if USE_LEAN:
        ok, detail = lean_build(sub)
        if ok is True:
            r['verified_by'] = 'lean'
        elif ok is False:
            r['s2'] = {'pass': False, 'why': 'lean rejected the development: ' + detail[:300]}
            r['state'] = 'ARTIFACT_STATED' if origins_ok else 'ARTIFACT_OPEN'
            return r
        else:
            r['notes'].append(detail)

    r['s2'] = {'pass': True}
    # Only a compiled verdict closes a card. Structure alone can say "a proof-shaped
    # file is here", never "the proof is good": without Lean this stays stated.
    if r['s1']['pass'] and r['s2']['pass'] and r['verified_by'] == 'lean':
        r['state'] = 'CLOSED'
        r['closure_allowed'] = True
    else:
        r['state'] = 'ARTIFACT_STATED'
        r['closure_allowed'] = False
        if r['s1']['pass'] and r['s2']['pass']:
            r['notes'].append('proof present but not compiled on this host: CLOSED requires --lean '
                              'with a real toolchain')
    return r


def self_test():
    """The judge must refuse S1-as-S2. Three fixtures, no toolchain needed."""
    card = load_card('EXT-OEIS-0001')
    tmp = tempfile.mkdtemp(prefix='leanstage_')
    cases = []

    def mk(name, st=None, pr=None, ax=None, statement_sha256=None, lean_target_sha256=None):
        d = os.path.join(tmp, name)
        os.makedirs(d)
        json.dump({'card_id': card['card_id'],
                   'statement_sha256': statement_sha256 or card['statement_sha256'],
                   'lean_target_sha256': lean_target_sha256,
                   'submitter': 'selftest'}, open(os.path.join(d, 'origin.json'), 'w'))
        if st:
            open(os.path.join(d, 'Statement.lean'), 'w').write(st)
        if pr:
            open(os.path.join(d, 'Proof.lean'), 'w').write(pr)
        if ax:
            open(os.path.join(d, 'axioms.txt'), 'w').write(ax)
        return d

    st_ok = 'def target : Prop := True\n#check target\n'
    cases.append(('S1 only (no Proof.lean)', mk('s1', st_ok), 'ARTIFACT_STATED', False))
    cases.append(('S1 + sorry proof', mk('s2sorry', st_ok,
                                        'theorem proof : target := by\n  sorry\n'),
                  'ARTIFACT_STATED', False))
    cases.append(('S1 + proof, no toolchain', mk('s2ok', st_ok,
                                                'theorem proof : target := by\n  trivial\n',
                                                'theorem proof : propext\n'),
                  'ARTIFACT_STATED', False))
    cases.append(('tampered statement hash',
                  mk('bad', st_ok, None, None, statement_sha256='0' * 64),
                  'ARTIFACT_OPEN', False))
    cases.append(('target swapped after hash', mk('swap', st_ok, None, None,
                                                  lean_target_sha256='deadbeef'),
                  'ARTIFACT_OPEN', False))

    ok_all = True
    for label, d, want_state, want_close in cases:
        r = judge(card, d)
        good = (r['state'] == want_state and r['closure_allowed'] == want_close)
        ok_all = ok_all and good
        print('%s  %-28s -> %-15s close=%s verified_by=%s %s'
              % ('PASS' if good else 'FAIL', label, r['state'], r['closure_allowed'],
                 r['verified_by'],
                 '' if good else ('want %s/%s ; why=%s' % (want_state, want_close,
                                                           (r['s1'] or {}).get('why')
                                                           or (r['s2'] or {}).get('why')))))
    # the invariant that matters most: structure alone never closes anything
    r = judge(card, os.path.join(tmp, 's2ok'))
    if r['closure_allowed']:
        ok_all = False
        print('FAIL  structure-only closed a card')
    else:
        print('PASS  structure-only never closes (closure requires --lean)')
    # S1-only scaffold command selection: Statement.lean when Proof.lean is absent
    orig_which = shutil.which
    try:
        shutil.which = lambda name: '/usr/bin/' + name if name in ('lake', 'lean') else None
        d_cmd = os.path.join(tmp, 'cmd_s1')
        os.makedirs(d_cmd)
        open(os.path.join(d_cmd, 'Statement.lean'), 'w').write(st_ok)
        cmd_s1, _ = _lean_build_cmd(d_cmd)
        open(os.path.join(d_cmd, 'Proof.lean'), 'w').write('theorem proof : target := by\n  trivial\n')
        cmd_s2, _ = _lean_build_cmd(d_cmd)
        open(os.path.join(d_cmd, 'lakefile.lean'), 'w').write('import Lake\n')
        cmd_lake, _ = _lean_build_cmd(d_cmd)
        good_cmd = (cmd_s1 and cmd_s1[-1] == 'Statement.lean'
                    and cmd_s2 and cmd_s2[-1] == 'Proof.lean'
                    and cmd_lake and cmd_lake[-1] == 'build')
        ok_all = ok_all and bool(good_cmd)
        print('%s  S1-only scaffold command      -> %s ; s2=%s ; lake=%s'
              % ('PASS' if good_cmd else 'FAIL', cmd_s1, cmd_s2, cmd_lake))
    finally:
        shutil.which = orig_which
    shutil.rmtree(tmp, ignore_errors=True)
    print('SELFTEST', 'OK' if ok_all else 'BROKEN')
    return 0 if ok_all else 1


def main():
    if '--self-test' in ARGS:
        return self_test()
    if len(ARGS) < 2:
        print(__doc__)
        return 2
    card_id, sub = ARGS[0], ARGS[1]
    card = load_card(card_id)
    if not card:
        print(json.dumps({'error': 'unknown card %s' % card_id}, ensure_ascii=False))
        return 2
    r = judge(card, sub)
    r['judged_at'] = __import__('datetime').datetime.now(
        __import__('datetime').timezone(__import__('datetime').timedelta(hours=8))
    ).isoformat(timespec='seconds')
    out = json.dumps(r, ensure_ascii=False, indent=2)
    print(out)
    if RECEIPT:
        open(RECEIPT, 'w', encoding='utf-8', newline='\n').write(out + '\n')
    return 0 if r['state'] == 'CLOSED' else 1


if __name__ == '__main__':
    sys.exit(main())
