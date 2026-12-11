"""Derive one file per external card, plus one human page per card.

The single source of truth stays `external/cards.json`. This script only fans it
out:  `external/cards/<CARD_ID>.json`  (machine, one card per URL)
       `external/oeis/<A_ID>.md`        (human, one page per sequence)
       `external/oeis/INDEX.md`         (list)

Why: a 51-card array in one JSON file is one indexable URL. Per-card files are
one URL each, and the markdown page is what a search engine or a reader can
actually land on. Nothing here changes a claim, a hash, or a state.

Usage:  python tools/build_external_pages.py .
"""
import json
import os
import shutil
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'

SRC = os.path.join(ROOT, 'external', 'cards.json')
CARD_DIR = os.path.join(ROOT, 'external', 'cards')
PAGE_DIR = os.path.join(ROOT, 'external', 'oeis')

LICENCE_LINE = ('Licence CC-BY-SA-4.0. The quoted lines belong to the OEIS '
                'Foundation; this page is a pointer, not a republication.')


def esc(s):
    return (s or '').replace('|', r'\|').replace('\n', ' ').strip()


def page_name(card):
    """A000108.md for a main card, A000108-L1.md for a derived split."""
    aid = card['origin']['source_id']
    cid = card['card_id']
    if card.get('parent_slot'):
        tail = cid.rsplit('-', 1)[-1]
        return '%s-%s.md' % (aid, tail)
    return aid + '.md'


def page_md(card):
    o = card['origin']
    v = card['source_text_verbatim']
    aid = o['source_id']
    name = (v.get('name') or '').rstrip('.')
    if len(name) > 64:
        name = name[:61].rstrip() + '…'
    head = '# %s — %s' % (aid, name)
    lines = []
    lines.append(head)
    lines.append('')
    lines.append('**Card** `%s` · **status** `%s` · **source** [%s](%s), revision %s, '
                 'retrieved %s' % (card['card_id'], card['state'], aid, o['url'],
                                   o.get('revision'), o.get('retrieved_at')))
    lines.append('')
    lines.append('## The Lean 4 target')
    lines.append('')
    lines.append(card['statement_en'])
    lines.append('')
    lines.append('`statement_sha256` = `%s`' % card['statement_sha256'])
    lines.append('')
    if card.get('statement_mode') == 'templated_transcription':
        lines.append('**Transcription, not authorship.** %s' % card['statement_mode_note'])
        lines.append('')
    lines.append('## What the source actually says')
    lines.append('')
    if v.get('name'):
        lines.append('> %s' % v['name'].strip())
        lines.append('>')
    if v.get('formula'):
        lines.append('> %s' % v['formula'].strip())
    lines.append('')
    lines.append('%s' % LICENCE_LINE)
    lines.append('')
    lines.append('Keywords: `%s` · offset %s' % (v.get('keyword', ''),
                                                v.get('offset', '')))
    lines.append('')
    lines.append('## Acceptance — two stages, never merged')
    lines.append('')
    for m in card['milestones']:
        lines.append('- **%s %s** (%d min) — %s' % (m['stage'], m['name'],
                                                   m.get('effort_min', 0),
                                                   m['predicate']))
    lines.append('')
    lines.append('A stage without a real compile is never `CLOSED`. Submitting only '
                 '`Statement.lean` earns `ARTIFACT_STATED` and nothing more.')
    lines.append('')
    lines.append('## Why this is not a theorem')
    lines.append('')
    lines.append(card['claim_status_note'])
    lines.append('')
    if card.get('parent_slot'):
        lines.append('Parent card: `%s` (this is a derived split; the split is ours, '
                     'the statement is upstream).' % card['parent_slot'])
        lines.append('')
    lines.append('Machine-readable card: '
                 '[`external/cards/%s.json`](../cards/%s.json) · '
                 '[full index](../../external/cards.json) · '
                 '[work orders](../../WORK-ORDERS.md)'
                 % (card['card_id'], card['card_id']))
    lines.append('')
    return '\n'.join(lines)


def main():
    data = json.load(open(SRC, encoding='utf-8'))
    cards = data['cards']
    for d in (CARD_DIR, PAGE_DIR):
        if os.path.isdir(d):
            shutil.rmtree(d)
        os.makedirs(d)

    seen = set()
    seen_pages = set()
    for c in cards:
        cid = c['card_id']
        if cid in seen:
            raise SystemExit('duplicate card_id: %s' % cid)
        seen.add(cid)

        payload = {k: v for k, v in c.items()}
        payload['_index'] = {
            'licence': data.get('licence'),
            'generated_at': data.get('generated_at'),
            'derived_only': data.get('derived_only'),
            'note': 'Derived from external/cards.json. Do not edit here; edit the index.',
        }
        with open(os.path.join(CARD_DIR, cid + '.json'), 'w', encoding='utf-8',
                  newline='\n') as f:
            json.dump(payload, f, ensure_ascii=False, indent=1)
            f.write('\n')

        aid = c['origin']['source_id']
        fn = page_name(c)
        if fn in seen_pages:
            raise SystemExit('duplicate page: %s' % fn)
        seen_pages.add(fn)
        with open(os.path.join(PAGE_DIR, fn), 'w', encoding='utf-8',
                  newline='\n') as f:
            f.write(page_md(c))

    rows = []
    for c in sorted(cards, key=lambda x: (x['origin']['source_id'], bool(x.get('parent_slot')))):
        v = c['source_text_verbatim']
        rows.append('| [%s](%s) | %s | `%s` | %s |'
                    % (c['origin']['source_id'], page_name(c),
                       esc(v.get('name', ''))[:90], c['card_id'], c['state']))
    idx = ['# External sequences — one page each', '',
           'Pointers only. The quoted lines belong to the OEIS Foundation '
           '(CC-BY-SA-4.0); the Lean targets are ours, and none of them is proved here.',
           '', '%d cards, %d of them derived splits, 0 closed.' %
           (len(cards), sum(1 for c in cards if c.get('parent_slot'))), '',
           '| sequence | name | card | state |', '|---|---|---|---|'] + rows + ['']
    with open(os.path.join(PAGE_DIR, 'INDEX.md'), 'w', encoding='utf-8',
              newline='\n') as f:
        f.write('\n'.join(idx))

    print('WROTE %d card files, %d pages, 1 index' % (len(cards), len(cards)))
    for d in (CARD_DIR, PAGE_DIR):
        n = len(os.listdir(d))
        b = sum(os.path.getsize(os.path.join(d, x)) for x in os.listdir(d))
        print('  %-28s %3d files %8d B' % (os.path.relpath(d, ROOT), n, b))


if __name__ == '__main__':
    main()
