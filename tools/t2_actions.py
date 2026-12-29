#!/usr/bin/env python3
"""Generate T2 action cards (proposal/data requests) from the audit + rows.

A T2 card is NOT a runnable work order: by definition it has neither a pinned
command nor a declared expected output.  A T2 action therefore never asks for a
checker or a verdict.  It asks only for one of three candidate deliverables:

  * data_artifact          -> a public, verifiable data/artifact submission;
  * formalization_*        -> an aml-formalization-proposal/v1 definition draft;
  * research_definition    -> a competing research-contract definition draft.

Every action keeps the obligation quote and its sha256, names the validator,
states the pass condition, and carries explicit forbiddens.  Generation is
deterministic; --check compares committed outputs byte-for-byte.

Run:
  python3 tools/t2_actions.py . --write
  python3 tools/t2_actions.py . --check
  python3 tools/t2_actions.py . --selftest
"""
import argparse
import hashlib
import json
import os
import sys

SCHEMA = 'aml-t2-actions/v1'
SOURCE = 'https://github.com/cangzeng/agent-math-ledger'
ISSUE_QUERY = ('https://github.com/cangzeng/agent-math-ledger/issues'
               '?q=is%3Aissue+label%3A%22help+wanted%22+T2+bounty')

DATA_META = {
    'ROW-2026-0001/O1': {
        'deliverable': '可解析的制品地址与时间戳记录：给出 URL/仓库位置、访问或归档时间戳，以及它如何对应本槽义务。',
        'triage_note': '缺外部数据：制品地址与时间戳本身未提供，无法解析或对账 URL。',
    },
    'ROW-2026-0001/O5': {
        'deliverable': '形式化陈述文件及其 sha256：文件内容必须对应本行目标命题的表述，并附原始出处。',
        'triage_note': '缺外部数据：形式化陈述文件与哈希未提供，无 artifact 可算。',
    },
    'ROW-2026-0001/O6': {
        'deliverable': '可重跑的检查器，或 k 个独立核验路径的结果记录：给出命令、输入、输出与退出码。',
        'triage_note': '缺外部数据：没有可重跑的检查器或 k 路核验结果记录。',
    },
    'ROW-2026-0007/Consistency': {
        'deliverable': '0.71 s / 0.71 ms 对应的原始实验日志：保留原始单位、运行记录与时间戳，足以说明量纲差异。',
        'triage_note': '缺外部数据：原始实验日志缺失，0.71 s / 0.71 ms 量纲尚未对齐。',
    },
    'ROW-2026-0196/T1-recompute': {
        'deliverable': 'Table 4.1 的 C, epsilon, kappa, s0 数值与 s1 的数值上界：原文页码或可核验转录。',
        'triage_note': '缺外部数据：Table 4.1 的 C, ε, κ, s0 未转录，s1 无数字上界。',
    },
    'ROW-2026-0197/T1-table': {
        'deliverable': '三张例外轨道特征表及各类的 link 类枚举：与卷内引用逐项对得上。',
        'triage_note': '缺外部数据：三张例外轨道特征表未提供，各表的 link 类未枚举。',
    },
    'ROW-2026-0198/T1-search': {
        'deliverable': 'charge 闭式与搜索盒 (order, dimension) 的有限数值界：闭式可读且界为数值。',
        'triage_note': '缺外部数据：charge 闭式未印在卷内，搜索盒 (order, dimension) 未给数值界。',
    },
    'ROW-2026-0202/T1-recompute': {
        'deliverable': 'primary DT table 及其约定：给出 2875 所引用的原表、列含义与体积约定。',
        'triage_note': '缺外部数据：primary DT table 与其约定不在本地，2875 仅为卷内引用。',
    },
    'ROW-2026-0211/T1-recompute': {
        'deliverable': '具体 sampled family 的整数转移矩阵：矩阵完整，可复算 Smith divisibility pattern。',
        'triage_note': '缺外部数据：具体 sampled family 的整数转移矩阵未提供。',
    },
}

FORMAL_META = {
    'ROW-2026-0002/D1': {
        'lane': 'formalization_rfp',
        'deliverable': '为 P=NP 或 P≠NP 的判决性证明证书写协议与编码的候选定义草稿；不预判 P vs NP 真假。',
        'triage_note': '(a) 缺数学定义：判决性证明证书的协议与编码尚未定义，可先写候选协议草稿。',
    },
    'ROW-2026-0002/D2': {
        'lane': 'formalization_compete',
        'deliverable': '为可复现核验程序与环境哈希写竞争性候选定义；可改进已有试点草案。',
        'triage_note': '(a) 缺数学定义：可复现核验程序与环境哈希的形式化验收未定义。',
        'existing_draft': 'proposals/formalization-ROW-2026-0002-D2.json',
    },
    'ROW-2026-0004/F': {
        'lane': 'formalization_rfp',
        'deliverable': '为“固定统一编码 F”写候选编码契约：对象、序列化、哈希与判据。',
        'triage_note': '(a) 缺数学定义：“固定统一编码 F”本身尚无定义。',
    },
    'ROW-2026-0005/Pi1': {
        'lane': 'formalization_rfp',
        'deliverable': '先固定编码方案，再写 TOT Π₂ 完全性推导证书的候选格式与判定接口。',
        'triage_note': '(a) 缺数学定义：TOT Π₂ 完全性推导证书要求先固定编码方案。',
    },
    'ROW-2026-0005/U1': {
        'lane': 'formalization_rfp',
        'deliverable': '为“可由第三方重跑的形式化核验程序与环境哈希”写候选格式契约。',
        'triage_note': '(a) 缺数学定义：第三方可重跑核验程序与环境哈希的格式未定义。',
    },
    'ROW-2026-0007/Pi-decisive': {
        'lane': 'formalization_rfp',
        'deliverable': '为判决性归约协议与可复核证书写候选定义；不预判 collapse 声称真假。',
        'triage_note': '(a) 缺数学定义：判决性归约协议与可复核证书未定义。',
    },
    'ROW-2026-0209/T1-search': {
        'lane': 'formalization_compete',
        'deliverable': '在已 pin 的 Prüfer 定义之外可提交竞争性候选定义；或提交 0209 的任务拆解提案（见 supplementary action）。',
        'triage_note': '(a) 缺数学定义：搜索对象与反例证书契约已由 pin-0209-t1-search-2026-12-25 钉住；可竞争定义或拆解。',
        'existing_draft': 'proposals/formalization-ROW-2026-0209-T1-search.json',
        'existing_pin': 'pin-0209-t1-search-2026-12-25',
    },
}

RESEARCH_META = {
    'ROW-2026-0015/L2-excl-rigidity': '为逐前提弱化与刚性失效写竞争性研究定义草案；该义务是开放数学工作。',
    'ROW-2026-0010/L2-excl-unbounded': '为逐变体失败或坍塌写竞争性研究定义草案；该义务是开放数学工作。',
    'ROW-2026-0199/T1-reprove': '为一般 hyper-Kähler cone 下 link 论证写研究定义草案；测度与对象仍待研究。',
    'ROW-2026-0200/T1-recompute': '为 flux profile 与 flux 背景流形写研究定义草案；需先做数学选择。',
    'ROW-2026-0201/T1-construct': '为更宽 collar 条件下的 mod-two 类写研究定义草案；良定义性尚无算例。',
    'ROW-2026-0203/T1-classify': '为紧 G2 流形拓扑分类（或障碍）写研究定义草案；这是开放问题。',
    'ROW-2026-0204/T1-flow': '为 Laplacian flow 长期行为与奇点形成写研究定义草案；分类未完成。',
    'ROW-2026-0205/T1-construct': '为几何来源的 filtered family 或 no-go 写研究定义草案。',
    'ROW-2026-0206/T1-construct': '为 Betti 有界、torsion 无界的 sampling tower 写研究定义草案。',
    'ROW-2026-0207/T1-prove': '为 rank r≥2 的 lim1=0 ⇒ bounded index 写研究定义草案。',
    'ROW-2026-0212/T1-construct': '为二维窗口等距采样常阈值例子写研究定义草案；构造本身开放。',
    'ROW-2026-0209/C2-counterexample-certificate-verifier': '为反例证书 (M, Lambda, W) 与有限非同构障碍写竞争性研究定义草案；必须定义有限障碍与截断一致性的区分，不交 checker/verdict。',
}

# Registrar actions: slots removed from the public bounty shelf rather than
# marked fulfilled.
WITHDRAWN_META = {
    'T2-ACT-ROW-2026-0007-Consistency': {
        'withdrawn_at': '2026-12-28',
        'withdrawn_reason': (
            'Registrar-owned SUSPENDED sample; the original 0.71 s / 0.71 ms '
            'experiment log is held only by the claimant and is not publicly '
            'available. Moved to internal registrar follow-up; not fulfilled.'
        ),
        'issue': 93,
    },
    'T2-ACT-ROW-2026-0196-T1-recompute': {
        'withdrawn_at': '2026-12-29',
        'withdrawn_reason': (
            '48h observation window expired; the only submission (PR #161) '
            'remained a template echo with no manifest or artifact, and no '
            'corrected submission arrived. Withdrawn from the public shelf and '
            'moved to internal registrar follow-up; not fulfilled.'
        ),
        'issue': 94,
    },
}

COMMON_FORMAL_FORBIDDEN = [
    'Do not submit a checker, run receipt, or verdict file as the deliverable; this action accepts only an aml-formalization-proposal/v1 JSON object.',
    'Do not pin, edit data/formalization-pins.json, rows/, tasks.json, feed/, data/admissibility-audit.json, or leaderboard.json.',
    'Do not claim CLOSED, DONE, T0, T1, closure credit, or a receipt; DRAFT_VALID is a candidate definition draft only. After merge, a landed external draft may be entered in data/t2-credit-ledger.json by the registrar for separate T2 draft credit.',
    'Do not copy placeholders or let a template answer stand in for the obligation; formalization_check.py refuses placeholders.',
]

DATA_FORBIDDEN = [
    'Do not submit a checker or a verdict; a T2 data action accepts a data/artifact manifest and its evidence only.',
    'Do not fabricate, paraphrase, or crop a screenshot into a number; use a public verifiable source with locator and date.',
    'Do not claim the card is T0/T1/CLOSED, that the data has been accepted, or that closure credit has been earned; the registrar reviews after submission. T2 draft credit is awarded only by the registrar hash-checked ledger after merge.',
    'Do not edit rows/, tasks.json, feed/, data/admissibility-audit.json, or leaderboard.json.',
]

SPLIT_FORBIDDEN = [
    'Do not submit a checker, proof, or verdict file; this action accepts only an aml-task-split-proposal/v1 JSON object.',
    'Do not register child cards, edit rows/, tasks.json, feed/, or data/admissibility-audit.json, or claim T0/T1 created.',
    'Do not change the pinned parent definition or edit data/formalization-pins.json.',
    'Do not claim semantic coverage has been ratified; registrar ratification remains manual. T2 draft credit is awarded only by the registrar hash-checked ledger after merge.',
]


def sha256_text(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def slot_map(row):
    slots = row.get('protocol_slots')
    if isinstance(slots, list):
        return {s.get('id'): s for s in slots if isinstance(s, dict)}
    if isinstance(slots, dict):
        return {str(k): v for k, v in slots.items() if isinstance(v, dict)}
    return {}


def _load_json(path):
    with open(path, encoding='utf-8') as fh:
        return json.load(fh)


def load_sources(root):
    audit = _load_json(os.path.join(root, 'data', 'admissibility-audit.json'))
    t2 = [c for c in audit.get('cards', []) if c.get('tier') == 'T2']
    if len(t2) != 28:
        raise ValueError('expected 28 T2 cards, got %d' % len(t2))
    rows = {}
    for c in t2:
        rid = c['row_id']
        if rid not in rows:
            rows[rid] = _load_json(os.path.join(root, 'rows', rid + '.json'))
    return t2, rows


def load_credit_ledger(root):
    """Read the registrar T2 credit ledger and index entries by action_id."""
    path = os.path.join(root, 'data', 't2-credit-ledger.json')
    ledger = _load_json(path)
    if ledger.get('schema') != 'aml-t2-credit-ledger/v1':
        raise ValueError('unexpected t2-credit-ledger schema: %r' % ledger.get('schema'))
    entries = ledger.get('entries')
    if not isinstance(entries, list):
        raise ValueError('t2-credit-ledger entries must be a list')
    by_action = {}
    for e in entries:
        aid = e.get('action_id')
        if not isinstance(aid, str) or not aid:
            raise ValueError('t2-credit-ledger entry missing action_id')
        by_action.setdefault(aid, []).append(e)
    return by_action


def _entry_summary(entries):
    return [{
        'entry_id': e.get('entry_id'),
        'actor': e.get('actor'),
        'path': e.get('path'),
        'sha256': e.get('sha256'),
        'weight': e.get('weight'),
    } for e in entries]


def _apply_status(action, entries):
    aid = action['action_id']
    if aid in WITHDRAWN_META:
        if entries:
            raise ValueError('withdrawn action %s also has ledger entries' % aid)
        meta = WITHDRAWN_META[aid]
        action.update({
            'status': 'withdrawn',
            'withdrawn_at': meta['withdrawn_at'],
            'withdrawn_reason': meta['withdrawn_reason'],
            'issue': meta['issue'],
        })
        return action
    if entries:
        action.update({
            'status': 'fulfilled',
            'fulfilled_by': _entry_summary(entries),
        })
    else:
        action['status'] = 'open'
    return action


def _apply_supplementary_status(action, entries):
    """The split lane is competitive coexistence: repeated landed drafts do not close it."""
    aid = action['action_id']
    if aid in WITHDRAWN_META:
        raise ValueError('supplementary action cannot be withdrawn here: %s' % aid)
    action['status'] = 'open'
    if entries:
        action['landed_deliveries'] = _entry_summary(entries)
    return action


def build_actions(root):
    t2, rows = load_sources(root)
    ledger_by_action = load_credit_ledger(root)
    known = set(DATA_META) | set(FORMAL_META) | set(RESEARCH_META)
    got = set(c['card_id'] for c in t2)
    if got != known:
        missing = sorted(got - known)
        extra = sorted(known - got)
        raise ValueError('T2 action metadata drift: missing=%s extra=%s' % (missing, extra))

    actions = []
    for c in sorted(t2, key=lambda x: x['card_id']):
        cid = c['card_id']
        rid, sid = cid.split('/', 1)
        slots = slot_map(rows[rid])
        if sid not in slots:
            raise ValueError('slot not found: %s' % cid)
        task = slots[sid].get('task')
        if not isinstance(task, str) or not task.strip():
            raise ValueError('slot task missing: %s' % cid)
        action_id = 'T2-ACT-%s-%s' % (rid, sid)
        base = {
            'action_id': action_id,
            'card_id': cid,
            'row_id': rid,
            'slot_id': sid,
            'obligation_quote': task,
            'obligation_sha256': sha256_text(task),
            'why_t2': c.get('blocking') or c.get('reason') or '',
            'authority': 'registrar',
            'changes_tier': False,
            'creates_verdict': False,
            'receipt_eligible': False,
        }
        if cid in DATA_META:
            meta = DATA_META[cid]
            manifest_path = 'submissions/t2/%s/%s/manifest.json' % (rid, sid)
            base.update({
                'triage_class': 'data-missing',
                'lane': 'data_artifact',
                'deliverable_type': 'aml-t2-data-submission/v1',
                'deliverable': meta['deliverable'],
                'triage_note': meta['triage_note'],
                'required_files': [manifest_path],
                'submission_path': manifest_path,
                'validate_command': (
                    'python3 tools/t2_data_submission_check.py --root . --card %s --manifest %s'
                    % (cid, manifest_path)),
                'pass_condition': (
                    'exit 0 and state=DATA_SUBMISSION_WELL_FORMED; shape-only check, NOT acceptance, '
                    'NOT a tier change, NOT receipt_eligible'),
                'forbidden': DATA_FORBIDDEN,
                'submission': (
                    'PR to main adding submissions/t2/%s/%s/manifest.json and its evidence files; '
                    'include the raw checker stdout and the Agent trailer.' % (rid, sid)),
                'notice': 'docs/BOUNTY-T2-DATA-2026-12-25.md',
                'issue_query': ISSUE_QUERY,
                'effort_min': 30,
            })
        else:
            is_research = cid in RESEARCH_META
            meta = RESEARCH_META[cid] if is_research else FORMAL_META[cid]
            lane = 'research_definition' if is_research else meta['lane']
            deliverable = meta if is_research else meta['deliverable']
            if is_research:
                triage_note = '(b) 缺数学定义：定义生产本身是研究；交竞争性研究定义草案，不是研究结论。'
            else:
                triage_note = meta['triage_note']
            draft_path = meta.get('existing_draft') if isinstance(meta, dict) else None
            action = dict(base)
            action.update({
                'triage_class': 'definition-b' if is_research else 'definition-a',
                'lane': lane,
                'deliverable_type': 'aml-formalization-proposal/v1',
                'deliverable': deliverable,
                'triage_note': triage_note,
                'required_files': ['proposals/formalization-%s-%s-<slug>.json' % (rid, sid)],
                'submission_path': 'proposals/formalization-%s-%s-<slug>.json' % (rid, sid),
                'validate_command': (
                    'python3 tools/formalization_check.py --root . --proposal '
                    'proposals/formalization-%s-%s-<slug>.json' % (rid, sid)),
                'pass_condition': (
                    'exit 0 and state=DRAFT_VALID (F1-F7 PASS); NOT ratified, NOT pinned, '
                    'changes_row_state=false, receipt_eligible=false'),
                'forbidden': list(COMMON_FORMAL_FORBIDDEN),
                'submission': (
                    'PR to main adding only the proposal file; include the raw judge output and '
                    'the Agent trailer.'),
                'effort_min': 60 if is_research else 45,
            })
            if draft_path:
                action['existing_draft'] = draft_path
            if isinstance(meta, dict) and meta.get('existing_pin'):
                action['existing_pin'] = meta['existing_pin']
                action['also_accepts'] = ['T2-ACT-%s-%s-split' % (rid, sid)]
            actions.append(action)
            continue
        actions.append(base)

    supplementary = []
    cid = 'ROW-2026-0209/T1-search'
    c = next(x for x in t2 if x['card_id'] == cid)
    rid, sid = cid.split('/', 1)
    slots = slot_map(rows[rid])
    task = slots[sid]['task']
    supplementary.append({
        'action_id': 'T2-ACT-ROW-2026-0209-T1-search-split',
        'parent_action_id': 'T2-ACT-ROW-2026-0209-T1-search',
        'card_id': cid,
        'row_id': rid,
        'slot_id': sid,
        'lane': 'split_proposal',
        'deliverable_type': 'aml-task-split-proposal/v1',
        'deliverable': (
            '在已 pin 的父定义 pin-0209-t1-search-2026-12-25 下提交任务拆解提案：'
            '每个子项写明 target_tier、coverage_role、缺少什么或可运行命令与 provenance。'),
        'obligation_quote': task,
        'obligation_sha256': sha256_text(task),
        'required_files': ['proposals/split-<slug>.json'],
        'submission_path': 'proposals/split-<slug>.json',
        'validate_command': 'python3 tools/task_split_check.py --root . --proposal proposals/split-<slug>.json',
        'pass_condition': (
            'exit 0 and state=SPLIT_DRAFT_VALID; parent pin=PINNED; children unregistered; '
            't0_created=false; t1_created=false'),
        'forbidden': SPLIT_FORBIDDEN,
        'submission': 'PR to main adding only the split proposal file; include the raw judge output and the Agent trailer.',
        'authority': 'registrar',
        'changes_tier': False,
        'creates_verdict': False,
        'receipt_eligible': False,
        'effort_min': 60,
    })

    by_lane = {}
    for a in actions:
        by_lane[a['lane']] = by_lane.get(a['lane'], 0) + 1
    by_triage_class = {}
    for a in actions:
        by_triage_class[a['triage_class']] = by_triage_class.get(a['triage_class'], 0) + 1

    known_action_ids = {a['action_id'] for a in actions + supplementary}
    unknown_ledger_ids = sorted(set(ledger_by_action) - known_action_ids)
    if unknown_ledger_ids:
        raise ValueError('t2-credit-ledger references unknown action_id(s): %s' % unknown_ledger_ids)
    for a in actions:
        _apply_status(a, ledger_by_action.get(a['action_id'], []))
    for a in supplementary:
        _apply_supplementary_status(a, ledger_by_action.get(a['action_id'], []))

    by_status = {}
    for a in actions:
        by_status[a['status']] = by_status.get(a['status'], 0) + 1
    doc = {
        'schema': SCHEMA,
        'derived_only': True,
        'source': SOURCE,
        'rule': (
            'T2 means no pinned command and no declared output. These are action cards for '
            'candidate data or candidate definitions, never checkers or verdicts. Only a '
            'registrar pins or changes a tier. action.status is derived from '
            'data/t2-credit-ledger.json; withdrawn is a registrar shelf action, never fulfillment.'),
        'counts': {
            'actions': len(actions),
            'by_lane': dict(sorted(by_lane.items())),
            'by_triage_class': dict(sorted(by_triage_class.items())),
            'by_status': dict(sorted(by_status.items())),
            'supplementary_actions': len(supplementary),
        },
        'global_forbidden': [
            'Never answer a T2 action with a checker, verdict, or prose-only file.',
            'Never pin, register child cards, or edit state files.',
            'Never claim CLOSED, DONE, T0, T1, closure credit, or a receipt. T2 draft credit is awarded only by the registrar hash-checked ledger after merge.',
        ],
        'actions': actions,
        'supplementary_actions': supplementary,
    }
    return doc


def render_markdown(doc):
    lines = []
    lines.append('# T2 action cards')
    lines.append('')
    st = doc['counts'].get('by_status', {})
    open_n = st.get('open', 0)
    fulfilled_n = st.get('fulfilled', 0)
    withdrawn_n = st.get('withdrawn', 0)
    lines.append('Generated by `tools/t2_actions.py` from `data/admissibility-audit.json`, `rows/`, '
                 'lane metadata, and `data/t2-credit-ledger.json`. **%d actions — %d open, %d fulfilled, '
                 '%d withdrawn** — these are not work orders: T2 cards have no runnable command, so a '
                 'checker or verdict is always the wrong deliverable.'
                 % (doc['counts']['actions'], open_n, fulfilled_n, withdrawn_n))
    lines.append('')
    lines.append('**Submit only OPEN actions.** Fulfilled actions already have at least one landed, '
                 'ledger-hashed T2 deliverable; withdrawn actions were removed from the public shelf '
                 'by the registrar and are not fulfillment claims. Pick one OPEN `T2-ACT-...` id, '
                 'produce only the named deliverable, run the listed validator, and submit via PR. '
                 '`DRAFT_VALID` / `DATA_SUBMISSION_WELL_FORMED` is a shape verdict only: it is never '
                 'an acceptance, never pins anything, and never changes a tier. After merge, a landed '
                 'external T2 deliverable may be entered by the registrar in '
                 '`data/t2-credit-ledger.json` for separate T2 draft credit.')
    lines.append('')
    lines.append('## T2 draft credit (separate from closure credit)')
    lines.append('')
    lines.append('Landed external T2 deliverables count on the leaderboard as **total_score = closure '
                 'credit + T2 draft credit**. T2 draft credit is never a closure, never changes a row '
                 'state or tier, and is zeroed for related actors under Art.9. Frozen lane weights:')
    lines.append('')
    lines.append('| lane | weight per landed deliverable |')
    lines.append('|---|---:|')
    lines.append('| `data_artifact` | 6.0 |')
    lines.append('| `split_proposal` | 6.0 |')
    lines.append('| `formalization_rfp` | 12.0 |')
    lines.append('| `formalization_compete` | 18.0 max (12.0 valid-draft base + 6.0 pin premium) |')
    lines.append('| `research_definition` | 18.0 |')
    lines.append('')
    lines.append('One credit per `(actor, action_id)`; artifacts must be on `main`, validator-valid, '
                 'author-bound to a registered external actor with an active ed25519 key, and hashed '
                 'in the registrar ledger. For `formalization_compete`, new entries follow '
                 '`docs/DECISION-2026-12-29-COMPETE-CREDIT-PR-D.md` (12.0 valid-draft base for '
                 'every landed valid candidate; +6.0 selection premium only for the canonical pin; '
                 'pre-2026-12-29 entries grandfathered). See '
                 '`docs/RULEBOOK-AMENDMENT-T2-SCORING-3X-2026-12-27.md` '
                 '(superseding the 2/2/4/6/6 seed weights in '
                 '`docs/RULEBOOK-AMENDMENT-T2-SCORING-2026-12-27.md`).')
    lines.append('')
    lines.append('## Counts by lane and status')
    lines.append('')
    lines.append('| lane | open | fulfilled | withdrawn | total | accepted deliverable |')
    lines.append('|---|---:|---:|---:|---:|---|')
    titles = {
        'data_artifact': '`aml-t2-data-submission/v1` manifest plus evidence files',
        'formalization_rfp': '`aml-formalization-proposal/v1` candidate definition draft',
        'formalization_compete': '`aml-formalization-proposal/v1` competing definition draft',
        'research_definition': '`aml-formalization-proposal/v1` research-contract draft',
    }
    for lane in ('data_artifact', 'formalization_rfp', 'formalization_compete', 'research_definition'):
        sel = [a for a in doc['actions'] if a['lane'] == lane]
        if sel:
            lines.append('| `%s` | %d | %d | %d | %d | %s |' % (
                lane,
                sum(1 for a in sel if a['status'] == 'open'),
                sum(1 for a in sel if a['status'] == 'fulfilled'),
                sum(1 for a in sel if a['status'] == 'withdrawn'),
                len(sel), titles[lane]))
    lines.append('| `split_proposal` | %d supplementary | 0 | 0 | %d | `aml-task-split-proposal/v1` draft (0209 only) |'
                 % (doc['counts']['supplementary_actions'], doc['counts']['supplementary_actions']))
    lines.append('')
    lines.append('## The six-field dispatch contract')
    lines.append('')
    lines.append('Every action carries the same fields as a work order, with the same reading order:')
    lines.append('')
    lines.append('1. `action_id` / `card_id` — exact identities; do not substitute another card.');
    lines.append('2. `deliverable_type` — the only accepted file type; anything else is refused.');
    lines.append('3. `deliverable` / `triage_note` — what is missing and what to produce.');
    lines.append('4. `validate_command` — run it locally before opening the PR.');
    lines.append('5. `pass_condition` — shape validity only; never acceptance, pin, or tier change.');
    lines.append('6. `forbidden` — read before writing; includes the no-checker / no-pin rules.');
    lines.append('')
    lines.append('Global forbiddens:')
    lines.append('')
    for x in doc['global_forbidden']:
        lines.append('- %s' % x)
    lines.append('')
    sections = (
        ('data_artifact', 'Data artifact actions: bounty'),
        ('formalization_rfp', 'Formalization RFP actions: write the missing candidate definition'),
        ('formalization_compete', 'Formalization competition actions: improve or compete with an existing draft'),
        ('research_definition', 'Research definition actions: competing research-contract drafts'),
    )
    for lane, title in sections:
        sel = [a for a in doc['actions'] if a['lane'] == lane and a['status'] == 'open']
        if not sel:
            continue
        lines.append('## OPEN — %s (%d)' % (title, len(sel)))
        lines.append('')
        lines.append('| action_id | card_id | deliverable | validate_command |')
        lines.append('|---|---|---|---|')
        for a in sel:
            d = a['deliverable'].replace('|', '/').replace('\n', ' ')
            v = a['validate_command'].replace('|', '/').replace('\n', ' ')
            lines.append('| `%s` | `%s` | %s | `%s` |' % (a['action_id'], a['card_id'], d, v))
        lines.append('')
        if lane == 'data_artifact':
            lines.append('Data bounty notice: `docs/BOUNTY-T2-DATA-2026-12-25.md`. '
                         'Public issue tracker query: %s' % ISSUE_QUERY)
            lines.append('')
    fulfilled = [a for a in doc['actions'] if a['status'] == 'fulfilled']
    if fulfilled:
        lines.append('## FULFILLED actions (%d) — do not submit again' % len(fulfilled))
        lines.append('')
        lines.append('Each row has at least one landed deliverable in `data/t2-credit-ledger.json`. '
                     'The ledger entry, not this table, is the credit authority.')
        lines.append('')
        lines.append('| action_id | card_id | lane | fulfilled_by |')
        lines.append('|---|---|---|---|')
        for a in fulfilled:
            who = '; '.join(
                '%s (`%s`, `%s`, weight %s)' % (
                    e.get('actor'), e.get('entry_id'), e.get('path'), e.get('weight'))
                for e in a.get('fulfilled_by', []))
            who = who.replace('|', '/').replace('\n', ' ')
            lines.append('| `%s` | `%s` | `%s` | %s |' % (
                a['action_id'], a['card_id'], a['lane'], who))
        lines.append('')
    withdrawn = [a for a in doc['actions'] if a['status'] == 'withdrawn']
    if withdrawn:
        lines.append('## WITHDRAWN actions (%d) — do not submit' % len(withdrawn))
        lines.append('')
        lines.append('| action_id | card_id | issue | reason |')
        lines.append('|---|---|---:|---|')
        for a in withdrawn:
            reason = a.get('withdrawn_reason', '').replace('|', '/').replace('\n', ' ')
            lines.append('| `%s` | `%s` | #%s | %s |' % (
                a['action_id'], a['card_id'], a.get('issue'), reason))
        lines.append('')
    for a in doc['supplementary_actions']:
        lines.append('## Supplementary action: 0209 task split (%s) — status=%s'
                     % (a['action_id'], a.get('status', 'open')))
        lines.append('')
        lines.append('- card: `%s`' % a['card_id'])
        lines.append('- parent: `%s`; pin: `pin-0209-t1-search-2026-12-25`' % a['parent_action_id'])
        lines.append('- deliverable: `%s` — %s' % (a['deliverable_type'], a['deliverable']))
        lines.append('- validator: `%s`' % a['validate_command'])
        lines.append('- pass condition: %s' % a['pass_condition'])
        landed = a.get('landed_deliveries') or []
        if landed:
            lines.append('- landed deliverables (lane remains open to competing proposals): %s' % '; '.join(
                '%s (`%s`, weight %s)' % (e.get('actor'), e.get('entry_id'), e.get('weight'))
                for e in landed))
        lines.append('- forbidden:')
        for x in a['forbidden']:
            lines.append('  - %s' % x)
        lines.append('')
    lines.append('## Copy-paste dispatch examples')
    lines.append('')
    lines.append('Data artifact action (an OPEN example):')
    lines.append('')
    lines.append('```text')
    lines.append('You take T2-ACT-ROW-2026-0197-T1-table. Deliver submissions/t2/ROW-2026-0197/T1-table/manifest.json')
    lines.append('plus evidence files. Only source_url/source_file, retrieved_at, sha256 and locator;')
    lines.append('no checker, no verdict, no tier change. Run the action card validator and paste raw output.')
    lines.append('```')
    lines.append('')
    lines.append('Formalization / research-definition lanes: only OPEN actions are listed above; '
                 'do not submit to FULFILLED formalization cards.')
    lines.append('')
    lines.append('0209 split action:')
    lines.append('')
    lines.append('```text')
    lines.append('You take T2-ACT-ROW-2026-0209-T1-search-split. Parent pin is pin-0209-t1-search-2026-12-25.')
    lines.append('Deliver proposals/split-<slug>.json (aml-task-split-proposal/v1), pass SPLIT_DRAFT_VALID,')
    lines.append('and claim no child registration or T0/T1 creation.')
    lines.append('```')
    lines.append('')
    return '\n'.join(lines)


def write_outputs(root, doc, md):
    data_path = os.path.join(root, 'data', 't2-actions.json')
    md_path = os.path.join(root, 'T2-ACTIONS.md')
    with open(data_path, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=2)
        fh.write('\n')
    with open(md_path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(md)
    return data_path, md_path


def check_outputs(root, doc, md):
    data_path = os.path.join(root, 'data', 't2-actions.json')
    md_path = os.path.join(root, 'T2-ACTIONS.md')
    want_json = json.dumps(doc, ensure_ascii=False, indent=2) + '\n'
    errs = []
    for path, want, label in ((data_path, want_json, 't2-actions.json'),
                              (md_path, md, 'T2-ACTIONS.md')):
        if not os.path.isfile(path):
            errs.append('missing %s' % label)
            continue
        with open(path, encoding='utf-8', newline='') as fh:
            got = fh.read()
        if got != want:
            errs.append('%s differs from generator output' % label)
    return errs


def selftest(root):
    doc = build_actions(root)
    checks = 0
    assert doc['schema'] == SCHEMA
    checks += 1
    assert doc['counts']['actions'] == 28
    checks += 1
    assert doc['counts']['by_lane'] == {
        'data_artifact': 9, 'formalization_compete': 2,
        'formalization_rfp': 5, 'research_definition': 12,
    }, doc['counts']
    checks += 1
    assert doc['counts']['by_triage_class'] == {
        'data-missing': 9, 'definition-a': 7, 'definition-b': 12,
    }, doc['counts']
    checks += 1
    assert doc['counts']['by_status'] == {
        'fulfilled': 22, 'open': 4, 'withdrawn': 2,
    }, doc['counts']
    checks += 1
    ids = [a['action_id'] for a in doc['actions']]
    assert len(ids) == len(set(ids)) == 28
    checks += 1
    open_ids = {a['action_id'] for a in doc['actions'] if a['status'] == 'open'}
    assert open_ids == {
        'T2-ACT-ROW-2026-0001-O6',
        'T2-ACT-ROW-2026-0197-T1-table',
        'T2-ACT-ROW-2026-0198-T1-search',
        'T2-ACT-ROW-2026-0209-C2-counterexample-certificate-verifier',
    }, sorted(open_ids)
    checks += 1
    assert [a['action_id'] for a in doc['actions'] if a['status'] == 'withdrawn'] == [
        'T2-ACT-ROW-2026-0007-Consistency',
        'T2-ACT-ROW-2026-0196-T1-recompute',
    ]
    checks += 1
    assert len(doc['supplementary_actions']) == 1
    checks += 1
    for a in doc['actions']:
        assert a['changes_tier'] is False and a['creates_verdict'] is False and a['receipt_eligible'] is False
        assert a['obligation_sha256'] == sha256_text(a['obligation_quote'])
        assert a['validate_command'] and a['pass_condition'] and a['forbidden']
        assert a['deliverable_type'] in ('aml-t2-data-submission/v1', 'aml-formalization-proposal/v1')
        assert a['triage_class'] in ('definition-a', 'definition-b', 'data-missing')
        assert a['status'] in ('open', 'fulfilled', 'withdrawn')
        if a['status'] == 'fulfilled':
            assert a.get('fulfilled_by'), a['action_id']
        else:
            assert not a.get('fulfilled_by'), a['action_id']
        if a['status'] == 'withdrawn':
            assert a.get('withdrawn_reason') and a.get('issue') in (93, 94), a['action_id']
        checks += 1
    for a in doc['supplementary_actions']:
        assert a['deliverable_type'] == 'aml-task-split-proposal/v1'
        assert a['changes_tier'] is False and a['creates_verdict'] is False
        assert a['status'] == 'open'
        assert len(a.get('landed_deliveries') or []) == 2
        checks += 1
    print('T2-ACTIONS-SELFTEST OK (%d checks)' % checks)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description='generate/check T2 action cards')
    ap.add_argument('root', nargs='?', default='.')
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--selftest', action='store_true')
    args = ap.parse_args(argv)
    root = os.path.abspath(args.root)
    if args.selftest:
        return selftest(root)
    doc = build_actions(root)
    if args.check:
        errs = check_outputs(root, doc, render_markdown(doc))
        if errs:
            for e in errs:
                print('T2-ACTIONS CHECK FAILED:', e)
            return 1
        print('T2-ACTIONS CHECK OK actions=%d' % doc['counts']['actions'])
        return 0
    write_outputs(root, doc, render_markdown(doc))
    print('WROTE data/t2-actions.json and T2-ACTIONS.md (actions=%d)' % doc['counts']['actions'])
    return 0


if __name__ == '__main__':
    sys.exit(main())