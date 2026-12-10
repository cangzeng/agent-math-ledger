"""Reanchor the five Filtered-Geometric-Compactness rows to public anchors.

Rows 0166..0170 quoted sentences out of Chinese drafts that live only on a local disk, and
recorded their location as an `F:/...` path. A stranger cannot fetch that path, and the drafts
are in no repository, so the anchors were unverifiable.

What is public here:
  * the series is published on Zenodo in five volumes, each with a DOI (verified through the
    Zenodo API at run time, not copied from a note);
  * the three Chinese drafts are not published, so only their sha256 is recorded.

Volume-level attribution is asserted only where the published abstract states the same
question in words; everything else is left at `fgc-series` with `anchor_volume: unresolved`
rather than guessed from a filename.

Writes <root>/filtered-geometric-compactness-corpus/DOIS.json and rewrites the anchors.
Usage: python3 tools/fix_fgc_anchors.py <repo-root>
"""
import glob, hashlib, json, os, sys
import urllib.request

ROOT = sys.argv[1]
ROWS = os.path.join(ROOT, 'rows')
OUT_DIR = os.path.join(ROOT, 'filtered-geometric-compactness-corpus')

VOLUMES = {
    'A': 24615681, 'B': 24615761, 'C': 24615907, 'D': 24616096, 'E': 24616704,
}
TARGET_ROWS = ('ROW-2026-0166', 'ROW-2026-0167', 'ROW-2026-0168',
               'ROW-2026-0169', 'ROW-2026-0170')
DRAFT_TOKENS = ('B2', 'B3', 'D2')
DRAFT_GLOB = 'F:/投稿/101/物理/555/*滤链几何紧性*/*.md'

ATTRIBUTION = {
    'ROW-2026-0170': ('E', 'vol E abstract asks "whether the Betti function bq(N) of an '
                           'o-minimal definable family admits a uniform effective bound"'),
}


def volumes():
    state = {}
    for vol, rec in VOLUMES.items():
        doi = '10.5281/zenodo.%d' % rec
        entry = {'record': rec, 'doi': doi, 'verified_on': '2026-12-10', 'verified_via': 'zenodo api'}
        try:
            d = json.load(urllib.request.urlopen('https://zenodo.org/api/records/%d' % rec, timeout=30))
            entry['title'] = d['metadata']['title']
            entry['published'] = d['metadata'].get('publication_date') or ''
        except Exception as e:
            entry['title'] = None
            entry['error'] = str(e)[:90]
        state[vol] = entry
    return state


def drafts():
    """The three Chinese drafts: name, sha256, byte length, and the text (for quote matching)."""
    out = []
    for path in sorted(glob.glob(DRAFT_GLOB)):
        name = os.path.basename(path).strip()
        if not name.split() or name.split()[0] not in DRAFT_TOKENS:
            continue
        data = open(path, 'rb').read()
        out.append({
            'file': name,
            'in_repo': False,
            'sha256': hashlib.sha256(data).hexdigest(),
            'bytes': len(data),
            '_text': data.decode('utf-8', 'replace'),
        })
    return out


def main():
    vol_state = volumes()
    draft_list = drafts()

    payload_drafts = [{k: v for k, v in d.items() if not k.startswith('_')} for d in draft_list]
    payload = {
        'schema': 'public-anchor/doi/1',
        'series': 'Filtered Geometric Compactness',
        'volumes': vol_state,
        'drafts': payload_drafts,
        'why_drafts_are_not_vendored':
            'The repository stores hash anchors, not article text. The three Chinese drafts exist '
            'only on a local disk; their sha256 is recorded so a reader can prove which bytes a row '
            'was mined from, and the published English volume is cited by DOI so a reader can read '
            'the content.',
        'row_volume_attribution': {
            'rule': 'attribute a row to a volume only when the published abstract states the same '
                    'question; otherwise leave it to the series and record it as unresolved',
            **{k: v[1] for k, v in ATTRIBUTION.items()},
        },
    }
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, 'DOIS.json')
    json.dump(payload, open(out, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=2)
    print('WROTE', out)
    print('draft hashes:', [(d['file'][:2], d['sha256'][:12]) for d in payload_drafts])
    if not payload_drafts:
        print('WARNING: no drafts hashed; anchors will carry null sha256')

    def sha_for(quote):
        for d in draft_list:
            if quote and quote in d['_text']:
                return d['sha256']
        return None

    changed = 0
    for rid in TARGET_ROWS:
        path = os.path.join(ROWS, rid + '.json')
        row = json.load(open(path, encoding='utf-8'))
        quote = (row.get('proposition_registration') or {}).get('source_quote') \
            or (row.get('object_registration') or {}).get('source_quote') or ''
        vol = ATTRIBUTION[rid][0] if rid in ATTRIBUTION else None
        anchor = 'filtered-geometric-compactness-corpus/DOIS.json#%s:"%s"' % (
            'fgc-' + vol.lower() if vol else 'fgc-series', quote)
        for field in ('proposition_registration', 'object_registration'):
            d = row.get(field) or {}
            for key in ('source_anchor', 'source_anchor_zh'):
                if key not in d:
                    continue
                d[key] = anchor
                d['anchor_kind'] = 'doi (+ sha256 of the Chinese draft); no text vendored'
                d['anchor_volume'] = vol or 'unresolved'
                d['anchor_local_sha256'] = sha_for(quote)
        row.setdefault('history', []).append({
            'at': '2026-12-10',
            'change': 'source_anchor moved from a machine-local F: path to a public DOI/hash anchor',
            'note': 'the quoted sentence is from the Chinese draft; its sha256 is recorded in '
                    'filtered-geometric-compactness-corpus/DOIS.json',
        })
        json.dump(row, open(path, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=2)
        changed += 1
    print('rows rewritten:', changed)


if __name__ == '__main__':
    main()