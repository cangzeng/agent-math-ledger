"""Negative tests for tools/provenance.py: the gate must refuse, not warn.

Run: python tools/provenance_selftest.py .
Exit 0 only if every fabricated claim is refused and the three real strict
provenances pass.
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import provenance

ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
proofs = (json.load(open(os.path.join(ROOT, 'data', 'run-proof.json'), encoding='utf-8')) or {}).get('entries', {})

cases = []

# 1. no provenance at all -- an invented phrase
cases.append(('invented phrase, no provenance', {}, 'UNIT_MULT_N3=1', False))
# 2. provenance that says the answer came from the agent's head
cases.append(('source=inferred', {'source': 'inferred', 'ref': 'x', 'sha256_output': provenance.sha256_text('A')}, 'A', False))
# 3. corpus quote that does not exist in the cited file
q = 'the dimension is exactly seven, as everybody knows'
cases.append(('fabricated quote', {
    'source': 'corpus', 'ref': 'README.md', 'quote': q,
    'sha256_output': provenance.sha256_text('DIM=7'),
    'sha256_evidence': provenance.sha256_text(q)}, 'DIM=7', False))
# 4. corpus quote whose evidence hash does not match the quote
cases.append(('quote/sha mismatch', {
    'source': 'corpus', 'ref': 'README.md', 'quote': 'agent-math-ledger',
    'sha256_output': provenance.sha256_text('X'),
    'sha256_evidence': provenance.sha256_text('something else')}, 'X', False))
# 5. derivation pointing at a script that is not in the tree
cases.append(('missing script', {
    'source': 'derivation', 'ref': 'checker/does_not_exist.py',
    'sha256_output': provenance.sha256_text('Y'),
    'sha256_evidence': provenance.sha256_text('Y')}, 'Y', False))
# 6. output drifted after provenance was recorded
cases.append(('output drifted', {
    'source': 'derivation', 'ref': 'tools/provenance.py',
    'sha256_output': provenance.sha256_text('OLD_VALUE'),
    'sha256_evidence': provenance.sha256_bytes(open(os.path.join(ROOT, 'tools', 'provenance.py'), 'rb').read())},
    'NEW_VALUE', False))
# 7. observed_stdout claiming a task it does not belong to
cases.append(('borrowed run-proof', {
    'source': 'observed_stdout', 'ref': 'data/run-proof.json#ROW-2026-0193/T1-recompute',
    'sha256_output': provenance.sha256_text('Z'), 'sha256_evidence': 'x'}, 'Z', False))

# --- positives: the three rows that really are strict ---
ok_all = True
for tid in ('ROW-2026-0193/T1-recompute', 'ROW-2026-0194/T1-enumerate', 'ROW-2026-0195/T1-enumerate'):
    rid, sid = tid.split('/')
    row = json.load(open(os.path.join(ROOT, 'rows', rid + '.json'), encoding='utf-8'))
    slots = row['protocol_slots']
    if isinstance(slots, dict):
        slots = slots.get('present') or []
    slot = next(s for s in slots if s.get('id') == sid)
    ok, why, tier = provenance.check(ROOT, slot, slot['expected_output'], tid, proofs)
    if not (ok and tier == 'strict'):
        ok_all = False
        print('FAIL expected strict pass:', tid, why)
    else:
        print('PASS  strict accepted:', tid)

for name, prov, out, want in cases:
    slot = {} if not prov else {'expected_output_provenance': prov}
    ok, why, tier = provenance.check(ROOT, slot, out, 'ROW-2026-9999/TEST', proofs)
    good = (ok == want)
    ok_all = ok_all and good
    print('%s  %-28s %s' % ('PASS' if good else 'FAIL', name, '' if ok else ('refused: ' + (why or '')[:70])))

print('SELFTEST', 'OK' if ok_all else 'BROKEN')
sys.exit(0 if ok_all else 1)
