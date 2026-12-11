"""Probe the 51 derived pages: is each one actually readable and complete?

A page that renders but says nothing is worse than no page -- it is a URL that
teaches a search engine this domain is thin. Ten structural checks per page,
plus a cross-check against the card it was derived from.

Usage:  python tools/check_external_pages.py .
Exit 0 when every page passes.
"""
import json
import os
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
CARDS = json.load(open(os.path.join(ROOT, 'external', 'cards.json'), encoding='utf-8'))['cards']
PAGE_DIR = os.path.join(ROOT, 'external', 'oeis')
CARD_DIR = os.path.join(ROOT, 'external', 'cards')

problems = []
checked = 0


def fail(page, why):
    problems.append('%s: %s' % (page, why))


for c in CARDS:
    cid = c['card_id']
    aid = c['origin']['source_id']
    tail = cid.rsplit('-', 1)[-1]
    fn = ('%s-%s.md' % (aid, tail)) if c.get('parent_slot') else (aid + '.md')
    p = os.path.join(PAGE_DIR, fn)
    checked += 1
    if not os.path.exists(p):
        fail(fn, 'page missing')
        continue
    t = open(p, encoding='utf-8').read()
    if not t.startswith('# %s — ' % aid):
        fail(fn, 'title does not open with the sequence id')
    if c['statement_sha256'] not in t:
        fail(fn, 'statement_sha256 not shown')
    if c['origin']['url'] not in t:
        fail(fn, 'origin url not shown')
    if 'CC-BY-SA-4.0' not in t:
        fail(fn, 'licence not shown')
    if 'S1' not in t or 'S2' not in t:
        fail(fn, 'two-stage acceptance missing')
    if 'ARTIFACT_STATED' not in t:
        fail(fn, 'no warning that S1 alone is not a close')
    if '../cards/%s.json' % cid not in t:
        fail(fn, 'link back to the machine card missing')
    if 'None' in t or 'null' in t:
        fail(fn, 'rendered a null field')
    if c.get('statement_mode') == 'templated_transcription' and 'Transcription, not authorship' not in t:
        fail(fn, 'statement_mode not disclosed on the page')
    v = c['source_text_verbatim']
    if v.get('formula') and v['formula'].strip() not in t:
        fail(fn, 'source formula not quoted verbatim')

    cp = os.path.join(CARD_DIR, cid + '.json')
    if not os.path.exists(cp):
        fail(fn, 'machine card file missing')
    else:
        j = json.load(open(cp, encoding='utf-8'))
        if j.get('statement_sha256') != c['statement_sha256']:
            fail(fn, 'machine card sha disagrees with index')

idx = os.path.join(PAGE_DIR, 'INDEX.md')
if not os.path.exists(idx):
    fail('INDEX.md', 'index page missing')
else:
    lines = [l for l in open(idx, encoding='utf-8') if l.startswith('| [A')]
    if len(lines) != len(CARDS):
        fail('INDEX.md', 'index has %d rows for %d cards' % (len(lines), len(CARDS)))

# every page on disk must belong to a card (no orphans from an earlier run)
known = set()
for c in CARDS:
    aid = c['origin']['source_id']
    tail = c['card_id'].rsplit('-', 1)[-1]
    known.add(('%s-%s.md' % (aid, tail)) if c.get('parent_slot') else (aid + '.md'))
for f in os.listdir(PAGE_DIR):
    if f != 'INDEX.md' and f not in known:
        fail(f, 'orphan page with no card')

print('pages checked %d, problems %d' % (checked, len(problems)))
for x in problems[:20]:
    print('  ' + x)
sys.exit(1 if problems else 0)
