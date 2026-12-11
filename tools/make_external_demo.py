"""Build a reproducible demo of the external loop: index -> dispatch -> judge -> claim.

Three submissions for EXT-OEIS-0001:
  s1-only    statement only            -> must land ARTIFACT_STATED
  s1-plus-sorry  statement + fake proof -> must land ARTIFACT_STATED (sorry is not a proof)
  tampered   statement hash rewritten  -> must land ARTIFACT_OPEN

Nothing here claims the Fibonacci g.f. has been proved in Lean. No Lean toolchain is
present on this host, so even a proof-shaped file cannot close: the receipt says
verified_by=structure-only and closure_allowed=false. That is the point of the demo.

Run: python tools/make_external_demo.py .
"""
import hashlib, json, os, subprocess, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
DEMO = os.path.join(ROOT, 'demo', 'external')
card_id = 'EXT-OEIS-0001'

doc = json.load(open(os.path.join(ROOT, 'external', 'cards.json'), encoding='utf-8'))
card = next(c for c in doc['cards'] if c['card_id'] == card_id)

STATEMENT = '''-- %s  (origin: https://oeis.org/A000045, CC-BY-SA-4.0)
-- Draft statement only. NOT compiled: this host has no Lean toolchain.
import Mathlib

open PowerSeries

/-- Fibonacci numbers as a formal power series over ℤ. -/
noncomputable def fibPS : PowerSeries ℤ :=
  PowerSeries.mk fun n => (Nat.fib n : ℤ)

/-- The identity to be proved: F(x) * (1 - x - x^2) = x. -/
def target : Prop :=
  fibPS * (1 - PowerSeries.X - PowerSeries.X ^ 2) = PowerSeries.X

#check target
''' % card_id

PROOF_SORRY = '''-- %s  (S2 attempt: NOT a proof)
import Mathlib
open PowerSeries

theorem proof : target := by
  sorry
''' % card_id

PROOF_SHAPED = '''-- %s  (S2 attempt: proof-shaped, unverified)
import Mathlib
open PowerSeries

theorem proof : target := by
  ext n
  simp [fibPS, PowerSeries.coeff_mul]
''' % card_id


def sha(s):
    return hashlib.sha256(s.encode('utf-8')).hexdigest()


def target_text(st):
    body = st.split('def target : Prop :=', 1)[1]
    return body.split('#check')[0].strip()


def write(case, st, pr=None, statement_sha=None):
    d = os.path.join(DEMO, card_id, case)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'Statement.lean'), 'w', encoding='utf-8', newline='\n').write(st)
    if pr:
        open(os.path.join(d, 'Proof.lean'), 'w', encoding='utf-8', newline='\n').write(pr)
    json.dump({'card_id': card_id,
               'statement_sha256': statement_sha or card['statement_sha256'],
               'lean_target_sha256': sha(target_text(st)),
               'submitter': 'demo-agent'},
              open(os.path.join(d, 'origin.json'), 'w', encoding='utf-8', newline='\n'),
              ensure_ascii=False, indent=1)
    return d


cases = [
    ('s1-only', write('s1-only', STATEMENT)),
    ('s1-plus-sorry', write('s1-plus-sorry', STATEMENT, PROOF_SORRY)),
    ('proof-shaped-unverified', write('proof-shaped-unverified', STATEMENT, PROOF_SHAPED)),
    ('tampered', write('tampered', STATEMENT, None, statement_sha='0' * 64)),
]

results = {}
for name, d in cases:
    out = subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'lean_stage_check.py'),
                          card_id, d, '--root', ROOT,
                          '--receipt', os.path.join(d, 'receipt.json')],
                         capture_output=True, text=True)
    r = json.loads(out.stdout)
    results[name] = {'state': r['state'], 'closure_allowed': r['closure_allowed'],
                     'verified_by': r['verified_by'],
                     's1': (r['s1'] or {}).get('why'), 's2': (r['s2'] or {}).get('why'),
                     'exit': out.returncode}
    print('%-24s -> %-15s close=%-5s %s'
          % (name, r['state'], r['closure_allowed'], (r['s1'] or {}).get('why') or ''))

# the claim that an outside agent would file; closed_by is the registrar's field, not the agent's
claim = {
    'schema': 'aml-claim/v1',
    'card_id': card_id,
    'claimant': 'demo-agent',
    'key_fingerprint': 'SHA256:demo-not-a-real-key',
    'submitted': {'statement': 'demo/external/%s/s1-only/Statement.lean' % card_id,
                  'proof': None},
    'statement_sha256': card['statement_sha256'],
    'verdict': results['s1-only'],
    'requested_state': 'ARTIFACT_STATED',
    'note': ('S1 only. Claims the statement, not the theorem. closed_by stays empty until a '
             'compiled S2 exists.'),
}
cp = os.path.join(DEMO, card_id, 'claim.json')
json.dump(claim, open(cp, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)

summary = {'card_id': card_id, 'cases': results,
           'invariant': 'no case reached CLOSED: closure requires a compiled proof (--lean)',
           'claim': os.path.relpath(cp, ROOT).replace('\\', '/')}
json.dump(summary, open(os.path.join(DEMO, 'DEMO-RESULT.json'), 'w', encoding='utf-8',
                        newline='\n'), ensure_ascii=False, indent=2)

# one self-contained bundle so the demo can be verified from a single file:
# every source, every receipt, and a sha256 for each -- no directory walk needed.
bundle = {'schema': 'aml-external-demo/v1', 'card_id': card_id, 'cases': {}}
for name, d in cases:
    entry = {}
    for fn in ('Statement.lean', 'Proof.lean', 'origin.json', 'receipt.json'):
        p = os.path.join(d, fn)
        if os.path.isfile(p):
            body = open(p, encoding='utf-8').read()
            entry[fn] = {'sha256': sha(body), 'body': body}
    bundle['cases'][name] = entry
bundle['claim'] = claim
json.dump(bundle, open(os.path.join(DEMO, 'DEMO-BUNDLE.json'), 'w', encoding='utf-8',
                       newline='\n'), ensure_ascii=False, indent=1)
print('WROTE demo/external/DEMO-BUNDLE.json (%d cases)' % len(bundle['cases']))
print('WROTE demo/external/DEMO-RESULT.json and claim.json')
