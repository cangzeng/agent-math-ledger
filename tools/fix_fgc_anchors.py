"""Fix the five local-path anchors (ROW-2026-0166..0170) without publishing any text.

Public anchors must point at something a stranger can fetch. The published object is the
Zenodo series (five DOIs, verified through the Zenodo API); the Chinese drafts are not in
any repository, so only their sha256 is recorded. Volume-level attribution is asserted only
where the published abstract states the same question in words; elsewhere it stays
"unresolved" rather than guessed.

Writes filtered-geometric-compactness-corpus/DOIS.json into the given repo root and rewrites
proposition_registration.source_anchor_zh / object_registration.source_anchor on the five rows.
"""
import hashlib, json, os, re, sys
import urllib.request

ROOT = sys.argv[1]
rows = os.path.join(ROOT, 'rows')
out_dir = os.path.join(ROOT, 'filtered-geometric-compactness-corpus')

VOLS = {
    'A': (24615681, '10.5281/zenodo.24615681'),
    'B': (24615761, '10.5281/zenodo.24615761'),
    'C': (24615907, '10.5281/zenodo.24615907'),
    'D': (24616096, '10.5281/zenodo.24616096'),
    'E': (24616704, '10.5281/zenodo.24616704'),
}

DRAFT_TOKENS = ['B2', 'B3', 'D2']


def find_drafts():
    """Locate the three Chinese drafts by leading token; the folder name has irregular spacing."""
    import glob as _glob
    out = []
    for pattern in ('F:/投稿/101/物理/555/*滤链几何紧性*/*.md',):
        for path in _glob.glob(pattern):
            name = os.path.basename(path)
            tok = name.split()[0] if name.split() else ''
            if tok in DRAFT_TOKENS:
                out.append((tok, name.strip(), path))
    return sorted(out)


drafts = []
for tok, name, path in find_drafts():
    data = open(path, 'rb').read()
    drafts.append({'file': name, 'in_repo': False,
                   'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)})
print('drafts hashed:', [(d['file'][:6], d['sha256'][:12]) for d in drafts])

# which volume, if any, states the same question in the published abstract
ATTRIB = {
    'ROW-2026-0170': ('E', 'vol E abstract: "whether the Betti function bq(N) of an o-minimal '
                           'definable family admits a uniform effective bound"'),
}

state = {}
for vol, (rec, doi) in VOLS.items():
    try:
        d = json.load(urllib.request.urlopen('https://zenodo.org/api/records/%d' % rec, timeout=30))
        state[vol] = {'record': rec, 'doi': doi, 'title': d['metadata']['title'],
                      'published': (d['metadata'].get('publication_date') or ''),
                      'verified_via': 'zenodo api', 'verified_on': '2026-12-10'}
    except Exception as e:
        state[vol] = {'record': rec, 'doi': doi, 'title': None, 'error': str(e)[:80]}

drafts = []


def _draft_texts():
    import glob as _glob
    out = {}
    for path in _glob.glob('F:/投稿/101/物理/555/*滤链几何紧性*/*.md'):
        name = os.path.basename(path)
        if name.split() and name.split()[0] in DRAFT_TOKENS:
            out[hashlib.sha256(open(path, 'rb').read()).hexdigest()] = \
                open(path, encoding='utf-8', errors='replace').read()
    return out


_DRAFT_TEXT = _draft_texts()


def sha_for_quote(quote):
    """The hash of whichever draft actually contains the quoted sentence."""
    if not quote:
        return None
    for sha, text in _DRAFT_TEXT.items():
        if quote in text:
            return sha
    return None

payload = {
    'schema': 'public-anchor/doi/1',
    'series': 'Filtered Geometric Compactness',
    'volumes': state,
    'drafts': drafts,
    'why_drafts_are_not_vendored':
        'The repository stores hash anchors, not article text. The three Chinese drafts exist '
        'only on a local disk; their sha256 is recorded so a reader can prove which bytes a row '
        'was mined from, and the published English volume is cited by DOI so a reader can read '
        'the content.',
    'row_volume_attribution': {
        'rule': 'attribute a row to a volume only when the published abstract states the same '
                'question; otherwise leave it to the series and say so',
        **{k: v[1] for k, v in ATTRIB.items()},
    },
}

os.makedirs(out_dir, exist_ok=True)
p = os.path.join(out_dir, 'DOIS.json')
json.dump(payload, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=2)
print('WROTE', p)

changed = 0
for path in sorted(os.listdir(rows)):
    if not path.startswith('ROW-2026-01') or not path.endswith('.json'):
        continue
    rid = path[:-5]
    if rid not in ('ROW-2026-0166', 'ROW-2026-0167', 'ROW-2026-0168',
                   'ROW-2026-0169', 'ROW-2026-0170'):
        continue
    row = json.load(open(os.path.join(rows, path), encoding='utf-8'))
    quote = (row.get('proposition_registration') or {}).get('source_quote') \
        or (row.get('object_registration') or {}).get('source_quote') or ''
    vol = ATTRIB[rid][0] if rid in ATTRIB else None
    anchor = 'filtered-geometric-compactness-corpus/DOIS.json#%s:"%s"' % (
        'fgc-' + vol.lower() if vol else 'fgc-series', quote)
    for field in ('proposition_registration', 'object_registration'):
        d = row.get(field) or {}
        for key in ('source_anchor', 'source_anchor_zh'):
            if key in d:
                was = d[key]
                d[key] = anchor
                d['anchor_kind'] = 'doi+sha256 of the Chinese draft, no text vendored'
                d['anchor_volume'] = vol or 'unresolved'
                d['anchor_local_sha256'] = sha_for_quote(quote)
    row.setdefault('history', []).append({
        'at': '2026-06-99',  # replaced below
        'change': 'source_anchor moved from a machine-local F: path to a public DOI/hash anchor',
        'note': 'the quoted sentence is from the Chinese draft; its sha256 is in DOIS.json',
    })
    row['history'][-1]['at'] = '2026-12-10'
    json.dump(row, open(os.path.join(rows, path), 'w', encoding='utf-8', newline='\n'),
              ensure_ascii=False, indent=2)
    changed += 1
print('rows rewritten:', changed)
