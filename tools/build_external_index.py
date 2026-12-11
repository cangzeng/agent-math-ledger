"""Build the external index: pointers, acceptance, licence. No mathematics of ours.

Rule that shapes every field here: we do not host somebody else's corpus, we host
a pointer plus the acceptance we will judge against. The OEIS text itself is
CC-BY-SA-4.0, so the formula line is stored verbatim *and* the directory declares
that licence and credits the source; anything we write ourselves (the statement in
our own words, the two-stage acceptance) is clearly separated from it.

Run: python tools/build_external_index.py <probe.json> .
Writes: external/cards.json, external/INDEX.md, external/LICENSE.md
"""
import datetime, hashlib, json, os, sys, urllib.request

PROBE, ROOT = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else '.'
OUT = os.path.join(ROOT, 'external')
os.makedirs(OUT, exist_ok=True)
HDR = {'User-Agent': 'aml-external-index/0.1 (research index)'}
NOW = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(timespec='seconds')

rows = json.load(open(PROBE, encoding='utf-8'))[:50]

LIC = {
    'name': 'CC-BY-SA-4.0',
    'url': 'https://creativecommons.org/licenses/by-sa/4.0/',
    'terms': 'https://oeis.org/wiki/The_OEIS_End-User_License_Agreement',
    'attribution': 'The Online Encyclopedia of Integer Sequences, https://oeis.org/',
    'note': 'sequence name and formula line are stored verbatim under CC-BY-SA-4.0; '
            'the statement in our own words and the acceptance stages are ours',
}

S1 = ('提交 Statement.lean：其中定义 target : Prop 且 `#check target` 能 elaborate；'
      '文件不含 sorry、不含 axiom；同时提交 origin.json，其 statement_sha256 等于本卡的值'
      '（防止把题目改写成更好证的样子），其 lean_target_sha256 等于 Statement.lean 中 target '
      '命题文本的 sha256（防止声明之后又换文件）。S1 只证明"这道题被正确地陈述了"，不证明它成立。')
S2 = ('提交 Proof.lean：含 `theorem proof : target := by ...` 的完整证明；`lake build` exit 0；'
      '`#print axioms proof` 只含 propext / Classical.choice / Quot.sound；不得出现 sorryAx。'
      '严禁以只写陈述的提交冒充本阶段。')


def sha(s):
    return hashlib.sha256((s or '').encode('utf-8')).hexdigest()


def statement_for(r):
    f = r['formula']
    name = r['name']
    if f.startswith('G.f.'):
        kind = 'ordinary generating function'
        val = f.split(':', 1)[1].split(' - _')[0].strip().rstrip('.')
    elif f.startswith('E.g.f.'):
        kind = 'exponential generating function'
        val = f.split(':', 1)[1].split(' - _')[0].strip().rstrip('.')
    else:
        kind = 'closed form'
        val = f.split(' - _')[0].strip().rstrip('.')
    return ('Formalise in Lean 4, and prove, that the integer sequence %s (%s) satisfies the %s %s.'
            % (r['id'], name.rstrip('.'), kind, val))


cards = []
for i, r in enumerate(rows, 1):
    st = statement_for(r)
    cid = 'EXT-OEIS-%04d' % i
    cards.append({
        'card_id': cid,
        'kind': 'external',
        'state': 'ARTIFACT_OPEN',
        'acceptance_mode': 'lean_build',
        'origin': {
            'source': 'OEIS',
            'source_id': r['id'],
            'url': 'https://oeis.org/%s' % r['id'],
            'retrieved_at': NOW,
            'revision': r.get('revision'),
            'license': LIC['name'],
            'license_url': LIC['url'],
            'attribution': LIC['attribution'],
        },
        'source_text_verbatim': {'name': r['name'], 'formula': r['formula'],
                                 'keyword': r.get('keyword'), 'offset': r.get('offset')},
        'statement_en': st,
        'statement_mode': 'templated_transcription',
        'statement_mode_note': ('The English target is a fixed template wrapped around the '
                                'source formula. It is a transcription, not an authored '
                                'restatement; no semantic judgement was made in producing it.'),
        'statement_sha256': sha(st),
        'claim_status': 'oeis_stated_identity',
        'claim_status_note': ('OEIS records this identity; it is not a theorem we proved. '
                              'Our task is the Lean formalisation, nothing more.'),
        'milestones': [
            {'stage': 'S1', 'name': 'statement', 'predicate': S1, 'sha256': sha(S1),
             'effort_min': 25},
            {'stage': 'S2', 'name': 'proof', 'predicate': S2, 'sha256': sha(S2),
             'effort_min': 90},
        ],
        'parent_slot': None,
        'closure_admissible': False,
        'missing': ['S1 与 S2 都未提交'],
    })

# one real parent/child demo: the Catalan recurrence is a different OEIS formula line,
# so the split is a split of *work*, not an invented lemma.
try:
    u = 'https://oeis.org/search?q=id:A000108&fmt=json'
    d = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=HDR), timeout=60)
                   .read().decode('utf-8', 'replace'))
    e = d[0] if isinstance(d, list) else d['results'][0]
    rec = next((f for f in (e.get('formula') or [])
                if 'a(n)' in f and 'a(n-1)' in f and 'conjectur' not in f.lower()), None)
    parent = next(c for c in cards if c['origin']['source_id'] == 'A000108')
    if rec:
        st = ('Formalise in Lean 4, and prove, that the sequence A000108 (Catalan numbers) '
              'satisfies the recurrence %s, and that this recurrence is equivalent to the '
              'closed form already indexed as %s.' % (rec.split(' - _')[0].strip().rstrip('.'),
                                                      parent['card_id']))
        cards.append({
            'card_id': 'EXT-OEIS-0108-L1',
            'kind': 'external',
            'state': 'ARTIFACT_OPEN',
            'acceptance_mode': 'lean_build',
            'origin': dict(parent['origin'], note='derived_split'),
            'source_text_verbatim': {'name': parent['source_text_verbatim']['name'], 'formula': rec},
            'statement_en': st,
            'statement_mode': 'templated_transcription',
            'statement_mode_note': ('The English target is a fixed template wrapped around the '
                                    'source formula. It is a transcription, not an authored '
                                    'restatement; no semantic judgement was made in producing it.'),
            'statement_sha256': sha(st),
            'claim_status': 'oeis_stated_identity',
            'claim_status_note': 'derived split of %s: the recurrence is an OEIS formula line; '
                                 'the split into a child card is ours.' % parent['card_id'],
            'milestones': [
                {'stage': 'S1', 'name': 'statement', 'predicate': S1, 'sha256': sha(S1), 'effort_min': 25},
                {'stage': 'S2', 'name': 'proof', 'predicate': S2, 'sha256': sha(S2), 'effort_min': 120},
            ],
            'parent_slot': parent['card_id'],
            'closure_admissible': False,
            'missing': ['S1 与 S2 都未提交'],
        })
        print('parent/child demo: EXT-OEIS-0108-L1 <- %s' % parent['card_id'])
    else:
        print('no recurrence line found for A000108; parent/child demo skipped (not invented)')
except Exception as ex:
    print('parent/child demo skipped:', type(ex).__name__, ex)

doc = {
    'schema': 'aml-external-index/v1',
    'derived_only': True,
    'generated_at': NOW,
    'note': ('Pointers, not a mirror. Each card carries origin + licence + a two-stage '
             'acceptance. Nothing here is a claim of ours: we host where the problem came '
             'from and what would count as done.'),
    'licence': LIC,
    'counts': {'cards': len(cards),
               'primary': sum(1 for c in cards if not c.get('parent_slot')),
               'children': sum(1 for c in cards if c.get('parent_slot'))},
    'stage_vocabulary': {'S1': 'statement elaborate, no sorry/axiom, origin hash matches',
                         'S2': 'proof compiles, axioms within whitelist, no sorryAx'},
    'cards': cards,
}
with open(os.path.join(OUT, 'cards.json'), 'w', encoding='utf-8', newline='\n') as f:
    json.dump(doc, f, ensure_ascii=False, indent=2)
    f.write('\n')

lines = ['# External index — pointers only', '',
         '每个条目只有三样：**出处**（OEIS 条目 + 许可 + 抓取时间 + 修订号）、**我方两级验收**（S1 陈述 / S2 证明）、'
         '**状态**。我们没有搬运 OEIS 的语料库，也不声称这些恒等式是我们的结论。', '',
         '- 许可：%s（署名：%s）' % (LIC['name'], LIC['attribution']),
         '- 条目：%d 张（主卡 %d + 子卡 %d）' % (doc['counts']['cards'], doc['counts']['primary'], doc['counts']['children']),
         '- 抓取时间：%s' % NOW, '',
         '## 两级验收（不可合并）', '',
         '| 阶段 | 判定 | 产出状态 |', '|---|---|---|',
         '| S1 陈述 | `Statement.lean` 定义 `target : Prop` 且 `#check` 通过；无 `sorry`、无 `axiom`；`origin.json` 的 hash 与卡一致 | `ARTIFACT_STATED` |',
         '| S2 证明 | `Proof.lean` 给出 `theorem proof : target`；`lake build` exit 0；`#print axioms` 仅 propext / Classical.choice / Quot.sound | `CLOSED` |', '',
         '**只过 S1 的卡永远不是可跑卡，也不是闭合卡。**', '',
         '## 清单', '', '| 卡 | 出处 | 陈述（我方改写） | 状态 |', '|---|---|---|---|']
for c in cards:
    st = c['statement_en'].replace('|', '/')
    lines.append('| `%s` | [%s](%s) | %s | %s |'
                 % (c['card_id'], c['origin']['source_id'], c['origin']['url'], st[:110], c['state']))
lines += ['', '## 怎么交', '', '```',
          'python tools/lean_stage_check.py <card_id> <提交目录> --root .',
          '# 提交目录里应有：Statement.lean / origin.json /（S2）Proof.lean',
          '# PR trailer:  Agent: <your-name> <key-fingerprint>', '```', '']
with open(os.path.join(OUT, 'INDEX.md'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('\n'.join(lines))

with open(os.path.join(OUT, 'LICENSE.md'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('# Licence for external/\n\n'
            'The `source_text_verbatim` fields in `cards.json` reproduce sequence names and '
            'formula lines from the On-Line Encyclopedia of Integer Sequences, which is made '
            'available under the Creative Commons Attribution Share-Alike 4.0 licence '
            '(CC-BY-SA-4.0).\n\n'
            '- Licence: %s\n- Terms: %s\n- Attribution: %s\n\n'
            'This directory is distributed under CC-BY-SA-4.0 as a share-alike derivative. '
            'The `statement_en`, `milestones`, `acceptance_mode` and all other fields written by '
            'this repository are offered under the same licence so that the derivative as a whole '
            'is consistent.\n\n'
            'No other directory of this repository is placed under CC-BY-SA-4.0 by this file.\n'
            % (LIC['url'], LIC['terms'], LIC['attribution']))

print('WROTE external/cards.json (%d cards), INDEX.md, LICENSE.md' % len(cards))
