"""Verifier for ROW-2026-0091: bridge-by-bridge agreement between the manual procedure and
the automated detector, on one submitted fixture.

A bridge that one side labels and the other does not is itself a disagreement: a detector
that silently skips a bridge has not covered the residue class there.
"""


def verify(cand):
    bridges = cand.get('bridges')
    manual = cand.get('manual') or {}
    scanner = cand.get('scanner') or {}
    if not isinstance(bridges, list) or not bridges:
        raise ValueError('candidate needs a non-empty bridges[] list')

    unlabelled_manual = [b for b in bridges if b not in manual]
    unlabelled_scanner = [b for b in bridges if b not in scanner]
    if unlabelled_manual or unlabelled_scanner:
        return {'verdict': 'REFUTES',
                'detail': 'bridge(s) without a label — manual: %s; scanner: %s'
                          % (unlabelled_manual[:4], unlabelled_scanner[:4])}

    disagree = [b for b in bridges if str(manual[b]) != str(scanner[b])]
    if disagree:
        first = disagree[0]
        return {'verdict': 'REFUTES',
                'detail': '%d bridge(s) disagree; e.g. %s: manual=%s scanner=%s'
                          % (len(disagree), first, manual[first], scanner[first])}

    extra = sorted(set(manual) - set(bridges)) + sorted(set(scanner) - set(bridges))
    note = ' (%d labels outside the bridge list ignored)' % len(extra) if extra else ''
    return {'verdict': 'RECEIPT_OK',
            'detail': '%d bridge(s) agree exactly on this fixture%s' % (len(bridges), note)}
