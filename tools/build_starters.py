#!/usr/bin/env python3
"""Build 50-character human summaries and minimal format samples for work orders.

Scope is the full exposed pool: all work orders (including T0 and the physics
R-runnable orders), minus the registrar-only `C-ratify-queue` and the frozen
`F-standing`; plus all 28 T2 action cards and the 1 supplementary 0209 split
action. T0 work orders are included with summaries and samples, not excluded.

Samples are format skeletons only.  They are NOT expected_output, NOT
provenance, and never replace the order's validator/accept command.

Run:
  python3 tools/build_starters.py . --write
  python3 tools/build_starters.py . --check
  python3 tools/build_starters.py . --selftest
"""
import argparse
import collections
import glob
import json
import os
import sys

SCHEMA = 'aml-work-order-starters/v1'
SOURCE = 'https://github.com/cangzeng/agent-math-ledger'
SKIP_KINDS = ('C-ratify-queue', 'F-standing')

GROUP_ORDER = [
    'E-external-S1', 'E-external-S2', 'B-artifact', 'A-provenance', 'C-run-once', 'R-runnable',
    'T2/data_artifact', 'T2/formalization_rfp', 'T2/formalization_compete',
    'T2/research_definition', 'T2/supplementary_split',
]
GROUP_TITLES = {
    'E-external-S1': 'E-external-S1 — Lean 4 statement bundle (51)',
    'E-external-S2': 'E-external-S2 — Lean 4 proof bundle (151)',
    'B-artifact': 'B-artifact — declared artifact bundle (230)',
    'A-provenance': 'A-provenance — strict provenance upgrade',
    'C-run-once': 'C-run-once — one honest run from ADMISSIBLE (1)',
    'R-runnable': 'R-runnable — pinned-command receipts',
    'T2/data_artifact': 'T2 data bounty — manifest + evidence (9)',
    'T2/formalization_rfp': 'T2 formalization RFP — candidate definition draft (5)',
    'T2/formalization_compete': 'T2 formalization competition — competing draft (2)',
    'T2/research_definition': 'T2 research definition — candidate research contract (12)',
    'T2/supplementary_split': 'T2 supplementary — 0209 split proposal (1)',
}

TEMPLATES = {
    'lean_s1': (
        'submissions/<card_id>/origin.json + Statement.lean\n'
        '  origin.json: {"statement_sha256":"<order do 中给出的 hash>","lean_target_sha256":"<sha256(Statement.lean)>"}\n'
        '  Statement.lean: def target : Prop := <题面>\n'
        '                  #check target\n'
        '  # 只交 S1 陈述；不要 Proof.lean，不要 sorry/axiom/admit'
    ),
    'lean_s2': (
        'submissions/<card_id>/origin.json（如 checker 要求）+ Proof.lean\n'
        '  Proof.lean: theorem proof : target := by ...\n'
        '  # lake build exit 0；#print axioms proof 只用 Lean core 三公理\n'
        '  # 不要改上游钉死的 statement；不要交 S1-only 冒充 CLOSED'
    ),
    'artifact': (
        'submissions/<task_id>/README.md + run.py + stdout.txt + stderr.txt + exit_code.txt + acceptance_check_output.txt\n'
        '  README.md 写明工件、定义域/界、脚本入口、复算方式；stdout/stderr 不编辑；\n'
        '  acceptance_check_output.txt 贴该 order accept 命令的原始输出。'
    ),
    'run_receipt': (
        'submissions/<task_id>/ 五件：receipt.json origin.json stdout.txt command.txt exit_code.txt\n'
        '  python3 tools/make_run_once_submission.py --task-id <task_id> --agent <your-name>\n'
        '  # 自动跑钉死命令、写 LF 无 BOM stdout、计算 stdout_sha256/bytes 与 origin 锚点\n'
        '  # 已有原始输出可加 --stdout-file raw_stdout.txt --exit-code 0（自动去 BOM/规范换行）\n'
        '  # 不要手抄哈希；不要用 PowerShell 5.1 Out-File -Encoding utf8（会偷偷加 BOM）\n'
        '  python3 tools/submission_preflight.py --root .  # 提交前全量预检'
    ),
    'provenance_upgrade': (
        '在 PR 中替换 expected_output_provenance：\n'
        '  source=corpus 时附原文逐字引用与文件/行号；source=derivation 时附脚本路径\n'
        '  不改 expected_output；运行 order accept 中的校验命令并贴原始输出\n'
        '  PR 中给出 provenance_tier=strict 的机检证据'
    ),
    'physics_receipt': (
        'cd ../agent-physics-ledger && <order do 中的 pinned command>\n'
        '  # 保存 exit_code.txt、未编辑 stdout.txt/stderr.txt；stdout 必须含该 order accept 的声明短语\n'
        '  # 不改 checker / expected_output / 冻结快照'
    ),
    't2_data': (
        'submissions/t2/<row_id>/<slot_id>/manifest.json + evidence files\n'
        '  {\n'
        '    "schema": "aml-t2-data-submission/v1",\n'
        '    "action_id": "<T2-ACT-...>",\n'
        '    "card_id": "<ROW-.../SLOT>",\n'
        '    "author": {"github_account": "<your-account>"},\n'
        '    "summary": "<what this evidence answers>",\n'
        '    "provenance": {"source_url": "https://...", "retrieved_at": "YYYY-MM-DD", "locator": "page/table"},\n'
        '    "files": [{"path": "evidence.txt", "sha256": "<64-hex>"}],\n'
        '    "limitations": ["..."]\n'
        '  }\n'
        '  # author 用于 progress/badge 归属；形状有效 DATA_SUBMISSION_WELL_FORMED 不是接受'
    ),
    't2_definition': (
        'proposals/formalization-<ROW>-<SLOT>-<slug>.json（aml-formalization-proposal/v1）\n'
        '  {"schema": "aml-formalization-proposal/v1",\n'
        '   "proposal_id": "form-<row>-<slot>-<slug>",\n'
        '   "author": {"github_account": "<your-account>"},\n'
        '   "target": {"row_id": "...", "slot_id": "...", "obligation_quote": "...", "obligation_sha256": "...", "source_anchor": "..."},\n'
        '   "candidate_definition": {...}, "provenance_anchors": [...],\n'
        '   "formalization_motivation": "...", "receipt_compatibility": {...},\n'
        '   "ambiguity_register": [...], "failure_and_refutation": {...},\n'
        '   "coexistence": {...}, "status": "CANDIDATE_DRAFT"}\n'
        '  # 完整字段照 proposals/formalization-ROW-2026-0002-D2.json；DRAFT_VALID 不是 pin'
    ),
    't2_split': (
        'proposals/split-<slug>.json（aml-task-split-proposal/v1）\n'
        '  {"schema": "aml-task-split-proposal/v1",\n'
        '   "proposal_id": "split-<slug>",\n'
        '   "author": {"github_account": "<your-account>"},\n'
        '   "parent": {"pin_id": "pin-0209-t1-search-2026-12-25", ...},\n'
        '   "children": [...], "coverage": {...}, "coexistence": {...},\n'
        '   "status": "SPLIT_DRAFT"}\n'
        '  # 完整字段照 proposals/split-ROW-2026-0209-T1-search.json；SPLIT_DRAFT_VALID 不注册子卡'
    ),
}

LANE_GROUP = {
    'data_artifact': 'T2/data_artifact',
    'formalization_rfp': 'T2/formalization_rfp',
    'formalization_compete': 'T2/formalization_compete',
    'research_definition': 'T2/research_definition',
    'split_proposal': 'T2/supplementary_split',
}


def load_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def short(text, n=50):
    s = ' '.join((text or '').split())
    if len(s) <= n:
        return s
    return s[:n - 1] + '…'


def is_physics_order(o):
    return str(o.get('task_id') or '').startswith('PHY-')


def sample_for_work_order(o):
    kind = o.get('kind')
    task = o.get('task_id') or ''
    if kind == 'E-external-S1':
        return 'lean_s1', (
            'submissions/%s/origin.json + Statement.lean\n'
            '  origin.json: {"statement_sha256":"<order do 中给出的 hash>","lean_target_sha256":"<sha256(Statement.lean)>"}\n'
            '  Statement.lean: def target : Prop := ...  #check target' % task)
    if kind == 'E-external-S2':
        return 'lean_s2', (
            'submissions/%s/Proof.lean\n'
            '  theorem proof : target := by ...\n'
            '  # lake build exit 0；#print axioms proof 只用 Lean core 三公理' % task)
    if kind == 'B-artifact':
        return 'artifact', TEMPLATES['artifact'].replace('<task_id>', task)
    if kind == 'A-provenance':
        return 'provenance_upgrade', TEMPLATES['provenance_upgrade']
    if kind == 'C-run-once':
        return 'run_receipt', TEMPLATES['run_receipt'].replace('<task_id>', task)
    if kind == 'R-runnable':
        if is_physics_order(o):
            return 'physics_receipt', TEMPLATES['physics_receipt']
        return 'run_receipt', TEMPLATES['run_receipt'].replace('<task_id>', task)
    return 'generic', '按 order 的 do / accept / forbidden 交付；不要自创 schema。'


def summary_for_work_order(o):
    kind = o.get('kind')
    task = o.get('task_id') or ''
    if kind == 'E-external-S1':
        return '为 %s 写 Lean 4 陈述 Statement.lean + origin.json，只过 S1。' % task
    if kind == 'E-external-S2':
        return '为 %s 写 Proof.lean 证明上游钉死命题，lake build 通过且只用核心公理。' % task
    if kind == 'B-artifact':
        return '为 %s 交工件包：%s' % (task, short(o.get('statement') or o.get('do'), 34))
    if kind == 'A-provenance':
        return '为 %s 交 strict provenance 升级：改 expected_output_provenance 并附可核验引用/脚本。' % task
    if kind == 'C-run-once':
        return '在干净克隆跑 %s 的钉死命令，交原始 stdout/stderr 与退出码。' % task
    if kind == 'R-runnable':
        if is_physics_order(o):
            return '在 physics 仓干净克隆跑 %s 命令，交原始输出与退出码。' % task
        return '在干净克隆跑 %s 的钉死命令，交原始 stdout/stderr 与退出码。' % task
    return short(o.get('do') or o.get('statement'), 50)


def sample_for_t2(a, supplementary=False):
    lane = a.get('lane')
    if supplementary or lane == 'split_proposal':
        return 't2_split', TEMPLATES['t2_split']
    if lane == 'data_artifact':
        return 't2_data', (
            'submissions/t2/%s/%s/manifest.json + evidence files\n'
            '  {"schema":"aml-t2-data-submission/v1","action_id":"%s","card_id":"%s",\n'
            '   "author":{"github_account":"<your-account>"},"summary":"...",\n'
            '   "provenance":{"source_url":"https://...","retrieved_at":"YYYY-MM-DD","locator":"..."},\n'
            '   "files":[{"path":"evidence.txt","sha256":"<64-hex>"}],"limitations":["..."]}'
            % (a.get('row_id'), a.get('slot_id'), a.get('action_id'), a.get('card_id')))
    return 't2_definition', TEMPLATES['t2_definition']


def summary_for_t2(a, supplementary=False):
    lane = a.get('lane')
    card = a.get('card_id') or ''
    if supplementary or lane == 'split_proposal':
        return '按 0209 已 pin 父定义交拆解提案，过 SPLIT_DRAFT_VALID，不注册子卡。'
    if lane == 'data_artifact':
        return '为 %s 交数据 manifest + 证据，过形状预检；不是接受。' % card
    if lane == 'formalization_rfp':
        return '为 %s 写候选定义草稿，过 DRAFT_VALID；不是 pin。' % card
    if lane == 'formalization_compete':
        return '为 %s 写竞争性候选定义草稿，过 DRAFT_VALID；不是 pin。' % card
    return '为 %s 写研究契约候选定义草稿，过 DRAFT_VALID；不是 pin。' % card


def build_starters(root):
    audit = load_json(os.path.join(root, 'data', 'admissibility-audit.json'))
    t0 = {c['card_id'] for c in audit.get('cards', []) if c.get('tier') == 'T0'}
    work_orders = load_json(os.path.join(root, 'data', 'work-orders.json'))['orders']
    t2 = load_json(os.path.join(root, 'data', 't2-actions.json'))
    entries = []
    excluded_non_external = 0
    for o in work_orders:
        if o.get('kind') in SKIP_KINDS:
            excluded_non_external += 1
            continue
        sample_kind, sample = sample_for_work_order(o)
        entries.append({
            'id': o['id'],
            'source': 'work_order',
            'group': o['kind'],
            'task_id': o.get('task_id'),
            'row_id': o.get('row_id'),
            'slot_id': o.get('slot_id'),
            't0': o.get('task_id') in t0,
            'deliverable_type': o.get('deliverable_type'),
            'summary_zh': summary_for_work_order(o),
            'sample_kind': sample_kind,
            'minimal_sample': sample,
            'validate': o.get('accept'),
            'effort_min': o.get('effort_min'),
            'read': 'WORK-ORDERS.md / data/work-orders.json',
        })
    for a in t2.get('actions', []):
        if a.get('status', 'open') != 'open':
            continue
        sample_kind, sample = sample_for_t2(a, supplementary=False)
        entries.append({
            'id': a['action_id'],
            'source': 't2_action',
            'group': LANE_GROUP.get(a.get('lane'), 'T2/supplementary_split'),
            'task_id': a.get('card_id'),
            'row_id': a.get('row_id'),
            'slot_id': a.get('slot_id'),
            'deliverable_type': a.get('deliverable_type'),
            'summary_zh': summary_for_t2(a, supplementary=False),
            'sample_kind': sample_kind,
            'minimal_sample': sample,
            'validate': a.get('validate_command'),
            'effort_min': a.get('effort_min'),
            'read': 'T2-ACTIONS.md / data/t2-actions.json',
        })
    for a in t2.get('supplementary_actions', []):
        if a.get('status', 'open') != 'open':
            continue
        sample_kind, sample = sample_for_t2(a, supplementary=True)
        entries.append({
            'id': a['action_id'],
            'source': 't2_supplementary',
            'group': 'T2/supplementary_split',
            'task_id': a.get('card_id'),
            'row_id': a.get('row_id'),
            'slot_id': a.get('slot_id'),
            'deliverable_type': a.get('deliverable_type'),
            'summary_zh': summary_for_t2(a, supplementary=True),
            'sample_kind': sample_kind,
            'minimal_sample': sample,
            'validate': a.get('validate_command'),
            'effort_min': a.get('effort_min'),
            'read': 'T2-ACTIONS.md / data/t2-actions.json',
        })

    def order_key(item):
        try:
            g = GROUP_ORDER.index(item['group'])
        except ValueError:
            g = len(GROUP_ORDER)
        ident = item['id']
        num = 0
        if ident.startswith('WO-'):
            try:
                num = int(ident[3:])
            except ValueError:
                num = 0
        return (g, num, ident)

    entries.sort(key=order_key)
    t0_included = sum(1 for x in entries if x['source'] == 'work_order' and x.get('t0'))
    counts = {
        'work_orders': sum(1 for x in entries if x['source'] == 'work_order'),
        't2_actions': sum(1 for x in entries if x['source'] == 't2_action'),
        'supplementary_actions': sum(1 for x in entries if x['source'] == 't2_supplementary'),
        'total': len(entries),
        't0_work_orders_included': t0_included,
        'excluded_t0_work_orders': 0,
        'excluded_non_external_work_orders': excluded_non_external,
    }
    phy_runnable = sum(1 for x in entries if x['group'] == 'R-runnable' and str(x.get('task_id') or '').startswith('PHY-'))
    return {
        'schema': SCHEMA,
        'derived_only': True,
        'source': SOURCE,
        'rule': ('Format starters only: not expected_output, not provenance, not acceptance. '
                 'All work orders are included, including all T0 work orders and the %d physics R-runnable orders. '
                 'Always run the entry validator.' % phy_runnable),
        'counts': counts,
        'templates': TEMPLATES,
        'entries': entries,
    }


def render_md(doc):
    phy_runnable = sum(1 for x in doc['entries'] if x['group'] == 'R-runnable' and str(x.get('task_id') or '').startswith('PHY-'))
    lines = []
    lines.append('# WORK-ORDER-STARTERS')
    lines.append('')
    lines.append('**格式样例，不是 expected_output，不替代 validator。** '
                 '每条可派工单（含全部 T0）+ T2 行动卡配一份 50 字摘要和最小格式样例；'
                 '%d 条 physics `R-runnable` 保留。' % phy_runnable)
    lines.append('')
    lines.append('Generated by `tools/build_starters.py` from `data/work-orders.json`, '
                 '`data/admissibility-audit.json` and `data/t2-actions.json`. '
                 'Full per-entry fields: `data/work-order-starters.json`.')
    lines.append('')
    c = doc['counts']
    lines.append('## Counts')
    lines.append('')
    lines.append('| source | entries |')
    lines.append('|---|---:|')
    lines.append('| work orders (includes %d T0; %d physics) | %d |' % (
        c['t0_work_orders_included'], phy_runnable, c['work_orders']))
    lines.append('| T2 action cards | %d |' % c['t2_actions'])
    lines.append('| T2 supplementary | %d |' % c['supplementary_actions'])
    lines.append('| **total** | **%d** |' % c['total'])
    lines.append('')
    lines.append('Included: all %d T0 work orders are exposed and pickable with summaries and samples; '
                 'excluded: registrar/frozen work orders %d.' % (
                     c['t0_work_orders_included'], c['excluded_non_external_work_orders']))
    lines.append('')
    lines.append('## Template library (copy the shape, fill placeholders)')
    lines.append('')
    for kind in ['lean_s1', 'lean_s2', 'artifact', 'run_receipt', 'physics_receipt', 'provenance_upgrade', 't2_data', 't2_definition', 't2_split']:
        lines.append('### `%s`' % kind)
        lines.append('')
        lines.append('```text')
        lines.append(doc['templates'][kind])
        lines.append('```')
        lines.append('')
    for group in GROUP_ORDER:
        rows = [x for x in doc['entries'] if x['group'] == group]
        if not rows:
            continue
        title = GROUP_TITLES[group]
        if title.endswith(')'):
            title = title[:title.rfind(' (')]
        if group == 'R-runnable':
            title = 'R-runnable — pinned-command receipts'
        lines.append('## %s (%d)' % (title, len(rows)))
        lines.append('')
        lines.append('| id | task / card | effort | 50 字摘要 | 样例 | validate |')
        lines.append('|---|---|---:|---|---|---|')
        for x in rows:
            v = ' '.join((x.get('validate') or '').split()).replace('|', '/')
            if len(v) > 80:
                v = v[:77] + '...'
            effort = x.get('effort_min') if x.get('effort_min') is not None else ''
            lines.append('| `%s` | `%s` | %s | %s | `%s` | %s |' % (
                x['id'], x.get('task_id') or '', effort, x['summary_zh'], x['sample_kind'], v))
        lines.append('')
    lines.append('## Rule')
    lines.append('')
    lines.append('- Samples are format skeletons only; never edit `expected_output` or `accept` to match a sample.')
    lines.append('- T0 work orders are included with summaries and samples, and are pickable like any other work order.')
    lines.append('- %d physics `R-runnable` orders are included; do not silently drop them.' % phy_runnable)
    lines.append('')
    return '\n'.join(lines)


def write_outputs(root, doc):
    jpath = os.path.join(root, 'data', 'work-order-starters.json')
    mpath = os.path.join(root, 'WORK-ORDER-STARTERS.md')
    with open(jpath, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
        f.write('\n')
    with open(mpath, 'w', encoding='utf-8', newline='\n') as f:
        f.write(render_md(doc))


def check_outputs(root, doc):
    jpath = os.path.join(root, 'data', 'work-order-starters.json')
    mpath = os.path.join(root, 'WORK-ORDER-STARTERS.md')
    expected = {
        jpath: json.dumps(doc, ensure_ascii=False, indent=2) + '\n',
        mpath: render_md(doc),
    }
    bad = []
    for path, content in expected.items():
        if not os.path.isfile(path):
            bad.append((path, 'missing'))
            continue
        with open(path, encoding='utf-8') as f:
            actual = f.read()
        if actual != content:
            bad.append((path, 'differs'))
    return bad


def selftest(root):
    doc = build_starters(root)
    c = doc['counts']
    assert c == {
        'work_orders': 485, 't2_actions': 4, 'supplementary_actions': 1,
        'total': 490, 't0_work_orders_included': 19,
        'excluded_t0_work_orders': 0, 'excluded_non_external_work_orders': 2,
    }, c
    audit = load_json(os.path.join(root, 'data', 'admissibility-audit.json'))
    t0 = {x['card_id'] for x in audit['cards'] if x.get('tier') == 'T0'}
    work_orders = load_json(os.path.join(root, 'data', 'work-orders.json'))['orders']
    t0_order_ids = {o['id'] for o in work_orders if o.get('task_id') in t0}
    t0_entries = [x for x in doc['entries'] if x['source'] == 'work_order' and x.get('t0')]
    assert len(t0_order_ids) == 19 and len(t0_entries) == 19, (len(t0_order_ids), len(t0_entries))
    assert {x['id'] for x in t0_entries} == t0_order_ids
    assert len(t0) == 12, len(t0)
    phy = [x for x in doc['entries'] if str(x.get('task_id') or '').startswith('PHY-')]
    assert len(phy) == 16, len(phy)
    assert all(x['sample_kind'] == 'physics_receipt' for x in phy)
    r_nonphy = [x for x in doc['entries'] if x['group'] == 'R-runnable' and not str(x.get('task_id') or '').startswith('PHY-')]
    assert all(x['sample_kind'] == 'run_receipt'
               and x['minimal_sample'] == TEMPLATES['run_receipt'].replace('<task_id>', x['task_id'])
               for x in r_nonphy)
    phy_feed = load_json(os.path.join(root, 'feed', 'physics.json'))
    phy_state = {c.get('card_id'): c.get('state') for c in phy_feed.get('cards', [])}
    assert all(phy_state.get(x['task_id']) == 'ADMISSIBLE' for x in phy), 'closed physics card leaked into starters'
    assert all(x['summary_zh'] and x['minimal_sample'] and x['sample_kind'] for x in doc['entries'])
    assert len(doc['entries']) == len({x['id'] for x in doc['entries']})
    assert len(doc['entries']) == 490, len(doc['entries'])
    print('WORK-ORDER-STARTERS-SELFTEST OK 9 checks')


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('root', nargs='?', default='.')
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--selftest', action='store_true')
    args = ap.parse_args(argv)
    root = os.path.abspath(args.root)
    if args.selftest:
        selftest(root)
        return 0
    doc = build_starters(root)
    if args.write:
        write_outputs(root, doc)
        print('WORK-ORDER-STARTERS WRITE OK total=%d work_orders=%d t2=%d supplementary=%d' % (
            doc['counts']['total'], doc['counts']['work_orders'],
            doc['counts']['t2_actions'], doc['counts']['supplementary_actions']))
        return 0
    if args.check:
        bad = check_outputs(root, doc)
        if bad:
            for path, why in bad:
                print('WORK-ORDER-STARTERS CHECK FAILED: %s %s' % (path, why))
            return 1
        print('WORK-ORDER-STARTERS CHECK OK total=%d work_orders=%d t2=%d supplementary=%d' % (
            doc['counts']['total'], doc['counts']['work_orders'],
            doc['counts']['t2_actions'], doc['counts']['supplementary_actions']))
        return 0
    print('WORK-ORDER-STARTERS INFO total=%d' % doc['counts']['total'])
    return 0


if __name__ == '__main__':
    sys.exit(main())