"""Add `statement_mode` to every external card, in place and idempotently.

Why: the English target on each card is a fixed template wrapped around the OEIS
formula line. Calling that "our restatement" would be a claim we did not earn --
the same class of error as an invented expected output, one level up: an invented
*statement of authorship*. The field says what actually happened.

`statement_en` is not touched, so every `statement_sha256` stays valid.

Usage:  python tools/add_statement_mode.py .
"""
import json
import os
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
PATH = os.path.join(ROOT, 'external', 'cards.json')

NOTE = ('The English target is a fixed template wrapped around the source formula. '
        'It is a transcription, not an authored restatement; no semantic judgement '
        'was made in producing it.')

data = json.load(open(PATH, encoding='utf-8'))
added = kept = 0
out = []
for c in data['cards']:
    if c.get('statement_mode') == 'templated_transcription':
        kept += 1
        out.append(c)
        continue
    new = {}
    for k, v in c.items():
        new[k] = v
        if k == 'statement_en':
            new['statement_mode'] = 'templated_transcription'
            new['statement_mode_note'] = NOTE
    if 'statement_mode' not in new:
        raise SystemExit('no statement_en on card %s' % c.get('card_id'))
    added += 1
    out.append(new)

data['cards'] = out
data['statement_mode_legend'] = {
    'templated_transcription': 'template + upstream formula line; not authored by us',
    'authored': 'written by a person who read the source (none yet)',
}

with open(PATH, 'w', encoding='utf-8', newline='\n') as f:
    json.dump(data, f, ensure_ascii=False, indent=1)
    f.write('\n')

n = len(out)
assert all(c['statement_mode'] == 'templated_transcription' for c in out)
print('cards %d  added %d  already-present %d' % (n, added, kept))
print('authored: %d' % sum(1 for c in out if c['statement_mode'] == 'authored'))
