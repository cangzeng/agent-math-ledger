#!/usr/bin/env python3
"""Exact small-kernel integer/fractional flow calibration for Proof Order U, R-V5.

Enumerates all 2x2 rational kernels with entries in {0,1/4,1/2,3/4,1}, for
w=u=(1,1) and w=u=(2,2).  The fractional optimum Phi_eta is computed by exact
vertex enumeration of the primal LP in Fractions; the integer-flow optimum is
computed by exhaustive integer enumeration under the same row/column budgets.
This is a bounded calibration shadow for the open denominator/integrality-gap
problem, not a proof of a general theorem.
"""
from fractions import Fraction
from itertools import combinations, product
import hashlib
import json


GRID = [Fraction(0), Fraction(1, 4), Fraction(1, 2), Fraction(3, 4), Fraction(1)]
WEIGHTS = [((1, 1), (1, 1)), ((2, 2), (2, 2))]


def solve_linear(matrix, rhs):
    """Exact Gaussian elimination; return unique solution or None."""
    n = len(matrix)
    aug = [list(matrix[i]) + [rhs[i]] for i in range(n)]
    for col in range(n):
        piv = None
        for r in range(col, n):
            if aug[r][col] != 0:
                piv = r
                break
        if piv is None:
            return None
        aug[col], aug[piv] = aug[piv], aug[col]
        pv = aug[col][col]
        aug[col] = [v / pv for v in aug[col]]
        for r in range(n):
            if r != col and aug[r][col] != 0:
                factor = aug[r][col]
                aug[r] = [aug[r][c] - factor * aug[col][c] for c in range(n + 1)]
    return [aug[i][n] for i in range(n)]


def fractional_opt(eta, w, u):
    """Max sum eta_pq f_pq subject to row <= w, weighted col <= u, f>=0."""
    # Variables f00, f01, f10, f11.  Four inequality rows:
    #   f00+f01<=w0; f10+f11<=w1;
    #   e00 f00 + e10 f10 <= u0; e01 f01 + e11 f11 <= u1.
    ineq = [
        ([Fraction(1), Fraction(1), Fraction(0), Fraction(0)], Fraction(w[0])),
        ([Fraction(0), Fraction(0), Fraction(1), Fraction(1)], Fraction(w[1])),
        ([eta[0][0], Fraction(0), eta[1][0], Fraction(0)], Fraction(u[0])),
        ([Fraction(0), eta[0][1], Fraction(0), eta[1][1]], Fraction(u[1])),
    ]
    nonneg = [
        ([Fraction(1), Fraction(0), Fraction(0), Fraction(0)], Fraction(0)),
        ([Fraction(0), Fraction(1), Fraction(0), Fraction(0)], Fraction(0)),
        ([Fraction(0), Fraction(0), Fraction(1), Fraction(0)], Fraction(0)),
        ([Fraction(0), Fraction(0), Fraction(0), Fraction(1)], Fraction(0)),
    ]
    constraints = ineq + nonneg
    best = Fraction(0)
    for chosen in combinations(range(8), 4):
        mat = [constraints[i][0] for i in chosen]
        rhs = [constraints[i][1] for i in chosen]
        sol = solve_linear(mat, rhs)
        if sol is None or any(v < 0 for v in sol):
            continue
        if any(sum(ineq[r][0][j] * sol[j] for j in range(4)) > ineq[r][1] for r in range(4)):
            continue
        val = sum(eta[i // 2][i % 2] * sol[i] for i in range(4))
        if val > best:
            best = val
    return best


def integer_opt(eta, w, u):
    best = Fraction(0)
    for f00 in range(w[0] + 1):
        for f01 in range(w[0] - f00 + 1):
            for f10 in range(w[1] + 1):
                for f11 in range(w[1] - f10 + 1):
                    if eta[0][0] * f00 + eta[1][0] * f10 > u[0]:
                        continue
                    if eta[0][1] * f01 + eta[1][1] * f11 > u[1]:
                        continue
                    val = (eta[0][0] * f00 + eta[0][1] * f01
                           + eta[1][0] * f10 + eta[1][1] * f11)
                    if val > best:
                        best = val
    return best


def main():
    records = []
    frac_gt_int = 0
    strict_floor_gap = 0
    max_gap = Fraction(0)
    max_gap_case = None
    for eta_flat in product(GRID, repeat=4):
        eta = [[eta_flat[0], eta_flat[1]], [eta_flat[2], eta_flat[3]]]
        for w, u in WEIGHTS:
            phi = fractional_opt(eta, w, u)
            best_int = integer_opt(eta, w, u)
            if best_int > phi:
                raise AssertionError("integer flow exceeded fractional optimum")
            gap = phi - best_int
            if gap > 0:
                frac_gt_int += 1
            if best_int < phi.numerator // phi.denominator:
                strict_floor_gap += 1
            if gap > max_gap:
                max_gap = gap
                max_gap_case = (eta_flat, w, phi, best_int)
            key = ",".join(str(v) for v in eta_flat)
            records.append(f"{key}|w={w[0]}|phi={phi.numerator}/{phi.denominator}|int={best_int.numerator}")
    digest = hashlib.sha256("\n".join(records).encode("utf-8")).hexdigest()
    print(f"instances={len(records)}")
    print(f"frac_gt_int={frac_gt_int} frac_eq_int={len(records) - frac_gt_int}")
    print(f"strict_floor_gap={strict_floor_gap}")
    print(f"max_gap={max_gap.numerator}/{max_gap.denominator}")
    print("max_gap_case=" + json.dumps({
        "eta": [str(v) for v in max_gap_case[0]],
        "w": max_gap_case[1],
        "phi": str(max_gap_case[2]),
        "integer": str(max_gap_case[3]),
    }, sort_keys=True))
    print("RESULT: PO_U_INTEGRALITY_2x2 instances=%d frac_gt_int=%d strict_floor_gap=%d max_gap=%d/%d sha256=%s" % (
        len(records), frac_gt_int, strict_floor_gap,
        max_gap.numerator, max_gap.denominator, digest))


if __name__ == "__main__":
    main()