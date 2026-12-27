"""Build the DeepMind Formal Conjectures S2 index (pointers + acceptance, no mirror).

Input : external-deepmind/source-extract.json  (100 pinned statements from DeepMind)
Output: external-deepmind/cards.json           (index; single source of truth)
        external-deepmind/INDEX.md
        external-deepmind/LICENSE.md
        external-deepmind/NOTICE.md
        external-deepmind/cards/<card_id>.json (derived, one per card)
        external-deepmind/pages/<card_id>.md   (derived, one per card)

Rules enforced here (and poison-tested by --poison):
  * commit pin is a 40-hex sha and retrieved_at is present;
  * every card is @[category research solved] with no formal_proof attribute;
  * statement_sha256 equals sha256(lean_statement) -- no rewritten statement;
  * fidelity is strict | human-required; strict requires a non-empty docstring;
  * one declaration and one source file per card, no duplicates;
  * S2 is the only order: the statement is supplied upstream (S1 not an order).

Usage:
  python tools/build_external_deepmind.py <root> [--check] [--poison]
"""
import copy, hashlib, json, os, re, shutil, sys, tempfile

try:
    from canons.canon_lf_v1 import normalize as _canon_lf
except Exception:  # imported from repository root
    from tools.canons.canon_lf_v1 import normalize as _canon_lf

ARGS = [a for a in sys.argv[1:] if not a.startswith('--')]
ROOT = ARGS[0] if ARGS else '.'
CHECK = '--check' in sys.argv
POISON = '--poison' in sys.argv
BASE = os.path.join(ROOT, 'external-deepmind')
SRC = os.path.join(BASE, 'source-extract.json')
SUBMISSIONS = os.path.join(ROOT, 'submissions')
EXPECTED_CARDS = 100
ALLOWED_FIDELITY = ('strict', 'human-required')
LEAN_JUDGE_SCHEMA = 'aml-lean-judge/v3'
CLAIM_KEY_SCHEMA = 'aml-lean-claim-key/v1'
CORE_AXIOMS = {'propext', 'Classical.choice', 'Quot.sound'}
LEGACY_LEAN_GRANDFATHER = {
    'EXT-FC-0040', 'EXT-FC-0066', 'EXT-FC-0077',
    'EXT-FC-0074', 'EXT-FC-0075', 'EXT-FC-0089', 'EXT-FC-0090',
}
PROBE_NAME = '__aml_axiom_probe__.lean'
AX_DEP_RE = re.compile(r"^\s*'([^']+)'\s+depends on axioms:\s*\[([^\]]*)\]\s*$")
AX_NONE_RE = re.compile(r"^\s*'([^']+)'\s+does not depend on any axioms\s*$")
HEX64_RE = re.compile(r'^[0-9a-f]{64}$')


def _sha_bytes(b):
    return hashlib.sha256(b or b'').hexdigest()


def _sha_canon_file(path):
    with open(path, 'rb') as f:
        return _sha_bytes(_canon_lf(f.read()))


def _canon_axioms_hash(axioms):
    return sha(json.dumps(sorted(set(axioms)), ensure_ascii=False, separators=(',', ':')))


def _claim_key_sha(type_sha, axioms):
    ax = sorted(set(axioms))
    payload = json.dumps({
        'schema': CLAIM_KEY_SCHEMA,
        'type_sha256': type_sha,
        'axioms': ax,
        'axioms_sha256': _canon_axioms_hash(ax),
    }, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return sha(payload)


def _theorem_identifier(pr, target):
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


def _probe_bytes(pr, qname):
    lines = [line for line in pr.splitlines()
             if not re.match(r"^\s*#print axioms\b", line)]
    text = '\n'.join(lines).rstrip() + '\n\n#print axioms ' + qname + '\n'
    return _canon_lf(text.encode('utf-8'))


def _aux_sha(sub):
    entries = []
    for name in sorted(os.listdir(sub)):
        p = os.path.join(sub, name)
        if (name.endswith('.lean') and name not in
                ('Statement.lean', 'Proof.lean', 'lakefile.lean', PROBE_NAME)
                and os.path.isfile(p)):
            entries.append([name, _sha_canon_file(p)])
    return sha(json.dumps(entries, ensure_ascii=False, separators=(',', ':')))


def _parse_axioms_text(text):
    hits = []
    for raw in (text or '').splitlines():
        line = raw.rstrip('\r')
        m = AX_DEP_RE.match(line)
        if m:
            hits.append(sorted(set(x.strip() for x in m.group(2).split(',') if x.strip())))
            continue
        m = AX_NONE_RE.match(line)
        if m:
            hits.append([])
    if len(hits) != 1:
        return None
    return hits[0]


def _validate_v2_pins(judge, rec, st_text, target):
    """Independently recompute the LEAN-CLAIM-KEY v3 fields from submission bytes."""
    for k in ('lean_statement_sha256', 'lean_claim_sha256',
              'lean_claim_type_sha256', 'lean_aux_sha256'):
        if not isinstance(judge.get(k), str) or not HEX64_RE.match(judge.get(k) or ''):
            return False, 'judge.%s missing or not 64-hex' % k, None
    st_path = rec.get('statement_path')
    if _sha_canon_file(st_path) != judge.get('lean_statement_sha256'):
        return False, 'lean_statement_sha256 mismatch (Statement.lean changed)', None
    m = re.search(r'^\s*def\s+([A-Za-z_][A-Za-z0-9_\']*)\s*:\s*Prop\s*:=', st_text, re.M)
    end = st_text.find('#check', m.end())
    claim = st_text[m.start():(end if end != -1 else len(st_text))].strip()
    claim_sha = _sha_bytes(_canon_lf(claim.encode('utf-8')))
    if claim_sha != judge.get('lean_claim_sha256'):
        return False, 'lean_claim_sha256 mismatch (claim signature drifted)', None
    type_text = st_text[m.end():(end if end != -1 else len(st_text))].strip()
    type_sha = _sha_bytes(_canon_lf(type_text.encode('utf-8')))
    if type_sha != judge.get('lean_claim_type_sha256'):
        return False, 'lean_claim_type_sha256 mismatch (claim type drifted)', None
    sub = os.path.dirname(st_path)
    if _aux_sha(sub) != judge.get('lean_aux_sha256'):
        return False, 'lean_aux_sha256 mismatch (helper .lean sources drifted)', None
    pins = {
        'lean_judge_schema': LEAN_JUDGE_SCHEMA,
        'lean_statement_sha256': judge['lean_statement_sha256'],
        'lean_claim_sha256': judge['lean_claim_sha256'],
        'lean_claim_type_sha256': judge['lean_claim_type_sha256'],
        'lean_aux_sha256': judge['lean_aux_sha256'],
    }
    pr_path = os.path.join(sub, 'Proof.lean')
    closed = judge.get('state') == 'CLOSED'
    if os.path.isfile(pr_path):
        pr_text = open(pr_path, encoding='utf-8', errors='replace').read()
        qname = _theorem_identifier(pr_text, target)
        if not qname:
            return False, 'Proof.lean has no theorem for target %s' % target, None
        if closed or judge.get('lean_proof_sha256'):
            for k in ('lean_proof_sha256', 'lean_axiom_probe_sha256'):
                if not isinstance(judge.get(k), str) or not HEX64_RE.match(judge.get(k) or ''):
                    return False, 'judge.%s missing or not 64-hex' % k, None
            if _sha_canon_file(pr_path) != judge.get('lean_proof_sha256'):
                return False, 'lean_proof_sha256 mismatch (Proof.lean changed)', None
            if _sha_bytes(_probe_bytes(pr_text, qname)) != judge.get('lean_axiom_probe_sha256'):
                return False, 'lean_axiom_probe_sha256 mismatch (probe input drifted)', None
            pins.update({
                'lean_proof_sha256': judge['lean_proof_sha256'],
                'lean_axiom_probe_sha256': judge['lean_axiom_probe_sha256'],
            })
        if closed or judge.get('lean_axioms') is not None:
            for k in ('lean_axioms_sha256', 'lean_axiom_output_sha256',
                      'lean_claim_key_sha256'):
                if not isinstance(judge.get(k), str) or not HEX64_RE.match(judge.get(k) or ''):
                    return False, 'judge.%s missing or not 64-hex' % k, None
            ax = judge.get('lean_axioms')
            if not isinstance(ax, list) or not all(isinstance(a, str) for a in ax):
                return False, 'judge.lean_axioms missing or not a string list', None
            if sorted(ax) != ax or len(set(ax)) != len(ax):
                return False, 'judge.lean_axioms must be a sorted duplicate-free list', None
            extra = set(ax) - CORE_AXIOMS
            if extra:
                return False, 'judge.lean_axioms outside Lean core three: %s' % ', '.join(sorted(extra)), None
            if _canon_axioms_hash(ax) != judge.get('lean_axioms_sha256'):
                return False, 'lean_axioms_sha256 mismatch (canonical axiom set drifted)', None
            if _claim_key_sha(type_sha, ax) != judge.get('lean_claim_key_sha256'):
                return False, 'lean_claim_key_sha256 mismatch (claim key drifted)', None
            ax_txt = os.path.join(sub, 'axioms.txt')
            if not os.path.isfile(ax_txt):
                return False, 'axioms.txt missing for v3 proof', None
            declared = _parse_axioms_text(open(ax_txt, encoding='utf-8', errors='replace').read())
            if declared is None or declared != ax:
                return False, 'axioms.txt disagrees with judge.lean_axioms', None
            cmd = judge.get('lean_axiom_cmd')
            if cmd not in ('lake env lean ' + PROBE_NAME, 'lean ' + PROBE_NAME):
                return False, 'lean_axiom_cmd missing or not a canonical probe command', None
            pins.update({
                'lean_axioms': ax,
                'lean_axioms_sha256': judge['lean_axioms_sha256'],
                'lean_claim_key_sha256': judge['lean_claim_key_sha256'],
                'lean_axiom_output_sha256': judge['lean_axiom_output_sha256'],
            })
        elif closed:
            return False, 'judge.lean_axioms missing for v3 CLOSED record', None
    elif closed or judge.get('lean_proof_sha256'):
        return False, 'Proof.lean missing for a v3 CLOSED record', None
    return True, None, pins


def sha(s):
    return hashlib.sha256((s or '').encode('utf-8')).hexdigest()


def validate_extract(doc):
    """Return a list of human-readable errors. An empty list means admissible intake."""
    errs = []
    if not isinstance(doc, dict) or doc.get('schema') != 'aml-deepmind-s2-intake/v1':
        return ['schema must be aml-deepmind-s2-intake/v1']
    up = doc.get('upstream') or {}
    commit = up.get('commit_sha') or ''
    if len(commit) != 40 or any(c not in '0123456789abcdef' for c in commit):
        errs.append('upstream.commit_sha must be a pinned 40-hex commit sha')
    if not up.get('retrieved_at'):
        errs.append('upstream.retrieved_at missing (a pointer without a date is not provenance)')
    if up.get('license') != 'Apache-2.0' or not up.get('license_url'):
        errs.append('upstream license must be declared with a license_url')
    if not up.get('repo') or not up.get('subset_file'):
        errs.append('upstream repo/subset_file missing')
    cards = doc.get('cards')
    if not isinstance(cards, list):
        return errs + ['cards must be a list']
    if len(cards) != EXPECTED_CARDS:
        errs.append('expected exactly %d cards, got %d' % (EXPECTED_CARDS, len(cards)))
    sel = doc.get('selection') or {}
    if sel.get('selected') != len(cards):
        errs.append('selection.selected does not equal len(cards)')
    seen_decl, seen_path = set(), set()
    for i, c in enumerate(cards, 1):
        tag = 'card[%d]' % i
        decl = c.get('decl')
        path = c.get('source_path')
        if not decl:
            errs.append('%s: decl missing' % tag)
        elif decl in seen_decl:
            errs.append('%s: duplicate decl %s' % (tag, decl))
        seen_decl.add(decl)
        if not path:
            errs.append('%s: source_path missing' % tag)
        elif path in seen_path:
            errs.append('%s: duplicate source_path %s' % (tag, path))
        seen_path.add(path)
        cat = c.get('category_attr') or ''
        if 'category research solved' not in cat:
            errs.append('%s: not @[category research solved] (open problems are not S2 orders)' % tag)
        if c.get('formal_proof') is not False:
            errs.append('%s: formal_proof must be false (an already formalised statement is not S2 work)' % tag)
        stmt = c.get('lean_statement') or ''
        if not stmt.startswith(('theorem ', 'lemma ')):
            errs.append('%s: lean_statement must be a theorem/lemma signature' % tag)
        if ':=' in stmt:
            errs.append('%s: lean_statement must stop before := (signature only)' % tag)
        if c.get('statement_sha256') != sha(stmt):
            errs.append('%s: statement_sha256 mismatch (statement was edited or hash stale)' % tag)
        fid = c.get('fidelity')
        if fid not in ALLOWED_FIDELITY:
            errs.append('%s: fidelity must be one of %s' % (tag, ALLOWED_FIDELITY))
        docstr = (c.get('docstring') or '').strip()
        if fid == 'strict':
            if len(docstr) < 20 or '/--' not in docstr:
                errs.append('%s: strict fidelity needs a real upstream docstring' % tag)
            low = docstr.lower()
            if any(bad in low for bad in ('todo', 'not formalised', 'omitted')):
                errs.append('%s: strict fidelity refused on an ambiguous docstring' % tag)
        if not docstr:
            errs.append('%s: docstring missing; mark human-required if genuinely absent' % tag)
        if not (c.get('fidelity_note') or '').strip():
            errs.append('%s: fidelity_note missing' % tag)
        if not (isinstance(c.get('line_start'), int) and isinstance(c.get('line_end'), int)
                and 1 <= c['line_start'] <= c['line_end']):
            errs.append('%s: line range invalid' % tag)
    return errs


def build_cards(doc):
    up = doc['upstream']
    commit = up['commit_sha']
    out = []
    for i, c in enumerate(doc['cards'], 1):
        cid = 'EXT-FC-%04d' % i
        line_range = 'L%d-L%d' % (c['line_start'], c['line_end'])
        url = ('https://github.com/%s/blob/%s/%s#L%d-L%d'
               % (up['repo'], commit, c['source_path'], c['line_start'], c['line_end']))
        s1 = ('S1 不是本卡的订单：目标陈述由上游 DeepMind 在钉死提交里给出，'
              '本卡逐字保存于 source_text_verbatim.lean_statement（sha256=%s）。'
              '提交方不得改写目标；S2 提交若附带 Statement.lean，其中的 target 必须表达同一命题。'
              % c['statement_sha256'])
        s2 = ('提交 Proof.lean：给出 `theorem proof : target := by ...` 的完整证明，'
              '其中 target 是由本卡钉死的 DeepMind 目标命题（不得改写；statement_sha256 见卡）。'
              '`lake build` exit 0；`#print axioms proof` 只含 propext / Classical.choice / Quot.sound；'
              '不得出现 sorryAx。严禁以只写陈述或只做包装的提交冒充本阶段；只有编译通过的判定才闭合。')
        if c.get('s2_predicate_note'):
            s2 = s2 + c['s2_predicate_note']
        card = {
            'card_id': cid,
            'kind': 'external',
            'state': 'ARTIFACT_OPEN',
            'acceptance_mode': 'lean_build',
            'order_stage': 'S2',
            's2_only': True,
            'stage_progress': 'S1-UPSTREAM',
            'origin': {
                'source': 'Google DeepMind Formal Conjectures',
                'source_id': c['decl'],
                'url': url,
                'retrieved_at': up['retrieved_at'],
                'revision': commit,
                'commit_sha': commit,
                'source_path': c['source_path'],
                'line_range': line_range,
                'license': up['license'],
                'license_url': up['license_url'],
                'attribution': up['attribution'],
            },
            'source_text_verbatim': {
                'lean_statement': c['lean_statement'],
                'docstring': c['docstring'],
                'category_attr': c['category_attr'],
                'source_path': c['source_path'],
                'line_range': line_range,
            },
            'statement_en': c['lean_statement'],
            'statement_mode': 'verbatim_upstream_signature',
            'statement_mode_note': ('Copied verbatim from the pinned upstream file; no rewrite. '
                                    'Source statement is supplied upstream, so only S2 is an order.'),
            'statement_sha256': c['statement_sha256'],
            'claim_status': 'deepmind_research_solved_no_formal_proof',
            'claim_status_note': ('Upstream marks this declaration @[category research solved] and carries '
                                  'no formal_proof attribute at the pinned commit. Our task is the Lean 4 proof, '
                                  'nothing more.'),
            'fidelity': c['fidelity'],
            'fidelity_note': c['fidelity_note'],
            'milestones': [
                {'stage': 'S1', 'name': 'statement (supplied upstream)', 'predicate': s1,
                 'sha256': sha(s1), 'effort_min': 0, 'upstream_satisfied': True},
                {'stage': 'S2', 'name': 'proof', 'predicate': s2, 'sha256': sha(s2), 'effort_min': 90},
            ],
            'parent_slot': None,
            'closure_admissible': False,
            'missing': ['S2 proof not submitted (statement supplied upstream at pinned commit)'],
        }
        out.append(card)
    return out


def _read_json(path):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f), None
    except OSError as ex:
        return None, '%s unreadable: %s' % (path, ex)
    except ValueError as ex:
        return None, '%s invalid JSON: %s' % (path, ex)


def _lean_target_from_statement(text):
    """Recompute the declared target body hash without importing Lean.

    Mirrors tools/lean_stage_check.py: a single `def <name> : Prop :=` and
    `#check <name>`; the target body is everything after the definition marker
    up to the first `#check`, stripped.  This is an independent second
    calculation against judge.lean_target_sha256.
    """
    m = re.search(r'^\s*def\s+([A-Za-z_][A-Za-z0-9_\']*)\s*:\s*Prop\s*:=', text, re.M)
    if not m:
        return None, 'Statement.lean has no `def <name> : Prop :=`'
    name = m.group(1)
    if ('#check ' + name) not in text:
        return None, 'Statement.lean has no `#check %s`' % name
    if re.search(r'\bsorry\b|\baxiom\b|\badmit\b', text):
        return None, 'Statement.lean contains sorry/axiom/admit'
    body = text[m.end():].split('#check')[0]
    return sha(body.strip()), None


def load_overlays(root):
    """Scan submissions/<CARD_ID>/ for S2 closure evidence.

    Canonical receipt is judge.json.  The existing EXT-FC-0075 submission used
    the judge's original filename acceptance_check_output.json (same schema),
    so that legacy name is accepted when judge.json is absent.  Every record is
    returned even if malformed; apply_overlays turns failures into an explicit
    overlay_refusal on the card (never a silent keep-open).
    """
    subs = os.path.join(root, 'submissions')
    out = {}
    if not os.path.isdir(subs):
        return out
    for name in sorted(os.listdir(subs)):
        if not name.startswith('EXT-FC-'):
            continue
        d = os.path.join(subs, name)
        if not os.path.isdir(d):
            continue
        rec = {'dir': name, 'origin': None, 'judge': None, 'judge_file': None,
               'errors': []}
        origin_p = os.path.join(d, 'origin.json')
        origin, err = _read_json(origin_p)
        if err:
            rec['errors'].append(err)
        else:
            rec['origin'] = origin
        judge_p = os.path.join(d, 'judge.json')
        judge_file = 'judge.json'
        if not os.path.isfile(judge_p):
            judge_p = os.path.join(d, 'acceptance_check_output.json')
            judge_file = 'acceptance_check_output.json'
        judge, err = _read_json(judge_p)
        if err:
            rec['errors'].append(err)
        else:
            rec['judge'] = judge
            rec['judge_file'] = judge_file
        rec['statement_path'] = os.path.join(d, 'Statement.lean')
        out[name] = rec
    return out


def _overlay_decision(card, rec):
    """Return (ok, reason, closure_record).

    CLOSED needs verified_by=lean and yields a closure record. ARTIFACT_STATED is
    accepted as a zero-credit S1-only receipt (closure=None) and checked by the
    Lean-tool CI track. Anything else stays an explicit overlay_refusal.
    """
    if rec.get('errors'):
        return False, '; '.join(rec['errors']), None
    origin = rec.get('origin')
    judge = rec.get('judge')
    if not isinstance(origin, dict):
        return False, 'origin.json is not an object', None
    if not isinstance(judge, dict):
        return False, 'judge.json is not an object', None
    state = judge.get('state')
    if state == 'CLOSED':
        if judge.get('closure_allowed') is not True:
            return False, 'judge.closure_allowed is not true', None
        if judge.get('verified_by') != 'lean':
            return False, "judge.verified_by=%r != lean (structure-only never closes)" % (
                judge.get('verified_by'),), None
    elif state == 'ARTIFACT_STATED':
        s1 = judge.get('s1') or {}
        s2 = judge.get('s2') or {}
        if judge.get('closure_allowed') is not False:
            return False, 'ARTIFACT_STATED requires closure_allowed=false', None
        if judge.get('verified_by') != 'structure-only':
            return False, 'ARTIFACT_STATED verified_by=%r != structure-only' % (
                judge.get('verified_by'),), None
        if s1.get('pass') is not True or s2.get('pass') is not False:
            return False, 'ARTIFACT_STATED requires s1.pass=true and s2.pass=false', None
    else:
        return False, 'judge.state=%r not in (CLOSED, ARTIFACT_STATED)' % (state,), None
    cid = card.get('card_id')
    dirname = rec['dir']
    if not (origin.get('card_id') == dirname == judge.get('card_id') == cid):
        return False, ('card_id four-way mismatch: dir=%r origin=%r judge=%r card=%r'
                       % (dirname, origin.get('card_id'), judge.get('card_id'), cid)), None
    if origin.get('statement_sha256') != card.get('statement_sha256'):
        return False, 'origin.statement_sha256 != card.statement_sha256 (statement rewritten)', None
    st_path = rec.get('statement_path')
    if not os.path.isfile(st_path):
        return False, 'Statement.lean missing', None
    try:
        st_text = open(st_path, encoding='utf-8', errors='replace').read()
    except OSError as ex:
        return False, 'Statement.lean unreadable: %s' % ex, None
    computed, err = _lean_target_from_statement(st_text)
    if err:
        return False, err, None
    declared = judge.get('lean_target_sha256')
    if not declared:
        return False, 'judge.lean_target_sha256 missing (independent recomputation impossible)', None
    if declared != computed:
        return False, ('lean_target_sha256 mismatch: judge=%s recomputed=%s'
                       % (declared, computed)), None
    if origin.get('lean_target_sha256') and origin['lean_target_sha256'] != computed:
        return False, 'origin.lean_target_sha256 != recomputed target body hash', None
    schema = judge.get('lean_judge_schema')
    pins = None
    if schema is None:
        if dirname not in LEGACY_LEAN_GRANDFATHER:
            return False, ('legacy judge without lean_judge_schema is only grandfathered for '
                           'the seven pre-pin EXT-FC cards; refused for %s' % dirname), None
    elif schema == LEAN_JUDGE_SCHEMA:
        tm = re.search(r'^\s*def\s+([A-Za-z_][A-Za-z0-9_\']*)\s*:\s*Prop\s*:=', st_text, re.M)
        if not tm:
            return False, 'Statement.lean has no `def <name> : Prop :=`', None
        okp, reasonp, pins = _validate_v2_pins(judge, rec, st_text, tm.group(1))
        if not okp:
            return False, reasonp, None
        if state == 'CLOSED' and not (pins or {}).get('lean_axioms_sha256'):
            return False, 'v3 CLOSED record lacks verified axiom-pin fields', None
    else:
        return False, 'unknown lean_judge_schema %r' % schema, None
    if state == 'ARTIFACT_STATED':
        return True, 'ARTIFACT_STATED (S1 only; no closure)', None
    closure = {
        'verified_by': 'lean',
        'judge_file': rec.get('judge_file'),
        'submission': dirname,
        'submitter': origin.get('submitter'),
        'lean_target_sha256': computed,
        'judged_at': judge.get('judged_at'),
        'notes': list(judge.get('notes') or []),
    }
    if pins:
        closure.update(pins)
    return True, None, closure


def apply_overlays(cards, overlays):
    """Mutate cards: CLOSED only for fully verified overlays; STATED is zero-credit; never silent."""
    by_id = {c.get('card_id'): c for c in cards}
    for dirname in sorted(overlays or {}):
        card = by_id.get(dirname)
        if card is None:
            continue
        ok, reason, closure = _overlay_decision(card, overlays[dirname])
        if ok and closure:
            card['state'] = 'CLOSED'
            card['stage_progress'] = 'S2-CLOSED'
            card['closure_admissible'] = True
            card['missing'] = []
            card['closure'] = closure
            card.pop('overlay_refusal', None)
        elif ok:
            card['state'] = 'ARTIFACT_STATED'
            card['stage_progress'] = 'S1-STATED'
            card['closure_admissible'] = False
            card['missing'] = ['S2 proof not verified (ARTIFACT_STATED only; no closure)']
            card.pop('closure', None)
            card.pop('overlay_refusal', None)
        else:
            card['state'] = 'ARTIFACT_OPEN'
            card['stage_progress'] = 'S1-UPSTREAM'
            card['closure_admissible'] = False
            card['missing'] = ['S2 proof not submitted (statement supplied upstream at pinned commit)']
            card['overlay_refusal'] = reason
    return cards


def load_external_solved_overlay(root=None):
    """Read external-deepmind/external-solved-overlay.json (optional)."""
    path = os.path.join(root or ROOT, 'external-deepmind', 'external-solved-overlay.json')
    if not os.path.isfile(path):
        return None
    doc, err = _read_json(path)
    if err:
        raise ValueError(err)
    return doc


_FORBIDDEN_EXTERNAL_SOLVED_KEYS = {
    'state', 'stage_progress', 'closure', 'closure_admissible',
    'verified_by', 'closed', 'missing',
}


def validate_external_solved_overlay(doc, cards):
    """Validate overlay data. Strictly sha256-keyed; never title-keyed; never state-bearing."""
    if doc is None:
        return []
    if not isinstance(doc, dict) or doc.get('schema') != 'aml-external-solved-overlay/v1':
        return ['external-solved-overlay: schema must be aml-external-solved-overlay/v1']
    errs = []
    if not doc.get('platform') or not doc.get('checked_at'):
        errs.append('external-solved-overlay: platform and checked_at required')
    matches = doc.get('matches')
    if not isinstance(matches, list):
        return errs + ['external-solved-overlay: matches must be a list']
    if doc.get('count') != len(matches):
        errs.append('external-solved-overlay: count does not equal len(matches)')
    card_shas = {c.get('statement_sha256') for c in cards}
    seen = set()
    for i, m in enumerate(matches, 1):
        tag = 'external-solved-overlay match[%d]' % i
        if not isinstance(m, dict):
            errs.append('%s: not an object' % tag)
            continue
        badkeys = sorted(k for k in m if k in _FORBIDDEN_EXTERNAL_SOLVED_KEYS)
        if badkeys:
            errs.append('%s: state-bearing key(s) forbidden: %s' % (tag, ', '.join(badkeys)))
        sha256 = m.get('statement_sha256') or ''
        if len(sha256) != 64 or any(c not in '0123456789abcdef' for c in sha256):
            errs.append('%s: statement_sha256 must be 64-hex' % tag)
        elif sha256 not in card_shas:
            errs.append('%s: statement_sha256 matches no card (title matching is forbidden)' % tag)
        if sha256 in seen:
            errs.append('%s: duplicate statement_sha256' % tag)
        seen.add(sha256)
        for key in ('platform', 'ref', 'checked_at'):
            if not m.get(key):
                errs.append('%s: %s required' % (tag, key))
    return errs


def apply_external_solved_overlay(cards, overlay_doc):
    """Annotate cards with external proof pointers; NEVER change state/closure fields."""
    errs = validate_external_solved_overlay(overlay_doc, cards)
    if errs:
        raise ValueError('\n'.join(errs))
    if overlay_doc is None:
        return cards
    by_sha = {}
    for m in overlay_doc['matches']:
        by_sha[m['statement_sha256']] = m
    for c in cards:
        m = by_sha.get(c.get('statement_sha256'))
        if not m:
            continue
        c['external_solved_elsewhere'] = {
            'platform': m['platform'],
            'ref': m['ref'],
            'checked_at': m['checked_at'],
            'lts_outcome': m.get('lts_outcome'),
            'solution_ref': m.get('solution_ref'),
            'solver_handle': m.get('solver_handle'),
        }
    return cards


def render(doc, overlays=None):
    """Return {relative_path: text} for every generated artifact."""
    errs = validate_extract(doc)
    if errs:
        raise ValueError('\n'.join(errs))
    up = doc['upstream']
    cards = build_cards(doc)
    if overlays is None:
        overlays = load_overlays(ROOT)
    apply_overlays(cards, overlays)
    apply_external_solved_overlay(cards, load_external_solved_overlay(ROOT))
    n_strict = sum(1 for c in cards if c['fidelity'] == 'strict')
    n_human = sum(1 for c in cards if c['fidelity'] == 'human-required')
    n_external_solved = sum(1 for c in cards if c.get('external_solved_elsewhere'))
    lic = {
        'name': up['license'],
        'url': up['license_url'],
        'attribution': up['attribution'],
        'note': up['license_note'],
    }
    index = {
        'schema': 'aml-external-index/v1',
        'derived_only': True,
        'generated_at': up['retrieved_at'],
        'source': {'repo': up['repo'], 'commit_sha': up['commit_sha'],
                   'subset_file': up['subset_file'], 'subset_sha256': up['subset_sha256'],
                   'retrieved_at': up['retrieved_at']},
        'note': ('Pointers, not a mirror. DeepMind supplies the formal statement (S1); '
                 'each card here is an S2 proof order with a pinned statement hash. '
                 'Nothing here is a claim of ours.'),
        'licence': lic,
        'counts': {'cards': len(cards), 'primary': len(cards), 'children': 0,
                   's2_orders': len(cards), 'fidelity_strict': n_strict,
                   'fidelity_human_required': n_human,
                   'external_solved_elsewhere': n_external_solved},
        'stage_vocabulary': {
            'S1': 'supplied upstream: statement pinned verbatim at the DeepMind commit; not an order',
            'S2': 'proof compiles, axioms within whitelist, no sorryAx',
        },
        'cards': cards,
    }
    files = {}
    files['card_index.json'] = json.dumps(index, ensure_ascii=False, indent=2) + '\n'

    # INDEX.md
    L = ['# External index — DeepMind Formal Conjectures, S2 orders', '',
         '上游：`%s@%s`（抓取 %s）。本目录只存锚点、逐字陈述与验收标准，不镜像源仓。'
         % (up['repo'], up['commit_sha'], up['retrieved_at']), '',
         '- 许可：%s（%s）；源仓 README 同时声明其他材料为 CC-BY-4.0。' % (up['license'], up['license_url']),
         '- 归属：%s' % up['attribution'],
         '- 卡数：%d（全部为 S2 单；S1 陈述已由上游给出，不是订单）' % len(cards),
         '- 忠实性车道：strict %d / human-required %d' % (n_strict, n_human),
         '- 外部复核：%d 张卡在 LeftToSolve 已有 Lean 证明（仅生成复核工单，不改变本册状态；'
         '闭合仍只认本册 verified_by=lean；口径见 docs/LEFTTOSOLVE-AUDIT-2026-12-21.md）'
         % n_external_solved, '',
         '## 两级验收（不可合并）', '',
         '| 阶段 | 判定 | 产出状态 |', '|---|---|---|',
         '| S1 陈述 | 上游已给出，逐字钉在卡内；sha256 与卡一致，不是订单 | 不单独计分 |',
         '| S2 证明 | `Proof.lean` 证明钉死的 target；`lake build` exit 0；`#print axioms` 仅 propext/Classical.choice/Quot.sound（无 sorryAx） | `CLOSED` |', '',
         '**只过 S1 的包装不是闭合。** S1-only 工件可按 `ARTIFACT_STATED` 落卷，零 credit，不闭合卡。', '',
         '## 清单', '',
         '| 卡 | decl | 源路径 | 行 | 类目 | 忠实性 | 外部复核 |', '|---|---|---|---|---|---|---|']
    for c in cards:
        ext = c.get('external_solved_elsewhere')
        ext_txt = ('%s: %s' % (ext.get('platform'), ext.get('ref'))) if ext else '—'
        L.append('| `%s` | `%s` | `%s` | %s | %s | %s | %s |'
                 % (c['card_id'], c['origin']['source_id'], c['origin']['source_path'],
                    c['origin']['line_range'],
                    ', '.join(c['source_text_verbatim']['category_attr'].split()),
                    c['fidelity'], ext_txt))
    L += ['', '## 怎么交', '', '```',
          'python tools/lean_stage_check.py <card_id> <提交目录> --root .',
          '# 提交目录：origin.json（statement_sha256 同卡）/ Statement.lean（target 包装）/ Proof.lean（S2）',
          '# S1-only：Statement.lean + origin.json + judge.json（state=ARTIFACT_STATED, closure_allowed=false），零 credit',
          '# PR trailer:  Agent: <your-name> <key-fingerprint>', '```', '']
    files['INDEX.md'] = '\n'.join(L)

    # LICENSE.md / NOTICE.md
    files['LICENSE.md'] = (
        '# Licence for external-deepmind/\n\n'
        'The verbatim Lean statements, docstrings and category attributes reproduced in this directory\n'
        'come from google-deepmind/formal-conjectures at pinned commit %s.\n\n'
        '- Upstream repository: https://github.com/%s\n'
        '- Upstream LICENSE file: Apache License, Version 2.0 (https://www.apache.org/licenses/LICENSE-2.0)\n'
        '- Upstream README ("Licensing"): all software is licensed under Apache-2.0; all other materials\n'
        '  are licensed under the Creative Commons Attribution 4.0 International License (CC-BY 4.0).\n'
        '- Attribution: %s\n\n'
        'This directory holds pointers and short verbatim statement/docstring excerpts for identification\n'
        'and acceptance only; it is not a mirror of the upstream repository. The acceptance predicates,\n'
        'catalogue metadata and card wiring written by this repository are clearly separate from the\n'
        'verbatim source fields. No endorsement by Google DeepMind is claimed.\n'
        % (up['commit_sha'], up['repo'], up['attribution']))
    files['NOTICE.md'] = (
        'external-deepmind/NOTICE\n'
        '=======================\n\n'
        'Formal Conjectures\n'
        'Copyright 2025 The Formal Conjectures Authors\n'
        'Source: https://github.com/%s\n'
        'Pinned commit: %s\n'
        'Retrieved: %s\n\n'
        'This product includes material from the Formal Conjectures repository.\n'
        'Software is licensed under the Apache License, Version 2.0; other materials are licensed\n'
        'under CC-BY 4.0, per the upstream README. Attribution: %s.\n\n'
        'The cards in this directory add an independent two-stage acceptance ledger; they are not\n'
        'authored, reviewed or endorsed by the Formal Conjectures Authors or Google DeepMind.\n'
        % (up['repo'], up['commit_sha'], up['retrieved_at'], up['attribution']))

    # derived per-card JSON and page
    for c in cards:
        cid = c['card_id']
        one = dict(c)
        one['_index'] = {'licence': lic, 'generated_at': up['retrieved_at'],
                         'derived_only': True,
                         'note': 'Derived from external-deepmind/cards.json. Do not edit here; edit the extract and rebuild.'}
        files['cards/%s.json' % cid] = json.dumps(one, ensure_ascii=False, indent=2) + '\n'
        lines = [
            '# %s — %s' % (cid, c['origin']['source_id']), '',
            '- 上游：`%s@%s`' % (up['repo'], up['commit_sha']),
            '- 源文件：`%s` %s' % (c['origin']['source_path'], c['origin']['line_range']),
            '- 类目：`%s`' % c['source_text_verbatim']['category_attr'],
            '- 忠实性：`%s` — %s' % (c['fidelity'], c['fidelity_note']),
            '- 许可：%s；%s' % (up['license'], up['attribution']), '',
            '## 上游陈述（逐字）', '', '```lean', c['statement_en'], '```', '',
            '## 上游 docstring（逐字）', '', '```', c['source_text_verbatim']['docstring'], '```', '',
            '## 验收', '',
            '- **S1（已由上游给出，不是订单）**：' + c['milestones'][0]['predicate'],
            '- **S2（订单）**：' + c['milestones'][1]['predicate'], '',
            '提交命令：`python tools/lean_stage_check.py %s <submission_dir> --root .`' % cid]
        extra = []
        if c.get('closure'):
            cl = c['closure']
            extra += ['', '**闭合状态**：`%s`（verified_by=%s，judge=%s，judged_at=%s）'
                      % (c['state'], cl.get('verified_by'), cl.get('judge_file'), cl.get('judged_at'))]
        elif c.get('state') == 'ARTIFACT_STATED':
            extra += ['', '**工件状态**：`ARTIFACT_STATED`（S1-only；S2 未证实，'
                      'closure_allowed=false，零闭合 credit）']
        elif c.get('overlay_refusal'):
            extra += ['', '**overlay 拒绝原因**：%s' % c['overlay_refusal']]
        if c.get('external_solved_elsewhere'):
            ext = c['external_solved_elsewhere']
            extra += ['', '## 外部复核（不改变本册状态）', '',
                      '- LeftToSolve 已登记 Lean 证明：%s（outcome=%s，solver=%s，proof=%s）'
                      % (ext.get('ref'), ext.get('lts_outcome'), ext.get('solver_handle') or 'unknown',
                         ext.get('solution_ref') or 'n/a'),
                      '- 口径：外部平台判词不改变本册任何状态；本卡仍为 `%s`／`%s`。'
                      % (c['state'], c['stage_progress']),
                      '- 复核仍须走 `python tools/lean_stage_check.py %s <submission_dir> --root .`；'
                      '只有本册 `verified_by=lean` 才可闭合，闭合价维持 10.0。' % cid]
        P = '\n'.join(lines + extra + [''])
        files['pages/%s.md' % cid] = P
    # cards.json sits at the root of external-deepmind and is byte-identical to card_index.json
    files['cards.json'] = files.pop('card_index.json')
    return files


def write_all(files):
    for rel, text in files.items():
        path = os.path.join(BASE, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
    print('WROTE external-deepmind (%d files), cards=%d' % (len(files), EXPECTED_CARDS))


def check_all(files):
    bad = []
    for rel, text in files.items():
        path = os.path.join(BASE, rel)
        if not os.path.isfile(path):
            bad.append(rel + ' (missing)')
            continue
        cur = open(path, encoding='utf-8').read()
        if cur != text:
            bad.append(rel + ' (differs)')
    # orphan check
    for sub in ('cards', 'pages'):
        d = os.path.join(BASE, sub)
        if os.path.isdir(d):
            for fn in sorted(os.listdir(d)):
                rel = sub + '/' + fn
                if rel not in files:
                    bad.append(rel + ' (orphan)')
    if bad:
        print('DRIFT', len(bad))
        for b in bad[:20]:
            print(' -', b)
        return 1
    print('CHECK OK: %d derived files match external-deepmind/source-extract.json' % len(files))
    return 0


def poison():
    doc = json.load(open(SRC, encoding='utf-8'))
    assert not validate_extract(doc), validate_extract(doc)
    cases = []
    d = copy.deepcopy(doc); d['cards'][0]['statement_sha256'] = '0' * 64
    cases.append(('tampered statement_sha256', d))
    d = copy.deepcopy(doc); d['upstream']['commit_sha'] = 'deadbeef'
    cases.append(('unpinned commit sha', d))
    d = copy.deepcopy(doc); d['cards'][1]['category_attr'] = '@[category research open, AMS 5]'
    cases.append(('open problem offered as S2 order', d))
    d = copy.deepcopy(doc); d['cards'][2]['formal_proof'] = True
    cases.append(('already formalised statement offered as S2 order', d))
    d = copy.deepcopy(doc); d['cards'][3]['fidelity'] = 'strict'; d['cards'][3]['docstring'] = ''
    cases.append(('strict fidelity with missing docstring', d))
    d = copy.deepcopy(doc); d['cards'][4]['decl'] = d['cards'][5]['decl']
    cases.append(('duplicate declaration', d))
    d = copy.deepcopy(doc); d['cards'] = d['cards'][:49]
    cases.append(('card count drift', d))
    ok = True
    for label, fixture in cases:
        errs = validate_extract(fixture)
        good = bool(errs)
        ok = ok and good
        print('%s  %-46s %s' % ('PASS' if good else 'FAIL', label,
                                 ('refused: ' + errs[0]) if errs else 'ACCEPTED (poison leaked)'))

    # Overlay poison suite T1-T11 plus positive controls, in tempdir fixtures
    # (never touching submissions/ on disk).  LEAN-CLAIM-KEY v3 is the only
    # accepted new schema; legacy schema is refused unless grandfathered.
    base_doc = copy.deepcopy(doc)
    base_cards = build_cards(base_doc)
    base_card = base_cards[0]
    good_sha = sha('True')
    v2_stmt = 'def target : Prop := True\n#check target\n'
    v2_proof = 'theorem proof : target := by\n  trivial\n'
    v2_ax = "'proof' depends on axioms: [propext, Classical.choice, Quot.sound]\n"

    def run_overlay(label, *, schema=LEAN_JUDGE_SCHEMA, state='CLOSED', closure_allowed=True,
                    verified_by='lean', judge_card='EXT-FC-0001',
                    origin_card='EXT-FC-0001', origin_stmt_sha=None,
                    statement=v2_stmt, judge_target_sha=None, s1_pass=True, s2_pass=True,
                    expect_closed=False, expect_stated=False, write_proof=True,
                    axioms_text=v2_ax, judge_axioms=None, omit_field=None,
                    tamper_aux=False, tamper_statement_after=False,
                    tamper_proof_after=False):
        td = tempfile.mkdtemp(prefix='extfc-overlay-poison-')
        try:
            sub = os.path.join(td, 'submissions', base_card['card_id'])
            os.makedirs(sub)
            origin = {
                'card_id': origin_card,
                'statement_sha256': origin_stmt_sha or base_card['statement_sha256'],
                'lean_target_sha256': good_sha,
                'submitter': 'david8881818',
            }
            st_path = os.path.join(sub, 'Statement.lean')
            pr_path = os.path.join(sub, 'Proof.lean')
            ax_path = os.path.join(sub, 'axioms.txt')
            with open(st_path, 'w', encoding='utf-8', newline='\n') as f:
                f.write(statement)
            if write_proof:
                with open(pr_path, 'w', encoding='utf-8', newline='\n') as f:
                    f.write(v2_proof)
                with open(ax_path, 'w', encoding='utf-8', newline='\n') as f:
                    f.write(axioms_text)
            judge = {
                'card_id': judge_card,
                'submission': 'EXT-FC-0001',
                's1': {'pass': s1_pass, 'target': 'target'},
                's2': {'pass': s2_pass} if s2_pass else {'pass': False, 'why': 'S1 only'},
                'state': state,
                'closure_allowed': closure_allowed,
                'verified_by': verified_by,
                'notes': [],
                'lean_target_sha256': good_sha if judge_target_sha is None else judge_target_sha,
                'judged_at': '2026-12-20T09:14:18+08:00',
            }
            if schema is not None:
                judge['lean_judge_schema'] = schema
            if schema == LEAN_JUDGE_SCHEMA:
                m = re.search(r'^\s*def\s+([A-Za-z_][A-Za-z0-9_\']*)\s*:\s*Prop\s*:=', statement, re.M)
                if m:
                    judge['lean_statement_sha256'] = _sha_canon_file(st_path)
                    end = statement.find('#check', m.end())
                    claim = statement[m.start():(end if end != -1 else len(statement))].strip()
                    judge['lean_claim_sha256'] = _sha_bytes(_canon_lf(claim.encode('utf-8')))
                    type_text = statement[m.end():(end if end != -1 else len(statement))].strip()
                    type_sha = _sha_bytes(_canon_lf(type_text.encode('utf-8')))
                    judge['lean_claim_type_sha256'] = type_sha
                    judge['lean_aux_sha256'] = _aux_sha(sub)
                if write_proof:
                    judge['lean_proof_sha256'] = _sha_canon_file(pr_path)
                    qname = _theorem_identifier(v2_proof, 'target') or 'proof'
                    judge['lean_axiom_probe_sha256'] = _sha_bytes(_probe_bytes(v2_proof, qname))
                    ax = sorted(set(judge_axioms if judge_axioms is not None else
                                    ['propext', 'Classical.choice', 'Quot.sound']))
                    judge['lean_axioms'] = ax
                    judge['lean_axioms_sha256'] = _canon_axioms_hash(ax)
                    judge['lean_claim_key_sha256'] = _claim_key_sha(type_sha, ax)
                    judge['lean_axiom_output_sha256'] = sha(
                        "'proof' depends on axioms: [propext, Classical.choice, Quot.sound]")
                    judge['lean_axiom_cmd'] = 'lean ' + PROBE_NAME
            if omit_field:
                judge.pop(omit_field, None)
            if tamper_aux:
                with open(os.path.join(sub, 'Defs.lean'), 'w', encoding='utf-8', newline='\n') as f:
                    f.write('def helper : Prop := True\n')
            if tamper_statement_after:
                with open(st_path, 'w', encoding='utf-8', newline='\n') as f:
                    f.write('-- changed after judge\n' + statement)
            if tamper_proof_after:
                with open(pr_path, 'w', encoding='utf-8', newline='\n') as f:
                    f.write(v2_proof + '-- changed after judge\n')
            with open(os.path.join(sub, 'origin.json'), 'w', encoding='utf-8', newline='\n') as f:
                json.dump(origin, f, ensure_ascii=False, indent=2)
                f.write('\n')
            with open(os.path.join(sub, 'judge.json'), 'w', encoding='utf-8', newline='\n') as f:
                json.dump(judge, f, ensure_ascii=False, indent=2)
                f.write('\n')
            cards = build_cards(copy.deepcopy(base_doc))
            apply_overlays(cards, load_overlays(td))
            got = cards[0]
            closed = got.get('state') == 'CLOSED' and got.get('closure_admissible') is True
            refused = bool(got.get('overlay_refusal'))
            stated = (got.get('state') == 'ARTIFACT_STATED'
                      and got.get('stage_progress') == 'S1-STATED'
                      and got.get('closure_admissible') is False
                      and not got.get('closure') and not refused)
            if expect_closed:
                good = closed and not refused
            elif expect_stated:
                good = stated
            else:
                good = (not closed) and refused
            return good, got
        finally:
            shutil.rmtree(td, ignore_errors=True)

    overlay_cases = [
        ('T1 forged judge verified_by=structure-only', dict(verified_by='structure-only'), False, 'verified_by'),
        ('T2 overlay card_id mismatch', dict(judge_card='EXT-FC-0002'), False, 'card_id'),
        ('T3 Statement target hash drift', dict(statement='def target : Prop := False\n#check target\n'), False, 'lean_target_sha256'),
        ('T4 origin statement_sha256 rewritten', dict(origin_stmt_sha='0' * 64), False, 'statement_sha256'),
        ('T5 legacy schema non-grandfathered refused', dict(schema=None), False, 'legacy'),
        ('T6 v3 Statement file drift', dict(tamper_statement_after=True), False, 'lean_statement_sha256'),
        ('T7 v3 helper Defs.lean drift', dict(tamper_aux=True), False, 'lean_aux_sha256'),
        ('T8 v3 axiom outside core', dict(judge_axioms=['propext', 'sorryAx']), False, 'core three'),
        ('T9 v3 axioms.txt disagrees', dict(axioms_text="'proof' depends on axioms: [propext]\n"), False, 'disagrees'),
        ('T10 v3 missing claim hash', dict(omit_field='lean_claim_sha256'), False, 'lean_claim_sha256'),
        ('T10a v3 missing claim type', dict(omit_field='lean_claim_type_sha256'), False, 'lean_claim_type_sha256'),
        ('T10b v3 missing claim key', dict(omit_field='lean_claim_key_sha256'), False, 'lean_claim_key_sha256'),
        ('T11 v3 Proof.lean drift', dict(tamper_proof_after=True), False, 'lean_proof_sha256'),
    ]
    for label, kw, expect_closed, needle in overlay_cases:
        good, got = run_overlay(label, expect_closed=expect_closed, **kw)
        ok = ok and good
        why = got.get('state'), got.get('overlay_refusal')
        print('%s  %-46s %s' % ('PASS' if good else 'FAIL', label,
                                 'state=%s refusal=%s' % why))
    good, got = run_overlay('positive control: valid v3 lean overlay closes',
                            expect_closed=True)
    ok = ok and good
    print('%s  %-46s %s' % ('PASS' if good else 'FAIL',
                             'positive control: valid v3 lean overlay closes',
                             'state=%s verified_by=%s' % (got.get('state'),
                                                          (got.get('closure') or {}).get('verified_by'))))
    good, got = run_overlay('positive control: clean ARTIFACT_STATED lands stated',
                            state='ARTIFACT_STATED', closure_allowed=False,
                            verified_by='structure-only', s2_pass=False,
                            write_proof=False, expect_stated=True)
    ok = ok and good
    print('%s  %-46s %s' % ('PASS' if good else 'FAIL',
                             'positive control: clean ARTIFACT_STATED lands stated',
                             'state=%s stage=%s closure=%s refusal=%s'
                             % (got.get('state'), got.get('stage_progress'),
                                bool(got.get('closure')), got.get('overlay_refusal'))))
    good, got = run_overlay('poison: ARTIFACT_STATED with closure_allowed=true refused',
                            state='ARTIFACT_STATED', closure_allowed=True,
                            verified_by='structure-only', s2_pass=False,
                            write_proof=False)
    ok = ok and good
    print('%s  %-46s %s' % ('PASS' if good else 'FAIL',
                             'poison: ARTIFACT_STATED with closure_allowed=true refused',
                             'state=%s refusal=%s' % (got.get('state'), got.get('overlay_refusal'))))

    # External-solved overlay poison suite (LeftToSolve):
    # T1 title/card_id collision with a different sha must be refused (sha-only matching);
    # T2 an external-solved entry must never carry state/closure keys.
    ext_base = {
        'schema': 'aml-external-solved-overlay/v1', 'platform': 'LeftToSolve',
        'checked_at': '2026-12-21T06:48:43Z', 'count': 1, 'matches': [{
            'statement_sha256': base_card['statement_sha256'],
            'card_id': base_card['card_id'],
            'source_id': base_card['origin']['source_id'],
            'platform': 'LeftToSolve',
            'ref': 'https://lefttosolve.com/p/' + base_card['origin']['source_id'],
            'checked_at': '2026-12-21T06:48:43Z',
        }],
    }
    ext_t1 = copy.deepcopy(ext_base)
    ext_t1['matches'][0]['statement_sha256'] = '0' * 64
    ext_t1['matches'][0]['title'] = base_card['origin']['source_id']
    try:
        apply_external_solved_overlay(build_cards(copy.deepcopy(base_doc)), ext_t1)
        t1_good = False
        t1_msg = 'ACCEPTED (poison leaked)'
    except ValueError as ex:
        t1_good = 'title matching is forbidden' in str(ex) or 'matches no card' in str(ex)
        t1_msg = str(ex).splitlines()[0]
    ok = ok and t1_good
    print('%s  %-46s %s' % ('PASS' if t1_good else 'FAIL',
                             'LeftToSolve T1 wrong sha / same title', 'refused: ' + t1_msg))

    ext_t2 = copy.deepcopy(ext_base)
    ext_t2['matches'][0]['state'] = 'CLOSED'
    try:
        apply_external_solved_overlay(build_cards(copy.deepcopy(base_doc)), ext_t2)
        t2_good = False
        t2_msg = 'ACCEPTED (poison leaked)'
    except ValueError as ex:
        t2_good = 'state-bearing key' in str(ex)
        t2_msg = str(ex).splitlines()[0]
    ok = ok and t2_good
    print('%s  %-46s %s' % ('PASS' if t2_good else 'FAIL',
                             'LeftToSolve T2 overlay tries to set state', 'refused: ' + t2_msg))

    real_cards = build_cards(copy.deepcopy(doc))
    apply_overlays(real_cards, {})
    apply_external_solved_overlay(real_cards, load_external_solved_overlay(ROOT))
    annotated = [c for c in real_cards if c.get('external_solved_elsewhere')]
    t3_good = (len(annotated) == 49 and all(c['state'] == 'ARTIFACT_OPEN'
                                             and c['stage_progress'] == 'S1-UPSTREAM'
                                             and c['closure_admissible'] is False
                                             for c in annotated))
    ok = ok and t3_good
    print('%s  %-46s %s' % ('PASS' if t3_good else 'FAIL',
                             'LeftToSolve positive control: 49 annotated, 0 closed',
                             'annotated=%d closed=%d' % (len(annotated), sum(1 for c in annotated if c['state'] == 'CLOSED'))))
    print('POISON', 'OK' if ok else 'BROKEN')
    return 0 if ok else 1


def main():
    if POISON:
        return poison()
    doc = json.load(open(SRC, encoding='utf-8'))
    try:
        files = render(doc)
    except ValueError as ex:
        print('INVALID EXTRACT:\n' + str(ex))
        return 1
    if CHECK:
        return check_all(files)
    write_all(files)
    return 0


if __name__ == '__main__':
    sys.exit(main())