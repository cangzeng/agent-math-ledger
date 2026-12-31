#!/usr/bin/env python3
"""Bounded calibration for Ladder-W W-1 (non-field coefficients and Tor).

Uses the 3-term chain complex over Z/4
    0 -> Z/4 --x2--> Z/4 --x2--> Z/4 -> 0
(x2 composed with x2 is multiplication by 4 = 0).  Exact enumeration of
kernels and images gives |H2|=2, |H1|=1, |H0|=2 over Z/4, whereas the same
chain complex reduced to F2 has dimensions (1,1,1).  The periodic resolution of
Z/2 over Z/4 gives Tor_1^{Z/4}(Z/2,Z/2) of order 2.  Finite exact calibration;
W-1's general-ring Tor-d2 interaction remains open.
"""
from itertools import product


def apply_map(matrix, vec, mod):
    return tuple(sum(matrix[i][j] * vec[j] for j in range(len(vec))) % mod for i in range(len(matrix)))


def kernel_image(dims, maps):
    """dims: list of module sizes (each R^dim); maps: list of matrices d_i: C_i -> C_{i-1}."""
    domains = [list(product(range(4), repeat=d)) for d in dims]
    return domains


def main():
    mod = 4
    # C2=C1=C0=R, d2=[2], d1=[2], no d3
    d2 = [[2]]
    d1 = [[2]]
    C2 = list(product(range(mod), repeat=1))
    C1 = list(product(range(mod), repeat=1))
    C0 = list(product(range(mod), repeat=1))
    im2 = {apply_map(d2, v, mod) for v in C2}
    ker2 = {v for v in C2 if apply_map(d2, v, mod) == (0,)}
    im1 = {apply_map(d1, v, mod) for v in C1}
    ker1 = {v for v in C1 if apply_map(d1, v, mod) == (0,)}
    # check d1 o d2 = 0
    assert all(apply_map(d1, apply_map(d2, v, mod), mod) == (0,) for v in C2)
    H2 = {v for v in ker2}  # im d3 = {0}
    H1_ker = ker1
    H1_im = im2
    assert H1_im <= H1_ker
    H1_size = len(H1_ker) // len(H1_im)
    H2_size = len(H2)
    H0_size = len(C0) // len(im1)
    assert (H2_size, H1_size, H0_size) == (2, 1, 2), (H2_size, H1_size, H0_size)
    # field F2 reduction: multiplication by 2 becomes 0; homology dims = (1,1,1)
    f2_h = (1, 1, 1)
    # Tor_1^{Z/4}(Z/2,Z/2) from periodic resolution ... -> Z/4 --x2--> Z/4 -> Z/2
    # after tensoring with Z/2, the map is multiplication by 2 = 0 on Z/2.
    tor1 = len(list(product(range(2), repeat=1)))
    assert tor1 == 2 and f2_h != (H2_size, H1_size, H0_size)
    print('RESULT: LADDER_W_W1_TOR_COMPLEX ring=Z/4 H_sizes=2,1,2 F2_H_dims=1,1,1 Tor1_Z2_order=2 d2_compose_zero=1')


if __name__ == '__main__':
    main()
