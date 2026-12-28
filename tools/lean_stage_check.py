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

LEAN-CLAIM-KEY v3 (2026-12-27): a judge record pins the claim signature, the
canonical claim type, the claim key over (type + sorted `#print axioms` set;
proof body excluded), the full Statement.lean, helper `.lean` sources and
Proof.lean; on a compiled verdict it also runs an independent `#print axioms`
probe and pins the raw output line and the canonical axiom set.  `axioms.txt`
is required for every S2 submission and is never trusted without the probe.
See docs/RULEBOOK-v0.3.md §Z and §AA.
Every new judge record carries `scope` naming the model family over which the
verdict is decidable; claims outside that family are not contracted by it.

Usage:
  python tools/lean_stage_check.py <card_id> <submission_dir> [--root .] [--lean]
                                   [--receipt out.json] [--self-test]
"""
import hashlib, json, os, re, shutil, subprocess, sys, tempfile

try:
    from canons.canon_lf_v1 import normalize as canon_lf_normalize
except Exception:  # imported from repository root
    from tools.canons.canon_lf_v1 import normalize as canon_lf_normalize
try:
    import judge_verdict_v4 as jv4
except Exception:
    try:
        from tools import judge_verdict_v4 as jv4
    except Exception:
        jv4 = None

ARGS = sys.argv[1:]
ROOT = '.'
if '--root' in ARGS:
    ROOT = ARGS[ARGS.index('--root') + 1]
USE_LEAN = '--lean' in ARGS
RECEIPT = ARGS[ARGS.index('--receipt') + 1] if '--receipt' in ARGS else None
CORE_AXIOMS = {'propext', 'Classical.choice', 'Quot.sound'}
LEAN_JUDGE_SCHEMA = 'aml-lean-judge/v3'
CLAIM_KEY_SCHEMA = 'aml-lean-claim-key/v1'
LEAN_VERDICT_SCOPE = (
    'decidable over the pinned Lean 4/Mathlib statement-and-proof model family '
    '(LEAN-CLAIM-KEY v3: Statement.lean + Proof.lean + core-three #print axioms probe); '
    'claims contracted to certificate scope'
)
PROBE_NAME = '__aml_axiom_probe__.lean'
AX_DEP_RE = re.compile(r"^\s*'([^']+)'\s+depends on axioms:\s*\[([^\]]*)\]\s*$")
AX_NONE_RE = re.compile(r"^\s*'([^']+)'\s+does not depend on any axioms\s*$")


def sha(s):
    return hashlib.sha256((s or '').encode('utf-8')).hexdigest()


def sha_bytes(b):
    return hashlib.sha256(b or b'').hexdigest()


def read_bytes(path):
    with open(path, 'rb') as f:
        return f.read()


def sha_canon_text(s):
    return sha_bytes(canon_lf_normalize((s or '').encode('utf-8')))


def sha_canon_file(path):
    return sha_bytes(canon_lf_normalize(read_bytes(path)))


def canon_axioms_hash(axioms):
    payload = json.dumps(sorted(set(axioms)), ensure_ascii=False, separators=(',', ':'))
    return sha(payload)


def claim_key_sha(type_sha, axioms):
    """Claim key = normalized theorem type + sorted axiom list; proof body excluded."""
    ax = sorted(set(axioms))
    payload = json.dumps({
        'schema': CLAIM_KEY_SCHEMA,
        'type_sha256': type_sha,
        'axioms': ax,
        'axioms_sha256': canon_axioms_hash(ax),
    }, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return sha(payload)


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


def theorem_identifier(pr, target):
    """Resolve `theorem <name> : <target>` to the name `#print axioms` needs.

    Handles a theorem inside `namespace ... end` blocks.  Returns None if there is
    no matching theorem.
    """
    pat = re.compile(
        r"^\s*theorem\s+([A-Za-z_][A-Za-z0-9_']*(?:\.[A-Za-z_][A-Za-z0-9_']*)*)"
        r"\s*:\s*%s\b" % re.escape(target), re.M)
    m = pat.search(pr)
    if not m:
        return None
    name = m.group(1)
    if '.' in name:
        return name
    stack = []
    for line in pr[:m.start()].splitlines():
        s = line.strip()
        nm = re.match(r"^namespace\s+([A-Za-z_][A-Za-z0-9_'.]*)\s*$", s)
        em = re.match(r"^end(?:\s+([A-Za-z_][A-Za-z0-9_'.]*))?\s*$", s)
        if nm:
            stack.append(nm.group(1))
        elif em and stack:
            if em.group(1):
                if stack[-1] == em.group(1) or stack[-1].endswith('.' + em.group(1)):
                    stack.pop()
            else:
                stack.pop()
    return '.'.join(stack + [name]) if stack else name


def probe_bytes(pr, qname):
    """Canonical bytes of the independent `#print axioms` probe.

    Proof.lean is copied with every pre-existing `#print axioms` line removed and a
    single `#print axioms <qname>` appended, then canon-lf-v1 normalized.  The probe
    is written to the submission/work directory and removed after the call.
    """
    lines = [line for line in pr.splitlines()
             if not re.match(r"^\s*#print axioms\b", line)]
    text = '\n'.join(lines).rstrip() + '\n\n#print axioms ' + qname + '\n'
    return canon_lf_normalize(text.encode('utf-8'))


def parse_axioms_output(text, expected_name=None):
    """Parse Lean `#print axioms` output.

    Returns (dict(name, axioms, line), None) on exactly one statement line, else
    (None, reason).  `axioms` is a sorted list of names; an empty list means
    `does not depend on any axioms`.
    """
    hits = []
    for raw in (text or '').splitlines():
        line = raw.rstrip('\r')
        m = AX_DEP_RE.match(line)
        if m:
            ax = [x.strip() for x in m.group(2).split(',') if x.strip()]
            hits.append((m.group(1), sorted(set(ax)), line.strip()))
            continue
        m = AX_NONE_RE.match(line)
        if m:
            hits.append((m.group(1), [], line.strip()))
    if expected_name is not None:
        hits = [h for h in hits if h[0] == expected_name]
        if len(hits) != 1:
            return None, 'expected one #print axioms line for %r, found %d' % (
                expected_name, len(hits))
    elif len(hits) != 1:
        return None, 'expected exactly one #print axioms line, found %d' % len(hits)
    return {'name': hits[0][0], 'axioms': hits[0][1], 'line': hits[0][2]}, None


def aux_sha(sub):
    """Hash of helper `.lean` sources (assumption surface around the target).

    Sorted manifest [[filename, canon-lf-v1 sha256], ...] over top-level .lean
    files excluding Statement.lean, Proof.lean, lakefile.lean and the probe file;
    sha256 of its canonical JSON (UTF-8, separators no spaces).
    """
    entries = []
    for name in sorted(os.listdir(sub)):
        p = os.path.join(sub, name)
        if (name.endswith('.lean') and name not in
                ('Statement.lean', 'Proof.lean', 'lakefile.lean', PROBE_NAME)
                and os.path.isfile(p)):
            entries.append([name, sha_canon_file(p)])
    payload = json.dumps(entries, ensure_ascii=False, separators=(',', ':'))
    return sha(payload)


def _axiom_probe_cmd(sub):
    lake = shutil.which('lake')
    lean = shutil.which('lean')
    if lake and os.path.isfile(os.path.join(sub, 'lakefile.lean')):
        return [lake, 'env', 'lean', PROBE_NAME], 'lake env lean ' + PROBE_NAME
    if lean:
        return [lean, PROBE_NAME], 'lean ' + PROBE_NAME
    return None, None


def run_axiom_probe(sub, qname, pr_text):
    """Compile and run the `#print axioms` probe in `sub`.

    -> (ok, info, None) where info is {'name','axioms','line','cmd'} on success, or
       (False, reason, None).  The probe file is always removed.
    """
    cmd, display = _axiom_probe_cmd(sub)
    if not cmd:
        return False, 'no Lean toolchain for axiom probe', None
    p = os.path.join(sub, PROBE_NAME)
    try:
        with open(p, 'wb') as f:
            f.write(probe_bytes(pr_text, qname))
        proc = subprocess.run(cmd, cwd=sub, capture_output=True, timeout=900)
    except Exception as ex:
        return False, '%s: %s' % (type(ex).__name__, ex), None
    finally:
        try:
            os.remove(p)
        except OSError:
            pass
    stdout = proc.stdout or b''
    stderr = proc.stderr or b''
    if proc.returncode != 0:
        tail = (stdout + stderr)[-400:].decode('utf-8', 'replace')
        return False, 'axiom probe exit %d: %s' % (proc.returncode, tail), None
    parsed, err = parse_axioms_output(stdout.decode('utf-8', 'replace'), expected_name=qname)
    if err:
        tail = stdout[-400:].decode('utf-8', 'replace')
        return False, err + '; stdout tail=' + tail, None
    parsed['cmd'] = display
    return True, parsed, None


def _judge_base(card, sub):
    r = {'card_id': card['card_id'], 'submission': sub, 's1': None, 's2': None,
         'state': 'ARTIFACT_OPEN', 'closure_allowed': False, 'verified_by': 'structure-only',
         'notes': [], 'lean_judge_schema': LEAN_JUDGE_SCHEMA,
         'scope': LEAN_VERDICT_SCOPE}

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
    r['lean_statement_sha256'] = sha_canon_file(st_p)
    claim = st[m.start():].split('#check', 1)[0].strip()
    r['lean_claim_sha256'] = sha_canon_text(claim)
    r['lean_aux_sha256'] = aux_sha(sub)
    # internal consistency: if the submitter pins the Lean target text, it must be the
    # text actually in the file. This cannot check semantic alignment with the OEIS
    # statement (that stays a human/reviewer judgement) -- it only stops the file from
    # being swapped after the hash was declared.
    body = st[m.end():]
    body = body.split('#check')[0]
    tsha = sha(body.strip())
    r['lean_target_sha256'] = tsha
    r['lean_claim_type_sha256'] = sha_canon_text(body.strip())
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
    qname = theorem_identifier(pr, name)
    if not qname:
        r['s2'] = {'pass': False, 'why': 'Proof.lean has no `theorem ... : %s` (it must prove the '
                                         'card target, not restate it)' % name}
        r['state'] = 'ARTIFACT_STATED' if origins_ok else 'ARTIFACT_OPEN'
        return r
    r['lean_proof_sha256'] = sha_canon_file(pr_p)
    r['lean_axiom_probe_sha256'] = sha_bytes(probe_bytes(pr, qname))
    if re.search(r'\bsorry\b|\bsorryAx\b|\badmit\b', pr):
        r['s2'] = {'pass': False, 'why': 'Proof.lean contains sorry/admit'}
        r['state'] = 'ARTIFACT_STATED' if origins_ok else 'ARTIFACT_OPEN'
        return r

    ax_p = os.path.join(sub, 'axioms.txt')
    if not os.path.isfile(ax_p):
        r['s2'] = {'pass': False, 'why': 'axioms.txt missing: #print axioms output is required '
                                         'for every S2 submission (LEAN-CLAIM-KEY v3)'}
        r['state'] = 'ARTIFACT_STATED' if origins_ok else 'ARTIFACT_OPEN'
        return r
    declared_ax, ax_err = parse_axioms_output(
        open(ax_p, encoding='utf-8', errors='replace').read())
    if ax_err:
        r['s2'] = {'pass': False, 'why': 'axioms.txt invalid: ' + ax_err}
        r['state'] = 'ARTIFACT_STATED' if origins_ok else 'ARTIFACT_OPEN'
        return r
    extra = set(declared_ax['axioms']) - CORE_AXIOMS
    if extra:
        r['s2'] = {'pass': False, 'why': 'axioms outside Lean core three: ' +
                                          ', '.join(sorted(extra))}
        r['state'] = 'ARTIFACT_STATED' if origins_ok else 'ARTIFACT_OPEN'
        return r
    r['notes'].append('axioms.txt parsed and restricted to the Lean core three')
    r['lean_claim_key_sha256'] = claim_key_sha(
        r['lean_claim_type_sha256'], declared_ax['axioms'])

    if USE_LEAN:
        ok, detail = lean_build(sub)
        if ok is True:
            probe_ok, probe_info, _ = run_axiom_probe(sub, qname, pr)
            if not probe_ok:
                r['s2'] = {'pass': False, 'why': 'axiom probe failed: ' + str(probe_info)}
                r['state'] = 'ARTIFACT_STATED' if origins_ok else 'ARTIFACT_OPEN'
                return r
            actual_ax = probe_info['axioms']
            extra = set(actual_ax) - CORE_AXIOMS
            if extra:
                r['s2'] = {'pass': False, 'why': 'Lean reported axioms outside core three: ' +
                                                  ', '.join(sorted(extra))}
                r['state'] = 'ARTIFACT_STATED' if origins_ok else 'ARTIFACT_OPEN'
                return r
            if sorted(actual_ax) != declared_ax['axioms']:
                r['s2'] = {'pass': False, 'why': 'axioms.txt disagrees with Lean #print axioms: '
                                                  'declared=%r actual=%r'
                                                  % (declared_ax['axioms'], sorted(actual_ax))}
                r['state'] = 'ARTIFACT_STATED' if origins_ok else 'ARTIFACT_OPEN'
                return r
            r['lean_axioms'] = sorted(actual_ax)
            r['lean_axioms_sha256'] = canon_axioms_hash(actual_ax)
            r['lean_axiom_output_sha256'] = sha(probe_info['line'])
            r['lean_axiom_cmd'] = probe_info['cmd']
            r['notes'].append('axioms probe verified by Lean; #print axioms output pinned')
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


def judge(card, sub):
    """Wrap the legacy v3 judge with aml-judge-verdict/v4 tri-state fields."""
    r = _judge_base(card, sub)
    if jv4 is not None:
        state = r.get('state')
        why = (((r.get('s1') or {}).get('why') or '') + ' ' +
               ((r.get('s2') or {}).get('why') or '')).lower()
        if state == 'CLOSED':
            jv4.attach(r, 'PASS')
        elif state == 'ARTIFACT_STATED':
            if any(tok in why for tok in ('sorry', 'axioms outside', 'axioms.txt invalid')):
                jv4.attach(r, 'FAIL')
            else:
                jv4.attach(r, 'UNDETERMINED', 'missing_certificate',
                           'supply compiled Proof.lean plus core-three #print axioms output and rerun')
        else:
            if any(tok in why for tok in ('no lean toolchain', 'toolchain unavailable', 'timed out', 'timeout')):
                jv4.attach(r, 'UNDETERMINED', 'missing_data')
            elif any(tok in why for tok in ('missing', 'no `def', 'no #check')):
                jv4.attach(r, 'UNDETERMINED', 'missing_certificate')
            else:
                jv4.attach(r, 'FAIL')
    return r


def self_test():
    """The judge must refuse S1-as-S2, missing axioms, and out-of-core axioms."""
    card = load_card('EXT-OEIS-0001')
    tmp = tempfile.mkdtemp(prefix='leanstage_')
    cases = []

    def mk(name, st=None, pr=None, ax=None, statement_sha256=None, lean_target_sha256=None,
           aux=None):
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
        if ax is not None:
            open(os.path.join(d, 'axioms.txt'), 'w').write(ax)
        if aux:
            open(os.path.join(d, 'Defs.lean'), 'w').write(aux)
        return d

    st_ok = 'def target : Prop := True\n#check target\n'
    good_pr = 'theorem proof : target := by\n  trivial\n'
    good_ax = "'proof' depends on axioms: [propext, Classical.choice, Quot.sound]\n"
    cases.append(('S1 only (no Proof.lean)', mk('s1', st_ok), 'ARTIFACT_STATED', False))
    cases.append(('S1 + sorry proof', mk('s2sorry', st_ok,
                                        'theorem proof : target := by\n  sorry\n'),
                  'ARTIFACT_STATED', False))
    cases.append(('S1 + proof, no toolchain', mk('s2ok', st_ok, good_pr, good_ax),
                  'ARTIFACT_STATED', False))
    cases.append(('S1 + proof, axioms.txt missing', mk('noax', st_ok, good_pr),
                  'ARTIFACT_STATED', False))
    cases.append(('S1 + proof, out-of-core axioms.txt', mk('extraax', st_ok, good_pr,
                  "'proof' depends on axioms: [propext, sorryAx]\n"),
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
        good = (r['state'] == want_state and r['closure_allowed'] == want_close
                and r.get('scope') == LEAN_VERDICT_SCOPE)
        # extra assertions for the axiom-pin refusals
        if label == 'S1 + proof, axioms.txt missing':
            good = good and r['s2'].get('pass') is False and 'axioms.txt missing' in r['s2'].get('why', '')
        if label == 'S1 + proof, out-of-core axioms.txt':
            good = good and r['s2'].get('pass') is False and 'outside Lean core' in r['s2'].get('why', '')
        if label == 'S1 + proof, no toolchain':
            good = good and r['lean_judge_schema'] == LEAN_JUDGE_SCHEMA and \
                len(r.get('lean_statement_sha256', '')) == 64 and \
                len(r.get('lean_claim_sha256', '')) == 64 and \
                len(r.get('lean_claim_type_sha256', '')) == 64 and \
                len(r.get('lean_claim_key_sha256', '')) == 64 and \
                len(r.get('lean_aux_sha256', '')) == 64 and \
                len(r.get('lean_proof_sha256', '')) == 64 and \
                len(r.get('lean_axiom_probe_sha256', '')) == 64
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

    # claim key: type + sorted axioms, proof body excluded; alternate proof shares key
    alt_pr = 'theorem proof : target := by\n  exact True.intro\n'
    d_alt = mk('altproof', st_ok, alt_pr, good_ax)
    r_alt = judge(card, d_alt)
    d_type = mk('alttype', 'def target : Prop := (1 = 1)\n#check target\n',
                good_pr, good_ax)
    r_type = judge(card, d_type)
    good_claim = (
        r.get('lean_claim_key_sha256') == r_alt.get('lean_claim_key_sha256')
        and r.get('lean_claim_type_sha256') == r_alt.get('lean_claim_type_sha256')
        and r.get('lean_proof_sha256') != r_alt.get('lean_proof_sha256')
        and r.get('lean_claim_key_sha256') != r_type.get('lean_claim_key_sha256')
        and r.get('lean_claim_key_sha256') == claim_key_sha(
            r.get('lean_claim_type_sha256'), sorted(CORE_AXIOMS))
    )
    ok_all = ok_all and good_claim
    print('%s  claim key excludes proof body and changes with type' %
          ('PASS' if good_claim else 'FAIL'))

    # parser and namespace resolution checks
    parsed, err = parse_axioms_output("'proof' depends on axioms: [propext, Quot.sound]\n")
    good_parse = (err is None and parsed['axioms'] == ['Quot.sound', 'propext'])
    parsed2, err2 = parse_axioms_output("'proof' does not depend on any axioms\n")
    good_parse = good_parse and err2 is None and parsed2['axioms'] == []
    good_parse = good_parse and canon_axioms_hash(['propext', 'Quot.sound']) == \
        sha('["Quot.sound","propext"]')
    ok_all = ok_all and good_parse
    print('%s  parser + canonical axiom hash' % ('PASS' if good_parse else 'FAIL'))
    ns_pr = 'namespace Foo\n\ntheorem proof : target := by\n  trivial\n\nend Foo\n'
    qn = theorem_identifier(ns_pr, 'target')
    good_ns = (qn == 'Foo.proof')
    ok_all = ok_all and good_ns
    print('%s  namespace theorem identifier -> %s' % ('PASS' if good_ns else 'FAIL', qn))
    pb = probe_bytes('theorem proof : target := by\n  trivial\n#print axioms proof\n', 'Foo.proof')
    good_pb = (b'#print axioms proof' not in pb and
               pb.endswith(b'#print axioms Foo.proof\n'))
    ok_all = ok_all and good_pb
    print('%s  probe strips old #print axioms lines' % ('PASS' if good_pb else 'FAIL'))
    # aux hash catches a hidden helper source and changes no target hash
    d_aux = mk('aux', st_ok, good_pr, good_ax)
    h0 = aux_sha(d_aux)
    open(os.path.join(d_aux, 'Defs.lean'), 'w').write('def helper : Prop := True\n')
    h1 = aux_sha(d_aux)
    good_aux = (h0 != h1)
    ok_all = ok_all and good_aux
    print('%s  aux hash changes when Defs.lean is added' % ('PASS' if good_aux else 'FAIL'))

    # full compiled path with a mocked Lean subprocess (no toolchain needed)
    orig_which, orig_run = shutil.which, subprocess.run
    orig_use = globals()['USE_LEAN']
    try:
        shutil.which = lambda name: '/usr/bin/' + name if name in ('lake', 'lean') else None
        d_cmd = os.path.join(tmp, 'cmd_s1')
        os.makedirs(d_cmd)
        open(os.path.join(d_cmd, 'Statement.lean'), 'w').write(st_ok)
        cmd_s1, _ = _lean_build_cmd(d_cmd)
        open(os.path.join(d_cmd, 'Proof.lean'), 'w').write(good_pr)
        cmd_s2, _ = _lean_build_cmd(d_cmd)
        open(os.path.join(d_cmd, 'lakefile.lean'), 'w').write('import Lake\n')
        cmd_lake, _ = _lean_build_cmd(d_cmd)
        good_cmd = (cmd_s1 and cmd_s1[-1] == 'Statement.lean'
                    and cmd_s2 and cmd_s2[-1] == 'Proof.lean'
                    and cmd_lake and cmd_lake[-1] == 'build')
        ok_all = ok_all and bool(good_cmd)
        print('%s  S1-only scaffold command      -> %s ; s2=%s ; lake=%s'
              % ('PASS' if good_cmd else 'FAIL', cmd_s1, cmd_s2, cmd_lake))

        class FakeProc:
            def __init__(self, rc, out):
                self.returncode = rc
                self.stdout = out
                self.stderr = b''

        def fake_run(cmd, cwd=None, capture_output=None, timeout=None, text=False):
            if cmd[-1] == PROBE_NAME:
                return FakeProc(0, b"'proof' depends on axioms: [propext, Classical.choice, "
                                   b"Quot.sound]\n")
            return FakeProc(0, b'')

        d_lean = mk('leanok', st_ok, good_pr, good_ax)
        open(os.path.join(d_lean, 'lakefile.lean'), 'w').write('import Lake\n')
        subprocess.run = fake_run
        globals()['USE_LEAN'] = True
        r = judge(card, d_lean)
        good_lean = (r['state'] == 'CLOSED' and r['closure_allowed'] is True
                     and r['verified_by'] == 'lean'
                     and r.get('lean_axioms') == ['Classical.choice', 'Quot.sound', 'propext']
                     and len(r.get('lean_axioms_sha256', '')) == 64
                     and len(r.get('lean_axiom_output_sha256', '')) == 64
                     and r.get('lean_axiom_cmd') == 'lake env lean ' + PROBE_NAME)
        ok_all = ok_all and good_lean
        print('%s  compiled path closes with axiom pin' % ('PASS' if good_lean else 'FAIL'))

        def fake_run_extra(cmd, cwd=None, capture_output=None, timeout=None, text=False):
            if cmd[-1] == PROBE_NAME:
                return FakeProc(0, b"'proof' depends on axioms: [propext, sorryAx]\n")
            return FakeProc(0, b'')

        d_bad = mk('leanbad', st_ok, good_pr, "'proof' depends on axioms: [propext]\n")
        open(os.path.join(d_bad, 'lakefile.lean'), 'w').write('import Lake\n')
        subprocess.run = fake_run_extra
        r = judge(card, d_bad)
        good_bad = (r['state'] == 'ARTIFACT_STATED' and r['closure_allowed'] is False
                    and r['s2'].get('pass') is False and 'outside core' in r['s2'].get('why', ''))
        ok_all = ok_all and good_bad
        print('%s  compiled path refuses extra axiom' % ('PASS' if good_bad else 'FAIL'))

        def fake_run_mismatch(cmd, cwd=None, capture_output=None, timeout=None, text=False):
            if cmd[-1] == PROBE_NAME:
                return FakeProc(0, b"'proof' depends on axioms: [propext, Classical.choice]\n")
            return FakeProc(0, b'')

        d_mm = mk('leanmm', st_ok, good_pr, "'proof' depends on axioms: [propext]\n")
        open(os.path.join(d_mm, 'lakefile.lean'), 'w').write('import Lake\n')
        subprocess.run = fake_run_mismatch
        r = judge(card, d_mm)
        good_mm = (r['state'] == 'ARTIFACT_STATED' and r['closure_allowed'] is False
                   and 'disagrees' in r['s2'].get('why', ''))
        ok_all = ok_all and good_mm
        print('%s  compiled path refuses axioms.txt mismatch' % ('PASS' if good_mm else 'FAIL'))
    finally:
        shutil.which, subprocess.run = orig_which, orig_run
        globals()['USE_LEAN'] = orig_use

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