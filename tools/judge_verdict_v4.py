#!/usr/bin/env python3
"""Shared schema helpers for aml-judge-verdict/v4 (tri-state judge verdicts).

Tri-state vocabulary per gate:
  PASS          evidence verifies the claim under the gate's own scope;
  FAIL          evidence contradicts the claim / object is malformed;
  UNDETERMINED  evidence is insufficient but no error was proved; must carry
                (account, cost_bearer, next_action).

Grandfather clause: records without judge_verdict_schema are legacy; validators
never fail them retroactively. Records carrying judge_verdict_schema or verdict
must validate.
"""
import json

SCHEMA = 'aml-judge-verdict/v4'
VERDICTS = ('PASS', 'FAIL', 'UNDETERMINED')
ACCOUNT_COST_BEARER = {
    'missing_certificate': 'submitter',
    'missing_data': 'acquisition_channel',
    'unresolved_conflict': 'independent_arbiter',
    'unowned_cost': 'candidate_rejected',
}
NEXT_ACTIONS = {
    'missing_certificate': 'submit the missing certificate or withdraw the claim',
    'missing_data': 'acquire the missing input from the pinned acquisition channel and rerun',
    'unresolved_conflict': 'send the conflict to an independent arbiter with both evidence bundles',
    'unowned_cost': 'reject the candidate until a named cost bearer is registered',
}


def load_policy(path):
    with open(path, encoding='utf-8') as f:
        doc = json.load(f)
    errs = validate_policy(doc)
    if errs:
        raise ValueError('; '.join(errs))
    return doc


def validate_policy(doc):
    errs = []
    if not isinstance(doc, dict):
        return ['policy must be an object']
    if doc.get('schema') != 'aml-judge-verdict-policy/v1':
        errs.append('policy schema must be aml-judge-verdict-policy/v1')
    if doc.get('judge_verdict_schema') != SCHEMA:
        errs.append('policy judge_verdict_schema must be %s' % SCHEMA)
    if doc.get('verdicts') != list(VERDICTS):
        errs.append('policy verdicts must be %s' % list(VERDICTS))
    if doc.get('account_cost_bearer') != ACCOUNT_COST_BEARER:
        errs.append('policy account_cost_bearer map mismatch')
    if not isinstance(doc.get('grandfather'), str) or 'not retroactively' not in doc['grandfather']:
        errs.append('policy grandfather clause must state legacy records are not retroactively failed')
    if doc.get('undetermined_required_fields') != ['account', 'cost_bearer', 'next_action']:
        errs.append('policy undetermined_required_fields mismatch')
    return errs


def make_undetermined(account, next_action=None):
    if account not in ACCOUNT_COST_BEARER:
        raise ValueError('unknown undetermined account %r' % account)
    return {
        'account': account,
        'cost_bearer': ACCOUNT_COST_BEARER[account],
        'next_action': next_action or NEXT_ACTIONS[account],
    }


def attach(record, verdict, account=None, next_action=None):
    """Attach v4 fields to a fresh judge record in place; return record."""
    if verdict not in VERDICTS:
        raise ValueError('bad verdict %r' % verdict)
    record['judge_verdict_schema'] = SCHEMA
    record['verdict'] = verdict
    if verdict == 'UNDETERMINED':
        record['undetermined'] = make_undetermined(account or 'missing_certificate', next_action)
    else:
        record.pop('undetermined', None)
    return record


def validate_record(record):
    """Return (errors, status) where status is 'legacy', 'valid', or 'invalid'."""
    if not isinstance(record, dict):
        return ['record must be an object'], 'invalid'
    has_schema = 'judge_verdict_schema' in record
    has_verdict = 'verdict' in record
    if not has_schema and not has_verdict:
        return [], 'legacy'
    errs = []
    if record.get('judge_verdict_schema') != SCHEMA:
        errs.append('judge_verdict_schema must be %s' % SCHEMA)
    v = record.get('verdict')
    if v not in VERDICTS:
        errs.append('verdict must be one of %s' % (VERDICTS,))
    und = record.get('undetermined')
    if v == 'UNDETERMINED':
        if not isinstance(und, dict):
            errs.append('UNDETERMINED requires an undetermined object')
        else:
            acct = und.get('account')
            cb = und.get('cost_bearer')
            na = und.get('next_action')
            if acct not in ACCOUNT_COST_BEARER:
                errs.append('undetermined.account must be one of %s' % sorted(ACCOUNT_COST_BEARER))
            elif cb != ACCOUNT_COST_BEARER[acct]:
                errs.append('undetermined.cost_bearer %r != %r for account %s'
                            % (cb, ACCOUNT_COST_BEARER[acct], acct))
            if not isinstance(na, str) or not na.strip():
                errs.append('undetermined.next_action must be non-empty')
    elif v in ('PASS', 'FAIL'):
        if und is not None:
            errs.append('%s must not carry undetermined' % v)
    return errs, ('valid' if not errs else 'invalid')


def measure_q_v(cases):
    """Separate false-accept q and false-reject v from labeled cases.

    Each case: {"valid": bool, "accepted": bool}.  q = accepted invalid /
    invalid total; v = rejected valid / valid total.  Zero denominator yields
    UNMEASURED, never 0.
    """
    n_valid = sum(1 for c in cases if c.get('valid') is True)
    n_invalid = sum(1 for c in cases if c.get('valid') is False)
    false_accept = sum(1 for c in cases if c.get('valid') is False and c.get('accepted') is True)
    false_reject = sum(1 for c in cases if c.get('valid') is True and c.get('accepted') is False)
    return {
        'q': round(false_accept / n_invalid, 6) if n_invalid else 'UNMEASURED',
        'v': round(false_reject / n_valid, 6) if n_valid else 'UNMEASURED',
        'false_accept': false_accept,
        'n_invalid': n_invalid,
        'false_reject': false_reject,
        'n_valid': n_valid,
    }
