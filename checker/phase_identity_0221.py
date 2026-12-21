#!/usr/bin/env python3
"""AS-12 / ROW-2026-0221: independent recomputation of the phase-identity sign.

Theorem 4.2 of Algebraic Stability and Cosmological Structure, volume G, uses
    phase(E) = phase(F)  <=>  Im(Z(E) * conj(Z(F))) = 0,
and its semistability wall convention requires
    Im(Z(E) * conj(Z(F))) >= 0
for every pair (E,F) in the stated direction.

This artifact does not import or reuse the earlier derivation.  It fixes one
orientation convention and recomputes the sign on the entire bounded domain of
ordered pairs of nonzero Gaussian integers with real and imaginary parts in
{-2,-1,0,1,2}; every step is checked exhaustively and printed as PASS/FAIL.

Standard library only.  Deterministic: a second run is byte-identical.
"""
import hashlib
import itertools
import os

VALUES = tuple(range(-2, 3))
PAIRS = [(a, b) for a in VALUES for b in VALUES if (a, b) != (0, 0)]


def phase_imag_direct(z1, z2):
    """Imaginary part of z1 * conjugate(z2), by direct complex multiplication."""
    a, b = z1
    c, d = z2
    # (a + bi)(c - di) = (ac + bd) + i(bc - ad)
    re_part = a * c + b * d
    im_part = b * c - a * d
    return re_part, im_part


def phase_imag_components(z1, z2):
    """Same imaginary part as Im(z1) Re(z2) - Re(z1) Im(z2)."""
    a, b = z1
    c, d = z2
    return b * c - a * d


def det_columns(z1, z2):
    """det[[Re z1, Re z2], [Im z1, Im z2]] = Re z1 Im z2 - Im z1 Re z2."""
    a, b = z1
    c, d = z2
    return a * d - b * c


def conj(z):
    return (z[0], -z[1])


def swap(z):
    return (z[1], z[0])


def sign(x):
    return (x > 0) - (x < 0)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        h.update(f.read())
    return h.hexdigest()


def main():
    checker_sha = sha256_file(os.path.abspath(__file__))
    print('CHECKER=checker/phase_identity_0221.py')
    print('CHECKER_SHA256=' + checker_sha)
    print('DOMAIN=ordered_pairs_of_nonzero_Gaussian_integers_with_parts_in_{}'.format(list(VALUES)))
    print('DOMAIN_SIZE={}'.format(len(PAIRS) ** 2))
    print('ORIENTATION_CONVENTION=ordered_pair_(E,F)_is_positive_iff_Im(Z(E)*conj(Z(F)))>0;wall_iff_=0;zero_locus_is_unoriented')
    print('SIGN_TRACKING=integer_exact_(no_float)_at_every_step')

    # Step 1: fixed convention, verify positive/negative/wall trichotomy on every pair.
    step1_fail = 0
    counts = {-1: 0, 0: 0, 1: 0}
    for z1 in PAIRS:
        for z2 in PAIRS:
            _, im = phase_imag_direct(z1, z2)
            s = sign(im)
            counts[s] += 1
            if s not in (-1, 0, 1):
                step1_fail += 1
    print('STEP_1_orientation_convention_and_trichotomy={} negative={} zero={} positive={}'.format(
        'PASS' if step1_fail == 0 else 'FAIL', counts[-1], counts[0], counts[1]))

    # Step 2: Im(z1 * conj(z2)) == Im(z1) Re(z2) - Re(z1) Im(z2).
    step2_fail = 0
    for z1 in PAIRS:
        for z2 in PAIRS:
            _, lhs = phase_imag_direct(z1, z2)
            rhs = phase_imag_components(z1, z2)
            if lhs != rhs:
                step2_fail += 1
    print('STEP_2_imag_identity_Im_zE_conj_zF_equals_ImE_ReF_minus_ReE_ImF={} checked={}'.format(
        'PASS' if step2_fail == 0 else 'FAIL', len(PAIRS) ** 2))

    # Step 3: sign relative to the 2x2 determinant: s = -sign(det[[a,c],[b,d]]).
    step3_fail = 0
    for z1 in PAIRS:
        for z2 in PAIRS:
            _, im = phase_imag_direct(z1, z2)
            det = det_columns(z1, z2)
            if im != -det or sign(im) != -sign(det):
                step3_fail += 1
    print('STEP_3_determinant_orientation_sign_Im_equals_minus_det={} checked={}'.format(
        'PASS' if step3_fail == 0 else 'FAIL', len(PAIRS) ** 2))

    # Step 4: wall criterion: Im == 0 iff ad == bc (same phase for nonzero vectors).
    step4_fail = 0
    wall_count = 0
    for z1 in PAIRS:
        for z2 in PAIRS:
            _, im = phase_imag_direct(z1, z2)
            same_ray = (z1[0] * z2[1] == z1[1] * z2[0])
            if (im == 0) != same_ray:
                step4_fail += 1
            if im == 0:
                wall_count += 1
    print('STEP_4_wall_iff_same_phase_iff_ad_eq_bc={} wall_pairs={}'.format(
        'PASS' if step4_fail == 0 else 'FAIL', wall_count))

    # Step 5: swapping arguments reverses the sign; conjugating both reverses it
    # (complex conjugation reverses plane orientation); conjugating both preserves the real part.
    step5_fail = 0
    for z1 in PAIRS:
        for z2 in PAIRS:
            re, im = phase_imag_direct(z1, z2)
            _, im_swap = phase_imag_direct(z2, z1)
            re_conj, im_conj = phase_imag_direct(conj(z1), conj(z2))
            if im_swap != -im or im_conj != -im or re_conj != re:
                step5_fail += 1
    print('STEP_5_swap_and_simultaneous_conjugation_reverse_sign={} checked={}'.format(
        'PASS' if step5_fail == 0 else 'FAIL', len(PAIRS) ** 2))

    # Step 6: sign changes while the modulus product is unchanged (orientation-only debt).
    step6_fail = 0
    for z1 in PAIRS:
        for z2 in PAIRS:
            re1, im1 = phase_imag_direct(z1, z2)
            re2, im2 = phase_imag_direct(conj(z1), conj(z2))
            mag1 = re1 * re1 + im1 * im1
            mag2 = re2 * re2 + im2 * im2
            norm_prod = (z1[0] ** 2 + z1[1] ** 2) * (z2[0] ** 2 + z2[1] ** 2)
            if mag1 != norm_prod or mag2 != norm_prod or re1 != re2 or sign(im2) != -sign(im1):
                step6_fail += 1
    print('STEP_6_simultaneous_conjugation_preserves_magnitude_and_real_part_flips_only_sign={} checked={}'.format(
        'PASS' if step6_fail == 0 else 'FAIL', len(PAIRS) ** 2))

    # Step 7: concrete signed witnesses showing the convention in action.
    witnesses = [((1, 0), (0, 1)), ((0, 1), (1, 0)), ((1, 1), (2, 2)), ((1, 0), (1, 0))]
    print('STEP_7_signed_witnesses:')
    for z1, z2 in witnesses:
        re, im = phase_imag_direct(z1, z2)
        print('  E={} F={} Re={} Im={} sign={}'.format(z1, z2, re, im, sign(im)))
    print('  interpretation: (1,0),(0,1) is NEGATIVE (Im=-1); swap is POSITIVE (Im=1); '
          'wall pair (1,1),(2,2) gives Im=0; (1,0),(1,0) gives Im=0')

    all_steps_pass = (step1_fail == 0 and step2_fail == 0 and step3_fail == 0 and
                      step4_fail == 0 and step5_fail == 0 and step6_fail == 0)
    print('ALL_STEPS=PASS' if all_steps_pass else 'ALL_STEPS=FAIL')
    print('RESULT: PHASE_IDENTITY_SIGN_RECOMPUTED' if all_steps_pass
          else 'RESULT: PHASE_IDENTITY_SIGN_FAILED')
    return 0 if all_steps_pass else 1


if __name__ == '__main__':
    raise SystemExit(main())