#!/usr/bin/env python3
"""Review queue schema + 48h SLA marker/report.

SLA only marks waiting time.  It never adjudicates, never lowers an acceptance
gate, and never changes a tier or receipt.

The queue is `data/review-queue.json` (schema aml-review-queue/v1).  Entries
copy PR metadata (pr_created_at) so enqueue_at cannot be backdated before the
PR existed.  Rejected verdicts must point at a three-part feedback file under
docs/review-feedback/.

Statuses:
  QUEUED -> UNDER_REVIEW -> VERDICT_PASSED | VERDICT_REJECTED
  QUEUED/UNDER_REVIEW -> WITHDRAWN | SUPERSEDED

Run:
  python3 tools/sla_check.py . --check
  python3 tools/sla_check.py . --selftest
  python3 tools/sla_check.py . --report --now 2026-12-25T12:00:00+08:00
  python3 tools/sla_check.py . --write-report --now 2026-12-25T12:00:00+08:00
"""
import argparse
import datetime
import json
import os
import sys

SCHEMA = 'aml-review-queue/v1'
SLA_HOURS = 48
STATUSES = ['QUEUED', 'UNDER_REVIEW', 'VERDICT_PASSED', 'VERDICT_REJECTED', 'WITHDRAWN', 'SUPERSEDED']
VERDICT_STATUSES = {'VERDICT_PASSED', 'VERDICT_REJECTED'}
ACTIVE_STATUSES = {'QUEUED', 'UNDER_REVIEW'}
CLOSED_STATUSES = {'WITHDRAWN', 'SUPERSEDED'}
ENQUEUE_SOURCES = {'pr_created_at', 'review_label_added', 'registrar_manual'}
FEEDBACK_DIR = 'docs/review-feedback'
FEEDBACK_HEADINGS = ['## 1. Gate', '## 2. Why', '## 3. Next']


class CheckError(Exception):
    pass


def load_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def parse_dt(value, field):
    if not isinstance(value, str) or not value.strip():
        raise CheckError('%s must be an ISO-8601 string' % field)
    try:
        return datetime.datetime.fromisoformat(value.replace('Z', '+00:00'))
    except Exception:
        raise CheckError('%s is not ISO-8601: %r' % (field, value))


def parse_now(value):
    if value:
        return parse_dt(value, '--now')
    return datetime.datetime.now(datetime.timezone.utc)


def _validate_feedback(root, ref):
    if not isinstance(ref, str) or not ref.strip():
        raise CheckError('VERDICT_REJECTED requires feedback_ref')
    norm = ref.replace('\\', '/')
    if not norm.startswith(FEEDBACK_DIR + '/') or '..' in norm.split('/'):
        raise CheckError('feedback_ref must be under %s/' % FEEDBACK_DIR)
    path = os.path.join(root, norm)
    if not os.path.isfile(path):
        raise CheckError('feedback_ref file missing: %s' % ref)
    text = open(path, encoding='utf-8').read()
    for h in FEEDBACK_HEADINGS:
        if h not in text:
            raise CheckError('%s missing required heading %r' % (ref, h))


def validate_queue(root, doc):
    if not isinstance(doc, dict) or doc.get('schema') != SCHEMA:
        raise CheckError('queue schema must be %s' % SCHEMA)
    if doc.get('sla_hours') != SLA_HOURS:
        raise CheckError('sla_hours must be %d' % SLA_HOURS)
    entries = doc.get('entries')
    if not isinstance(entries, list):
        raise CheckError('entries must be a list')
    seen_prs = set()
    for i, e in enumerate(entries):
        tag = 'entry[%d]' % i
        if not isinstance(e, dict):
            raise CheckError('%s must be an object' % tag)
        pr = e.get('pr_number')
        if not isinstance(pr, int) or isinstance(pr, bool) or pr <= 0:
            raise CheckError('%s: pr_number must be a positive int' % tag)
        if pr in seen_prs:
            raise CheckError('%s: duplicate pr_number %d' % (tag, pr))
        seen_prs.add(pr)
        tag = 'PR#%d' % pr
        for k in ('deliverable_type', 'handle', 'status', 'enqueue_source'):
            if not isinstance(e.get(k), str) or not e[k].strip():
                raise CheckError('%s: %s required' % (tag, k))
        if e.get('status') not in STATUSES:
            raise CheckError('%s: illegal status %r' % (tag, e.get('status')))
        if e.get('enqueue_source') not in ENQUEUE_SOURCES:
            raise CheckError('%s: illegal enqueue_source %r' % (tag, e.get('enqueue_source')))
        created = parse_dt(e.get('pr_created_at'), tag + '.pr_created_at')
        enq = parse_dt(e.get('enqueue_at'), tag + '.enqueue_at')
        if enq < created:
            raise CheckError('%s: enqueue_at is before pr_created_at' % tag)
        if e['enqueue_source'] == 'pr_created_at' and abs((enq - created).total_seconds()) > 60:
            raise CheckError('%s: enqueue_source=pr_created_at requires enqueue_at == pr_created_at' % tag)
        status = e['status']
        verdict_at = e.get('verdict_at')
        if status in VERDICT_STATUSES:
            if not verdict_at:
                raise CheckError('%s: verdict status requires verdict_at' % tag)
            vdt = parse_dt(verdict_at, tag + '.verdict_at')
            if vdt < enq:
                raise CheckError('%s: verdict_at before enqueue_at' % tag)
            if status == 'VERDICT_REJECTED':
                _validate_feedback(root, e.get('feedback_ref'))
            else:
                if e.get('feedback_ref'):
                    _validate_feedback(root, e.get('feedback_ref'))
        else:
            if e.get('verdict_at'):
                raise CheckError('%s: non-verdict status must not carry verdict_at' % tag)
            if e.get('feedback_ref'):
                raise CheckError('%s: non-verdict status must not carry feedback_ref' % tag)
        if status in CLOSED_STATUSES:
            closed = e.get('closed_at')
            if not closed:
                raise CheckError('%s: %s requires closed_at' % (tag, status))
            if parse_dt(closed, tag + '.closed_at') < enq:
                raise CheckError('%s: closed_at before enqueue_at' % tag)
    return entries


def build_report(entries, now):
    now = now
    decided = 0
    within = 0
    verdict_breaches = 0
    open_total = 0
    open_breaches = 0
    closed_no_verdict = 0
    details = []
    for e in entries:
        enq = parse_dt(e['enqueue_at'], 'enqueue_at')
        status = e['status']
        row = {'pr_number': e['pr_number'], 'status': status, 'enqueue_at': e['enqueue_at']}
        if status in VERDICT_STATUSES:
            vdt = parse_dt(e['verdict_at'], 'verdict_at')
            hours = (vdt - enq).total_seconds() / 3600.0
            decided += 1
            late = hours > SLA_HOURS
            if not late:
                within += 1
            else:
                verdict_breaches += 1
            row.update(decided=True, verdict_at=e['verdict_at'], elapsed_hours=round(hours, 2),
                       breach=late, sla_breach=late)
        elif status in ACTIVE_STATUSES:
            hours = (now - enq).total_seconds() / 3600.0
            open_total += 1
            late = hours > SLA_HOURS
            if late:
                open_breaches += 1
            row.update(decided=False, elapsed_hours=round(hours, 2), breach=late, sla_breach=late)
        else:
            closed_no_verdict += 1
            row.update(decided=False, closed_without_verdict=True, breach=False, sla_breach=False)
        details.append(row)
    return {
        'schema': 'aml-review-sla-report/v1',
        'sla_hours': SLA_HOURS,
        'as_of': now.isoformat(),
        'queue_total': len(entries),
        'decided_total': decided,
        'within_sla': within,
        'verdict_breaches': verdict_breaches,
        'within_sla_rate': (round(within / decided, 4) if decided else None),
        'within_sla_fraction': ('%d/%d' % (within, decided) if decided else '0/0'),
        'open_total': open_total,
        'open_breaches': open_breaches,
        'closed_without_verdict': closed_no_verdict,
        'entries': details,
    }


def render_md(report):
    frac = report['within_sla_fraction']
    rate = 'n/a (no verdict sample)' if report['within_sla_rate'] is None else ('%.1f%%' % (100.0 * report['within_sla_rate']))
    lines = [
        '# Review SLA — 48h non-T0 review channel',
        '',
        'SLA marks waiting time only; it never lowers an acceptance gate and never changes a tier or receipt.',
        '',
        'As of `%s` (window: current queue; SLA %dh):' % (report['as_of'], report['sla_hours']),
        '',
        '- Queue entries: **%d**' % report['queue_total'],
        '- Decisions: **%s** within 48h (**%s**)' % (frac, rate),
        '- Late verdicts: **%d**' % report['verdict_breaches'],
        '- Open entries: **%d**, open SLA breaches: **%d**' % (report['open_total'], report['open_breaches']),
        '- Withdrawn/superseded without verdict: **%d**' % report['closed_without_verdict'],
        '',
        '## Queue metric table',
        '',
        '| PR | status | enqueue_at | elapsed_hours | SLA breach |',
        '|---:|---|---|---:|---|',
    ]
    for e in report['entries']:
        lines.append('| %s | %s | %s | %s | %s |' % (
            e['pr_number'], e['status'], e['enqueue_at'], e.get('elapsed_hours', 'n/a'),
            'yes' if e.get('sla_breach') else 'no'))
    if not report['entries']:
        lines.append('| — | — | — | — | — |')
    lines += [
        '',
        'Run `python3 tools/sla_check.py . --report` for the live JSON view; update the queue from',
        'GitHub PR metadata (`pr_created_at`, `verdict_at`, `closed_at`). Rejected verdicts must',
        'point at a three-part file under `docs/review-feedback/` using `REVIEW_FEEDBACK.md`.',
        '',
        'No fake example numbers are stored here: when the queue has no verdicts the rate is `n/a`.',
        '',
    ]
    return '\n'.join(lines)


def write_report(root, report):
    with open(os.path.join(root, 'data', 'review-sla-report.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
        f.write('\n')
    with open(os.path.join(root, 'REVIEW-SLA.md'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(render_md(report))


def check_tree(root, verbose=True):
    doc = load_json(os.path.join(root, 'data', 'review-queue.json'))
    entries = validate_queue(root, doc)
    if verbose:
        print('REVIEW-SLA CHECK OK queue=%d sla_hours=%d' % (len(entries), SLA_HOURS))
    return entries


def selftest():
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, FEEDBACK_DIR))

        def feedback(pr, ok=True):
            p = os.path.join(td, FEEDBACK_DIR, 'PR-%d.md' % pr)
            text = '# Review feedback PR #%d\n' % pr
            if ok:
                text += '\n## 1. Gate\nG1\n\n## 2. Why\nreason\n\n## 3. Next\nfix it\n'
            else:
                text += '\n## 1. Gate\nG1\n'
            open(p, 'w', encoding='utf-8').write(text)
            return '%s/PR-%d.md' % (FEEDBACK_DIR, pr)

        def base(pr, **kw):
            e = {
                'pr_number': pr, 'deliverable_type': 'B-artifact', 'handle': 'tester',
                'enqueue_source': 'pr_created_at',
                'pr_created_at': '2026-12-20T00:00:00+08:00',
                'enqueue_at': '2026-12-20T00:00:00+08:00',
                'status': 'QUEUED',
            }
            e.update(kw)
            return e

        # valid on-time decision + late decision + open fresh + open breach + rejected with feedback + withdrawn
        ref = feedback(3)
        entries = [
            base(1, status='VERDICT_PASSED', verdict_at='2026-12-21T00:00:00+08:00'),
            base(2, status='VERDICT_PASSED', verdict_at='2026-12-23T00:00:00+08:00'),
            base(4),
            base(5, enqueue_at='2026-12-18T00:00:00+08:00', pr_created_at='2026-12-18T00:00:00+08:00'),
            base(3, status='VERDICT_REJECTED', verdict_at='2026-12-21T00:00:00+08:00', feedback_ref=ref),
            base(6, status='WITHDRAWN', closed_at='2026-12-20T06:00:00+08:00'),
        ]
        doc = {'schema': SCHEMA, 'sla_hours': 48, 'entries': entries}
        validate_queue(td, doc)
        rep = build_report(validate_queue(td, doc), parse_dt('2026-12-20T12:00:00+08:00', 'now'))
        assert rep['decided_total'] == 3 and rep['within_sla'] == 2 and rep['verdict_breaches'] == 1, rep
        assert rep['open_total'] == 2 and rep['open_breaches'] == 1, rep
        assert rep['closed_without_verdict'] == 1
        # rejected without feedback refused
        bad = dict(entries[4]); bad.pop('feedback_ref')
        try:
            validate_queue(td, {'schema': SCHEMA, 'sla_hours': 48, 'entries': [bad]})
            raise AssertionError('rejected without feedback did not fail')
        except CheckError:
            pass
        # feedback missing heading refused
        os.remove(os.path.join(td, FEEDBACK_DIR, 'PR-3.md'))
        feedback(3, ok=False)
        try:
            validate_queue(td, {'schema': SCHEMA, 'sla_hours': 48, 'entries': [entries[4]]})
            raise AssertionError('incomplete feedback did not fail')
        except CheckError:
            pass
        # backdated enqueue_at refused
        bad2 = dict(entries[0], enqueue_at='2026-12-19T00:00:00+08:00')
        try:
            validate_queue(td, {'schema': SCHEMA, 'sla_hours': 48, 'entries': [bad2]})
            raise AssertionError('backdated enqueue_at did not fail')
        except CheckError:
            pass
        # real tree
        check_tree(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')), verbose=False)
    print('REVIEW-SLA-SELFTEST OK 6 checks')


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('root', nargs='?', default='.')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--report', action='store_true')
    ap.add_argument('--write-report', action='store_true')
    ap.add_argument('--now', default=None)
    args = ap.parse_args(argv)
    root = os.path.abspath(args.root)
    if args.selftest:
        selftest()
        return 0
    try:
        entries = check_tree(root, verbose=False)
        now = parse_now(args.now)
        rep = build_report(entries, now)
        if args.write_report:
            write_report(root, rep)
            print('REVIEW-SLA WRITE OK queue=%d decided=%d within=%s open_breaches=%d' % (
                rep['queue_total'], rep['decided_total'], rep['within_sla_fraction'], rep['open_breaches']))
            return 0
        if args.report:
            print(json.dumps(rep, ensure_ascii=False, indent=2))
            return 0
        print('REVIEW-SLA CHECK OK queue=%d sla_hours=%d' % (len(entries), SLA_HOURS))
        return 0
    except CheckError as ex:
        print('REVIEW-SLA REFUSED: %s' % ex)
        return 1


if __name__ == '__main__':
    sys.exit(main())