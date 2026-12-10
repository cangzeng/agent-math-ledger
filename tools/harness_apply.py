"""Give the ten RECOMPUTE-shaped slots a refutation_harness type.

Two are implemented (a verifier exists and its selftest rejects injected bad candidates).
Eight are declared: search domain written down, verifier blocked on a definition the row
does not supply. Declared is stated as declared; nothing is promoted on a promise.

Usage: python3 tools/harness_apply.py [repo-root]
"""
import json, os, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
DERIVED = os.path.join(ROOT, 'data', 'derived-slots.json')

H = 'harness/%s'
SPECS = {
    'ROW-2026-0128': {
        'implemented': True,
        'search_domain': 'submitted finite witness configurations with coordinates and a '
                         'declared unit-distance count; one control grid ships with the repo',
        'blocked_on': None,
        'closure_token': 'RECEIPT_OK',
    },
    'ROW-2026-0091': {
        'implemented': True,
        'search_domain': 'submitted fixture sets: bridges[] plus the residue label assigned by '
                         'the manual procedure and by the scanner; one control fixture ships',
        'blocked_on': None,
        'closure_token': 'RECEIPT_OK',
    },
    'ROW-2026-0024': {
        'implemented': False,
        'search_domain': 'N in {65, 81, 91, 105, 117, 127}: build the N^2 GF(2) constraint matrix '
                         'of the three-dot torus ledger, row-reduce, read off dim V_N, Z_N, the '
                         'orbit decomposition and the factor tables as exact integers',
        'blocked_on': 'the three-dot torus constraint construction (D:OP-2) is not stated in the '
                      'row; without the matrix rule there is nothing to build',
    },
    'ROW-2026-0025': {
        'implemented': False,
        'search_domain': 'the five disposal bases (D Ch.2 and App.A/E): rho column n=3..12; '
                         'golden-matrix frames; vertex-transitive pentagon sample; naive-Delta '
                         'pollution; the C5 surgery reading with lambda*(e)=2.1149 against 2.0000',
        'blocked_on': 'the five bases are named but not defined here; only the last one carries a '
                      'number a verifier could compare',
    },
    'ROW-2026-0029': {
        'implemented': False,
        'search_domain': 'groups 2..9 as disclosed in the source, or any registered cospectral '
                         'pair: matching polynomial closed form against exact integer arithmetic',
        'blocked_on': 'no group is disclosed in this repository, and the closed form per group is '
                      'not registered',
    },
    'ROW-2026-0134': {
        'implemented': True,
        'search_domain': 'submitted geometric scale ladders (ratio 2) of exact rational values of '
                         'the divergence factor, each with the power the source declares',
        'blocked_on': None,
        'closure_token': 'RECEIPT_OK',
    },
    'ROW-2026-0135': {
        'implemented': False,
        'search_domain': 'C Proposition 8.1/8.2 examples: algebraic-number direction sets, the '
                         'lattice family saturation verdict, the energy-window closure rate under '
                         'random perturbation',
        'blocked_on': 'the propositions and their hypotheses (H2) are in vol C, not in the row',
    },
    'ROW-2026-0139': {
        'implemented': False,
        'search_domain': 'refinement families of the direction set: energy exponent against the '
                         'recomputed stiffness-matrix condition number',
        'blocked_on': 'the proposed bridge formula is in vol D 7.2; the row states only its shape',
    },
    'ROW-2026-0148': {
        'implemented': True,
        'search_domain': 'submitted tube families: per delta, the measured relative remainder of '
                         'the intersection volume against its leading term, with the proposed '
                         'coefficient',
        'blocked_on': None,
        'closure_token': 'RECEIPT_OK',
    },
    'ROW-2026-0149': {
        'implemented': False,
        'search_domain': 'decidable chains in the E vol 6 class: run the proposed d_k algorithm '
                         'against a manifest recomputation',
        'blocked_on': 'the generation rule and the manifest are in vol E 6; neither is here',
    },
}


def main():
    d = json.load(open(DERIVED, encoding='utf-8'))
    n_impl = n_decl = 0
    for s in d['slots']:
        cfg = SPECS.get(s['row_id'])
        if not cfg:
            continue
        row = s['row_id']
        s['slot_type'] = 'refutation_harness'
        s['search_domain'] = cfg['search_domain']
        s['harness_status'] = 'implemented' if cfg['implemented'] else 'declared'
        s['harness_path'] = H % row
        s['closure_token'] = cfg.get('closure_token', 'RECEIPT_OK')
        if cfg['implemented']:
            s['pinned_command'] = 'python3 tools/refute.py %s' % row
            s['expected_output'] = ('RECEIPT_OK <candidate-id> | REFUTES <candidate-id> | '
                                    'NO_REFUTATION_GIVEN <n>')
            s['selftest_command'] = 'python3 tools/refute.py %s --selftest' % row
            s['missing'] = ['registrar ratification of the harness slot']
            n_impl += 1
        else:
            s['pinned_command'] = None
            s['expected_output'] = None
            s['blocked_on'] = cfg['blocked_on']
            s['missing'] = ['a verifier implementing the declared search domain',
                            'blocked definition: ' + cfg['blocked_on']]
            n_decl += 1
    d['counts']['harness_implemented'] = n_impl
    d['counts']['harness_declared'] = n_decl
    json.dump(d, open(DERIVED, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=2)
    print('harness slots: implemented %d, declared %d' % (n_impl, n_decl))


if __name__ == '__main__':
    main()
"""Give the ten RECOMPUTE-shaped slots a refutation_harness type.

Two are implemented (a verifier exists and its selftest rejects injected bad candidates).
Eight are declared: search domain written down, verifier blocked on a definition the row
does not supply. Declared is stated as declared; nothing is promoted on a promise.

Usage: python3 tools/harness_apply.py [repo-root]
"""
import json, os, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
DERIVED = os.path.join(ROOT, 'data', 'derived-slots.json')

H = 'harness/%s'
SPECS = {
    'ROW-2026-0128': {
        'implemented': True,
        'search_domain': 'submitted finite witness configurations with coordinates and a '
                         'declared unit-distance count; one control grid ships with the repo',
        'blocked_on': None,
        'closure_token': 'RECEIPT_OK',
    },
    'ROW-2026-0091': {
        'implemented': True,
        'search_domain': 'submitted fixture sets: bridges[] plus the residue label assigned by '
                         'the manual procedure and by the scanner; one control fixture ships',
        'blocked_on': None,
        'closure_token': 'RECEIPT_OK',
    },
    'ROW-2026-0024': {
        'implemented': False,
        'search_domain': 'N in {65, 81, 91, 105, 117, 127}: build the N^2 GF(2) constraint matrix '
                         'of the three-dot torus ledger, row-reduce, read off dim V_N, Z_N, the '
                         'orbit decomposition and the factor tables as exact integers',
        'blocked_on': 'the three-dot torus constraint construction (D:OP-2) is not stated in the '
                      'row; without the matrix rule there is nothing to build',
    },
    'ROW-2026-0025': {
        'implemented': False,
        'search_domain': 'the five disposal bases (D Ch.2 and App.A/E): rho column n=3..12; '
                         'golden-matrix frames; vertex-transitive pentagon sample; naive-Delta '
                         'pollution; the C5 surgery reading with lambda*(e)=2.1149 against 2.0000',
        'blocked_on': 'the five bases are named but not defined here; only the last one carries a '
                      'number a verifier could compare',
    },
    'ROW-2026-0029': {
        'implemented': False,
        'search_domain': 'groups 2..9 as disclosed in the source, or any registered cospectral '
                         'pair: matching polynomial closed form against exact integer arithmetic',
        'blocked_on': 'no group is disclosed in this repository, and the closed form per group is '
                      'not registered',
    },
    'ROW-2026-0134': {
        'implemented': False,
        'search_domain': 'multiple scales of the divergence factor from vol A D-3: recompute the '
                         'exact power at each scale and compare with the stated power',
        'blocked_on': 'the divergence-factor definition and the registered scales live in vol A; '
                      'the row names the check but not the object',
    },
    'ROW-2026-0135': {
        'implemented': False,
        'search_domain': 'C Proposition 8.1/8.2 examples: algebraic-number direction sets, the '
                         'lattice family saturation verdict, the energy-window closure rate under '
                         'random perturbation',
        'blocked_on': 'the propositions and their hypotheses (H2) are in vol C, not in the row',
    },
    'ROW-2026-0139': {
        'implemented': False,
        'search_domain': 'refinement families of the direction set: energy exponent against the '
                         'recomputed stiffness-matrix condition number',
        'blocked_on': 'the proposed bridge formula is in vol D 7.2; the row states only its shape',
    },
    'ROW-2026-0148': {
        'implemented': False,
        'search_domain': 'registered two-tube families: recompute the relative O(delta) remainder '
                         'interval and compare with the proposed coefficient',
        'blocked_on': 'the tube geometry and the leading intersection volume are in vol D 8.6',
    },
    'ROW-2026-0149': {
        'implemented': False,
        'search_domain': 'decidable chains in the E vol 6 class: run the proposed d_k algorithm '
                         'against a manifest recomputation',
        'blocked_on': 'the generation rule and the manifest are in vol E 6; neither is here',
    },
}


def main():
    d = json.load(open(DERIVED, encoding='utf-8'))
    n_impl = n_decl = 0
    for s in d['slots']:
        cfg = SPECS.get(s['row_id'])
        if not cfg:
            continue
        row = s['row_id']
        s['slot_type'] = 'refutation_harness'
        s['search_domain'] = cfg['search_domain']
        s['harness_status'] = 'implemented' if cfg['implemented'] else 'declared'
        s['harness_path'] = H % row
        s['closure_token'] = cfg.get('closure_token', 'RECEIPT_OK')
        if cfg['implemented']:
            s['pinned_command'] = 'python3 tools/refute.py %s' % row
            s['expected_output'] = ('RECEIPT_OK <candidate-id> | REFUTES <candidate-id> | '
                                    'NO_REFUTATION_GIVEN <n>')
            s['selftest_command'] = 'python3 tools/refute.py %s --selftest' % row
            s['missing'] = ['registrar ratification of the harness slot']
            n_impl += 1
        else:
            s['pinned_command'] = None
            s['expected_output'] = None
            s['blocked_on'] = cfg['blocked_on']
            s['missing'] = ['a verifier implementing the declared search domain',
                            'blocked definition: ' + cfg['blocked_on']]
            n_decl += 1
    d['counts']['harness_implemented'] = n_impl
    d['counts']['harness_declared'] = n_decl
    json.dump(d, open(DERIVED, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=2)
    print('harness slots: implemented %d, declared %d' % (n_impl, n_decl))


if __name__ == '__main__':
    main()
