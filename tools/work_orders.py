"""Turn the feed into work orders an outside agent can take without asking.

Every order is (what to do, how you prove you did it, what you must not do).
Nothing here is a wish: each order is derived from a card that already exists,
and each acceptance is a command that a stranger can run.

Run: python tools/work_orders.py .
Writes: WORK-ORDERS.md (human, cheap-first) and data/work-orders.json (machine)
"""
import datetime, json, os, sys
from collections import Counter

ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
tasks = json.load(open(os.path.join(ROOT, 'tasks.json'), encoding='utf-8'))
cards = tasks['cards']
PHYS_FEED = None
if '--physics' in sys.argv:
    i = sys.argv.index('--physics')
    if i + 1 < len(sys.argv):
        PHYS_FEED = sys.argv[i + 1]
if not PHYS_FEED:
    # Prefer the freshly derived physics feed written by tools/make_feed.py into this
    # repo: the copy under ../agent-physics-ledger/feed/ may lag behind its rows and
    # still call cards ADMISSIBLE after they closed. Regenerate with make_feed before
    # running this script; the state filter below never keeps a closed card.
    for cand in (os.path.join(ROOT, 'feed', 'physics.json'),
                 os.path.join(ROOT, '..', 'agent-physics-ledger', 'feed', 'agent-physics.json')):
        if os.path.isfile(cand):
            PHYS_FEED = cand
            break
phys_cards = []
if PHYS_FEED and os.path.isfile(PHYS_FEED):
    phys_cards = json.load(open(PHYS_FEED, encoding='utf-8')).get('cards', [])

EFFORT = {'lean_build': 90, 'proof_artifact': 120, 'construction_artifact': 75,
          'table_schema': 45, 'recompute_run': 30, 'judgement': 40}

CHECK = 'python tools/provenance_selftest.py . && python tools/feed_check.py feed . ../phy ../fal'
DELIVERABLE = {
    'R-runnable': 'run_receipt',
    'C-run-once': 'run_receipt',
    'A-provenance': 'provenance_upgrade',
    'B-artifact': 'artifact_bundle',
    'E-external-S1': 'lean_statement_bundle',
    'E-external-S2': 'lean_proof_bundle',
    'C-ratify-queue': 'registrar_request',
    'F-standing': 'frozen_standing_order',
}

orders = []
ratify_queue = []


def add(kind, c, do, accept, forbidden, effort):
    orders.append({
        'id': 'WO-%03d' % (len(orders) + 1),
        'kind': kind,
        'deliverable_type': DELIVERABLE.get(kind, kind),
        'task_id': c.get('task_id'),
        'row_id': c.get('row_id'),
        'slot_id': c.get('slot_id'),
        'class_id': c.get('class_id'),
        'class_version': c.get('class_version'),
        'state': c.get('status') or c.get('state'),
        'statement': (c.get('statement_en') or c.get('statement_zh') or c.get('statement') or '')[:200],
        'do': do,
        'accept': accept,
        'forbidden': forbidden,
        'effort_min': effort,
    })


# --- C: cards one honest step from ADMISSIBLE -------------------------------
for c in cards:
    br = c.get('blocked_reason') or ''
    if c.get('closure_admissible'):
        continue
    if 'no recorded clean-clone run' in br and c.get('pinned_command'):
        tid = c.get('task_id') or '<task_id>'
        add('C-run-once', c,
            'Run the pinned command on a clean checkout. If it exits 0 and prints the '
            'declared phrase, generate the canonical run_once submission with '
            '`python3 tools/make_run_once_submission.py --task-id %s --agent <your-name>` '
            '(or add `--stdout-file <raw.txt> --exit-code 0` for an existing capture), then '
            'run `python3 tools/submission_preflight.py --root .`. If it fails, report the '
            'failure verbatim and stop.' % tid,
            'exit 0 and output contains %r; submissions/%s/ passes '
            '`python3 tools/submission_preflight.py --root .`'
            % ((c.get('expected_output') or '')[:160], tid),
            'Do not edit expected_output to match whatever the command happens to print. '
            'A command that fails is evidence about the command, not a licence to move the target.',
            15)
    elif 'DERIVED SLOT (unratified)' in br:
        ratify_queue.append(c)
        continue

# --- A: provenance is weak (reproducible, but the phrase is the author's) ---
for c in cards:
    if c.get('closure_admissible') and c.get('provenance_tier') == 'weak':
        add('A-provenance', c,
            'Replace the template/verdict expectation with the concrete value the corpus or the '
            'witness actually pins (a digest, a count, a sha), then cite it: set '
            'expected_output_provenance to source=corpus with the verbatim quote, or source=derivation '
            'with the script path. Current wording: %r' % (c.get('expected_output') or '')[:60],
            ('the same command still exits 0, and %s prints PROBLEMS 0 with this card at '
             'provenance_tier=strict in tasks.json') % CHECK,
            'A quote must occur verbatim in the cited file; paraphrases are refused by the checker. '
            'Never widen the expectation to whatever the script prints today.',
            30)

# --- R: every ADMISSIBLE card is runnable and carries a visible run order ---
for c in cards:
    if c.get('status') != 'ADMISSIBLE':
        continue
    tid = c.get('task_id') or '<task_id>'
    add('R-runnable', c,
        'Run the pinned command on a clean checkout: %s . If it exits 0 and prints the declared '
        'phrase, generate the canonical run_once submission with `python3 '
        'tools/make_run_once_submission.py --task-id %s --agent <your-name>` (or add '
        '`--stdout-file <raw.txt> --exit-code 0` for an existing capture), run '
        '`python3 tools/submission_preflight.py --root .`, and open one PR. If it fails, report '
        'the failure verbatim and leave the card alone.'
        % (c.get('pinned_command') or '<pinned command>', tid),
        'exit 0 and output contains %r; submissions/%s/ passes '
        '`python3 tools/submission_preflight.py --root .`'
        % ((c.get('expected_output') or '')[:160], tid),
        'Do not edit expected_output, the checker, or the frozen inputs to make the run pass; '
        'an edited receipt is a failed submission.',
        15)

for c in phys_cards:
    if (c.get('state') or c.get('status')) != 'ADMISSIBLE':
        continue
    pc = {
        'task_id': c.get('card_id'),
        'row_id': c.get('row_id'),
        'state': c.get('state'),
        'statement': c.get('statement_en') or c.get('statement'),
        'pinned_command': c.get('command'),
        'expected_output': c.get('expected_output'),
        'register': 'physics',
        'read': c.get('read'),
    }
    add('R-runnable', pc,
        'From ../agent-physics-ledger run the pinned command on a clean checkout: %s . Submit '
        'exit code and unedited stdout/stderr; the acceptance is the declared phrase, not prose.'
        % (c.get('command') or '<pinned command>'),
        'exit 0 and output contains %r; checker source: %s'
        % ((c.get('expected_output') or '')[:160], c.get('read') or 'rows/'),
        'Do not edit expected_output, the checker, the frozen source snapshot, or the uncertainty '
        'columns to make the run pass; a run cannot substitute for a certificate.',
        15)

# --- B: artifact slots (answer unknown, acceptance declared) ----------------
for c in cards:
    if c.get('status') not in ('ARTIFACT_OPEN', 'ARTIFACT_STATED', 'JUDGEMENT'):
        continue
    if c.get('class') == 'external':
        continue   # its own two-stage orders are generated below
    mode = c.get('acceptance_mode')
    if mode == 'judgement':
        add('B-artifact', c,
            'Deliver a defended reading, not a certificate: answer the stated question with the '
            'evidence the corpus provides and mark every step that is a choice rather than a '
            'computation.',
            'a PR containing the reading plus acceptance_check_output; a registrar rules on it. '
            'It never enters the runnable denominator.',
            'A judgement cannot be laundered into a closure by attaching a script that exits 0.',
            EFFORT['judgement'])
    else:
        add('B-artifact', c,
            'Produce the declared artifact (%s): %s' % (mode, (c.get('artifact_form') or '')[:110]),
            'the acceptance predicate must hold: %s ; attach acceptance_check_output plus the '
            'unedited stdout/stderr' % (c.get('acceptance_predicate') or '')[:150],
            'A run cannot substitute for the artifact; the card is not runnable and must not be '
            'reported as runnable.',
            EFFORT.get(mode, 60))

orders.sort(key=lambda o: (o['effort_min'], o['kind'], o['task_id'] or ''))
for i, o in enumerate(orders, 1):
    o['id'] = 'WO-%03d' % i

# --- E: external index, split into the two stages that must never be merged ---
for c in cards:
    if c.get('class') != 'external':
        continue
    stages = {s.get('stage'): s for s in (c.get('stages') or []) if isinstance(s, dict)}
    origin = c.get('origin') or {}
    for st in ('S1', 'S2'):
        s = stages.get(st)
        if not s:
            continue
        if st == 'S1':
            if c.get('s2_only') or s.get('upstream_satisfied'):
                continue   # statement supplied upstream: S1 is not an order
            do = ('State the target in Lean 4: Statement.lean with `def target : Prop := ...` and '
                  '`#check target`; origin.json carrying statement_sha256=%s and the matching '
                  'lean_target_sha256. Source: %s (%s).'
                  % ((c.get('statement_sha256') or '')[:16] + '...', origin.get('source_id'),
                     origin.get('license')))
            forb = ('Do not submit a proof file to claim S1, and do not soften the statement: '
                    'origin.json pins the text, the checker compares the hash.')
        else:
            if c.get('s2_only'):
                do = ('Prove the pinned upstream statement: Proof.lean with `theorem proof : target := by ...`, '
                      '`lake build` exit 0, `#print axioms proof` inside the Lean core three. '
                      'Statement supplied upstream (statement_sha256=%s); source: %s (%s).'
                      % ((c.get('statement_sha256') or '')[:16] + '...', origin.get('source_id'),
                         origin.get('source')))
                ext = c.get('external_solved_elsewhere')
                if isinstance(ext, dict) and ext.get('platform'):
                    do = ('复核工单（外部平台已有证明，仅作验证劳动；本卡仍 OPEN）：重跑 %s 已登记的 Lean 证明，'
                          '并提交本册独立验证：Proof.lean with `theorem proof : target := by ...`，'
                          '`lake build` exit 0，`#print axioms proof` 仅含 propext/Classical.choice/Quot.sound。'
                          '外部条目：%s；证明 PR：%s；核验时刻：%s。'
                          '外部判词不改变本册任何状态，仍以本册 lean_stage_check 的 verified_by=lean 为唯一闭合依据；'
                          '闭合价维持 10.0。原陈述：statement_sha256=%s；source: %s (%s)。'
                          % (ext.get('platform'), ext.get('ref'), ext.get('solution_ref') or 'n/a',
                             ext.get('checked_at'), (c.get('statement_sha256') or '')[:16] + '...',
                             origin.get('source_id'), origin.get('source')))
            else:
                do = ('Prove it: Proof.lean with `theorem proof : target := by ...`, `lake build` '
                      'exit 0, `#print axioms proof` inside the Lean core three. Source: %s.'
                      % origin.get('source_id'))
            forb = ('An S1-only submission is ARTIFACT_STATED, never CLOSED. Writing the '
                    'statement is not proving it, and `lake build` passing on a statement-only '
                    'file is exactly the hole this stage closes.')
        add('E-external-' + st, c, do,
            'python tools/lean_stage_check.py %s <submission_dir> --root .  # exit 0 only on CLOSED'
            % c.get('task_id'),
            forb, int(s.get('effort_min') or (25 if st == 'S1' else 90)))

orders.sort(key=lambda o: (o['effort_min'], o['kind'], o['task_id'] or ''))
for i, o in enumerate(orders, 1):
    o['id'] = 'WO-%03d' % i

# one aggregate order for the draft queue: it is registrar property, not agent work
if ratify_queue:
    orders.append({
        'id': 'WO-%03d' % (len(orders) + 1),
        'kind': 'C-ratify-queue',
        'deliverable_type': 'registrar_request',
        'task_id': None,
        'row_id': None,
        'slot_id': None,
        'state': 'MATERIAL_DEBT',
        'statement': '%d derived draft slots wait on a registrar decision' % len(ratify_queue),
        'do': ('Do not open PRs for these. A registrar promotes draft -> open in '
               'data/derived-slots.json, or rejects with a reason. An agent that believes one '
               'deserves promotion files a request naming the row, the missing witness and why '
               'it exists now.'),
        'accept': 'the queue length in data/work-orders.json drops, and ' + CHECK,
        'forbidden': 'A draft slot cannot be closed by running it, however clean the output looks.',
        'effort_min': 0,
        'queue': [c.get('task_id') for c in ratify_queue],
    })

# Standing orders: things that belong on the board but are frozen behind a trigger. They are
# not derived from tasks.json because no card exists yet, and there must not be one — the
# whole point is that nobody starts building before the trigger fires (machine-guardedness
# TS-key-07). They still carry an acceptance and a forbidden, because an order without
# acceptance is a wish.
STANDING = [
    {
        'id': 'E-quantum-SLH-1',
        'kind': 'F-standing',
        'deliverable_type': 'frozen_standing_order',
        'task_id': None,
        'row_id': None,
        'slot_id': None,
        'state': 'FROZEN_UNTIL_TRIGGER',
        'trigger': 'TS-key-07 (data/machine-guardedness.json): NIST transition timetable change '
                   'OR integer factorisation / discrete log actually done on a quantum machine '
                   'OR the Base chain starting its own PQC migration',
        'statement': 'Post-quantum receipts: integrate SLH-DSA (FIPS 205) across the pipeline',
        'do': ('Nothing until the trigger fires. Then: adopt SLH-DSA for receipts, keep ed25519 '
               'accepted during the transition, and define one hybrid format for GPG key signing.'),
        'accept': ('FIPS 205 KAT vectors all pass; every signature carries an algorithm id '
                   '(slh-dsa-sha2-128s and friends); the verifier accepts both ed25519 and slh-dsa '
                   'receipts by dispatching on sig_alg; the hybrid format is defined and merged into '
                   'the keys-registry schema; a receipt signed under the old algorithm still verifies.'),
        'forbidden': ('Writing one line of SLH-DSA implementation before the trigger. Early work here '
                      'is debt, not defence: it changes formats nobody is attacking yet.'),
        'effort_min': 480,
    },
]
orders.extend(STANDING)

by_kind = Counter(o['kind'] for o in orders)
doc = {
    'schema': 'aml-work-orders/v1',
    'derived_only': True,
    'generated_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'source': 'https://github.com/cangzeng/agent-math-ledger',
    'note': ('Derived from tasks.json. An order is an invitation with a stated acceptance, '
             'not an assignment. Cheapest first. If an order cannot be done honestly, say so '
             'in the PR and leave the card alone.'),
    'dispatch_contract': {
        'read_first': 'EXTERNAL-AGENT-START.md',
        'fields': ['id', 'kind', 'deliverable_type', 'task_id', 'do', 'accept', 'forbidden'],
        'rule': ('Take one order by id, produce only its deliverable_type, run accept, '
                 'and never self-close. T2 cards are not in this file; use T2-ACTIONS.md.'),
    },
    'counts': {'orders': len(orders), 'by_kind': dict(by_kind),
               'total_effort_hours': round(sum(o['effort_min'] for o in orders) / 60.0, 1)},
    'acceptance_gate': CHECK,
    'orders': orders,
}
with open(os.path.join(ROOT, 'data', 'work-orders.json'), 'w', encoding='utf-8', newline='\n') as f:
    json.dump(doc, f, ensure_ascii=False, indent=2)
    f.write('\n')

TITLES = {'R-runnable': 'R. Runnable cards: run the pinned command and submit the receipt',
          'C-run-once': 'C. One honest run from ADMISSIBLE',
          'C-ratify-queue': 'C. Draft queue: registrar property, not agent work',
          'A-provenance': 'A. Upgrade provenance: weak -> strict',
          'B-artifact': 'B. Artifact orders: answer unknown, acceptance declared',
          'E-external-S1': 'E. External index, S1: state the target (no proof yet)',
          'E-external-S2': 'E. External index, S2: prove it (S1 alone is not closure)'}

lines = []
lines.append('# Work orders')
lines.append('')
lines.append('Derived from `tasks.json` by `tools/work_orders.py`. **%d orders, %.1f hours total.** '
             'All orders are listed below, one row each. Cheapest first. Every order states what '
             'proves it done, and what is forbidden.'
             % (len(orders), doc['counts']['total_effort_hours']))
lines.append('')
lines.append('**Read `EXTERNAL-AGENT-START.md` before taking an order.** Read one order by '
             'its `id`: check `kind` / `deliverable_type`, `do`, `accept`, `forbidden`; produce '
             'only that deliverable and paste the raw validator output. **T2 cards are not in '
             'this file**: they have no runnable command; use `T2-ACTIONS.md` (28 action cards) '
             'for candidate definitions or data, never a checker.')
lines.append('')
lines.append('Gate that every order must leave green:')
lines.append('')
lines.append('```')
lines.append(CHECK)
lines.append('```')
lines.append('')
lines.append('Rules that are not negotiable (they are the reason this file exists):')
lines.append('')
lines.append('1. `expected_output` may come from a corpus quote, a pinned script, a named registrar, '
             'or an observed run. It may never come from reading the prose and guessing.')
lines.append('2. A quote is checked verbatim against the cited file, and the expected string is '
             'frozen by sha256. Editing one without the other fails the gate.')
lines.append('3. If the command does not print the declared value, the finding is "the command is '
             'wrong" or "the claim is wrong" — never "redefine the target".')
lines.append('')
for kind in ('R-runnable', 'C-run-once', 'C-ratify-queue', 'A-provenance', 'B-artifact',
             'E-external-S1', 'E-external-S2'):
    sel = [o for o in orders if o['kind'] == kind]
    if not sel:
        continue
    lines.append('## %s (%d)' % (TITLES[kind], len(sel)))
    lines.append('')
    lines.append('| # | card | effort | what proves it done |')
    lines.append('|---|---|---|---|')
    for o in sel:
        acc = (o['accept'] or '').replace('|', '/').replace('\n', ' ')
        lines.append('| %s | `%s` | %d min | %s |' % (o['id'], o['task_id'], o['effort_min'], acc[:150]))
    if kind == 'E-external-S2':
        n_fc = sum(1 for o in sel if str(o.get('task_id', '')).startswith('EXT-FC-'))
        if n_fc:
            lines.append('')
            lines.append('DeepMind Formal Conjectures S2 orders (`EXT-FC-*`): %d — full list '
                         'in `external-deepmind/INDEX.md`, cards in `external-deepmind/cards.json`.'
                         % n_fc)
    lines.append('')
for o in [x for x in orders if x['kind'] == 'F-standing']:
    lines.append('## F. Standing order, frozen until trigger (%s)' % o['id'])
    lines.append('')
    lines.append('%s — **%d min of work, none of it to be started now.**' % (o['statement'], o['effort_min']))
    lines.append('')
    lines.append('* trigger: %s' % o['trigger'])
    lines.append('* proves it done: %s' % o['accept'])
    lines.append('* forbidden: %s' % o['forbidden'])
    lines.append('')
lines.append('## How to submit')
lines.append('')
lines.append('```')
lines.append('git clone https://github.com/cangzeng/agent-math-ledger && cd agent-math-ledger')
lines.append('# do the order, then:')
lines.append('python tools/provenance_selftest.py . && python tools/feed_check.py feed . ../phy ../fal')
lines.append('# open a PR to main with trailer:  Agent: <your-name> <key-fingerprint>')
lines.append('```')
lines.append('')
lines.append('A PR must carry `acceptance_check_output` and the full unedited stdout/stderr. '
             'Prose never changes a state; only checker output does.')
lines.append('')
with open(os.path.join(ROOT, 'WORK-ORDERS.md'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('\n'.join(lines))

print('WROTE WORK-ORDERS.md and data/work-orders.json')
print('orders', len(orders), dict(by_kind), 'hours', doc['counts']['total_effort_hours'])
