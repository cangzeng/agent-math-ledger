#!/usr/bin/env python3
"""exhaustive_0132.py — Verify the Jacobian conjecture counterexample claim.

Alpöge (X post, 2026-07-20) claims Claude Fable 5 found a counterexample
to the Jacobian conjecture in dimension 3:

  F = (F1, F2, F3): C^3 -> C^3 where
    F1 = (1+xy)^3 z + y^2(1+xy)(4+3xy)
    F2 = y + 3x(1+xy)^2 z + 3xy^2(4+3xy)
    F3 = 2x - 3x^2 y - x^3 z

Public checks reported:
  1. Jacobian determinant is constant -2 (nonzero, so locally invertible)
  2. Three distinct points map to the same image (fiber collision)

This checker verifies both claims symbolically using only Python stdlib
(no sympy). We implement polynomial arithmetic manually.

Exit 0 if both checks pass; exit 1 otherwise.
"""
import hashlib
import json
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)


# --- Minimal polynomial arithmetic in Z[x,y,z] ---
# A polynomial is a dict: {(i,j,k): coeff} where i,j,k are exponents of x,y,z.

def poly_zero():
    return {}


def poly_const(c):
    if c == 0:
        return {}
    return {(0, 0, 0): c}


def poly_var(name):
    if name == 'x':
        return {(1, 0, 0): 1}
    if name == 'y':
        return {(0, 1, 0): 1}
    if name == 'z':
        return {(0, 0, 1): 1}
    raise ValueError(name)


def poly_add(p, q):
    r = dict(p)
    for k, v in q.items():
        r[k] = r.get(k, 0) + v
        if r[k] == 0:
            del r[k]
    return r


def poly_neg(p):
    return {k: -v for k, v in p.items()}


def poly_sub(p, q):
    return poly_add(p, poly_neg(q))


def poly_mul(p, q):
    r = {}
    for (i1, j1, k1), c1 in p.items():
        for (i2, j2, k2), c2 in q.items():
            key = (i1 + i2, j1 + j2, k1 + k2)
            r[key] = r.get(key, 0) + c1 * c2
            if r[key] == 0:
                del r[key]
    return r


def poly_pow(p, n):
    r = poly_const(1)
    for _ in range(n):
        r = poly_mul(r, p)
    return r


def poly_diff(p, var):
    """Partial derivative with respect to var ('x', 'y', or 'z')."""
    idx = {'x': 0, 'y': 1, 'z': 2}[var]
    r = {}
    for (i, j, k), c in p.items():
        exp = (i, j, k)[idx]
        if exp == 0:
            continue
        new_exp = list((i, j, k))
        new_exp[idx] -= 1
        new_key = tuple(new_exp)
        r[new_key] = r.get(new_key, 0) + c * exp
        if r[new_key] == 0:
            del r[new_key]
    return r


def poly_eval(p, x, y, z):
    """Evaluate polynomial at integer point (x, y, z)."""
    total = 0
    for (i, j, k), c in p.items():
        total += c * (x ** i) * (y ** j) * (z ** k)
    return total


def poly_str(p):
    if not p:
        return "0"
    terms = []
    for (i, j, k), c in sorted(p.items(), key=lambda t: (-t[0][0], -t[0][1], -t[0][2])):
        if c == 0:
            continue
        term = ""
        if i:
            term += "x" if i == 1 else "x^%d" % i
        if j:
            term += ("*" if term else "") + ("y" if j == 1 else "y^%d" % j)
        if k:
            term += ("*" if term else "") + ("z" if k == 1 else "z^%d" % k)
        if not term:
            term = str(c)
        elif c != 1:
            term = "%d*%s" % (c, term)
        elif c == -1:
            term = "-%s" % term
        terms.append(term)
    return " + ".join(terms).replace("+ -", "- ")


def build_F():
    """Build the polynomial map F = (F1, F2, F3)."""
    x = poly_var('x')
    y = poly_var('y')
    z = poly_var('z')

    # u = 1 + x*y
    u = poly_add(poly_const(1), poly_mul(x, y))

    # F1 = u^3 * z + y^2 * u * (4 + 3*x*y)
    u3 = poly_pow(u, 3)
    term1 = poly_mul(u3, z)
    y2 = poly_pow(y, 2)
    v = poly_add(poly_const(4), poly_mul(poly_const(3), poly_mul(x, y)))
    term2 = poly_mul(poly_mul(y2, u), v)
    F1 = poly_add(term1, term2)

    # F2 = y + 3*x*u^2*z + 3*x*y^2*(4 + 3*x*y)
    u2 = poly_pow(u, 2)
    term1 = poly_mul(poly_mul(poly_const(3), x), poly_mul(u2, z))
    term2 = poly_mul(poly_mul(poly_const(3), x), poly_mul(y2, v))
    F2 = poly_add(y, poly_add(term1, term2))

    # F3 = 2*x - 3*x^2*y - x^3*z
    x2 = poly_pow(x, 2)
    x3 = poly_pow(x, 3)
    term1 = poly_mul(poly_const(2), x)
    term2 = poly_mul(poly_const(3), poly_mul(x2, y))
    term3 = poly_mul(x3, z)
    F3 = poly_sub(term1, poly_add(term2, term3))

    return F1, F2, F3


def jacobian_determinant(F1, F2, F3):
    """Compute the Jacobian determinant of F."""
    # J = | dF1/dx dF1/dy dF1/dz |
    #     | dF2/dx dF2/dy dF2/dz |
    #     | dF3/dx dF3/dy dF3/dz |
    dF1dx = poly_diff(F1, 'x')
    dF1dy = poly_diff(F1, 'y')
    dF1dz = poly_diff(F1, 'z')
    dF2dx = poly_diff(F2, 'x')
    dF2dy = poly_diff(F2, 'y')
    dF2dz = poly_diff(F2, 'z')
    dF3dx = poly_diff(F3, 'x')
    dF3dy = poly_diff(F3, 'y')
    dF3dz = poly_diff(F3, 'z')

    # det = dF1dx*(dF2dy*dF3dz - dF2dz*dF3dy)
    #     - dF1dy*(dF2dx*dF3dz - dF2dz*dF3dx)
    #     + dF1dz*(dF2dx*dF3dy - dF2dy*dF3dx)
    term1 = poly_mul(dF1dx, poly_sub(poly_mul(dF2dy, dF3dz), poly_mul(dF2dz, dF3dy)))
    term2 = poly_mul(dF1dy, poly_sub(poly_mul(dF2dx, dF3dz), poly_mul(dF2dz, dF3dx)))
    term3 = poly_mul(dF1dz, poly_sub(poly_mul(dF2dx, dF3dy), poly_mul(dF2dy, dF3dx)))
    det = poly_add(poly_sub(term1, term2), term3)
    return det


def find_fiber_collision(F1, F2, F3, max_coord=3):
    """Search for distinct points mapping to the same image."""
    # Evaluate F at all integer points in [-max_coord, max_coord]^3
    images = {}
    for x in range(-max_coord, max_coord + 1):
        for y in range(-max_coord, max_coord + 1):
            for z in range(-max_coord, max_coord + 1):
                f1 = poly_eval(F1, x, y, z)
                f2 = poly_eval(F2, x, y, z)
                f3 = poly_eval(F3, x, y, z)
                img = (f1, f2, f3)
                if img in images:
                    return images[img], (x, y, z), img
                images[img] = (x, y, z)
    return None, None, None


def main():
    print("Building polynomial map F...")
    F1, F2, F3 = build_F()
    print("F1 = %s" % poly_str(F1))
    print("F2 = %s" % poly_str(F2))
    print("F3 = %s" % poly_str(F3))

    # Check 1: Jacobian determinant is constant -2
    print("\nComputing Jacobian determinant...")
    det = jacobian_determinant(F1, F2, F3)
    print("det(J) = %s" % poly_str(det))

    # Check if det is constant -2
    is_const_neg2 = (len(det) == 1 and (0, 0, 0) in det and det[(0, 0, 0)] == -2)
    if is_const_neg2:
        print("JACOBIAN PASS: det(J) = -2 (constant, nonzero)")
    else:
        print("JACOBIAN FAIL: det(J) is not constant -2")
        print("  det(J) = %s" % poly_str(det))
        return 1

    # Check 2: Find fiber collision
    print("\nSearching for fiber collision...")
    p1, p2, img = find_fiber_collision(F1, F2, F3, max_coord=5)
    if p1 is None:
        print("FIBER FAIL: no collision found in [-3,3]^3")
        return 1

    print("FIBER PASS: collision found")
    print("  p1 = %s" % (p1,))
    print("  p2 = %s" % (p2,))
    print("  F(p1) = F(p2) = %s" % (img,))

    # Verify the collision explicitly
    f1_p1 = poly_eval(F1, *p1)
    f2_p1 = poly_eval(F2, *p1)
    f3_p1 = poly_eval(F3, *p1)
    f1_p2 = poly_eval(F1, *p2)
    f2_p2 = poly_eval(F2, *p2)
    f3_p2 = poly_eval(F3, *p2)
    assert (f1_p1, f2_p1, f3_p1) == (f1_p2, f2_p2, f3_p2) == img
    print("  Verified: F(p1) = F(p2) = %s" % (img,))

    # Output witness hash
    witness = {
        'det_J': -2,
        'collision': {'p1': p1, 'p2': p2, 'image': img},
    }
    wh = hashlib.sha256(json.dumps(witness, sort_keys=True).encode()).hexdigest()
    print("\nwitness_sha256=%s" % wh)
    print("witness=%s" % json.dumps(witness, sort_keys=True))

    print("\nRESULT: ALL CHECKS PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
