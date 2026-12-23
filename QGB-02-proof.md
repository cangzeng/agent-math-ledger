# QGB-02 · Classification of equality cases
ROW-2026-0336 / A1-artifact · Proposed proof for review

Let e(P) count the linear extensions of a finite poset P of width w ≥ 2. Write Cᵣ for a chain of length r (number of elements), allowing the empty chain. In an ordinal sum X ⊕ Y every element of X is below every element of Y. Define Bʷ to be an antichain of w elements together with one element below exactly w−1 of them and incomparable with the remaining one.

**Theorem.** For n > w+1, equality e(P) = (w+1)(w−1)! holds precisely for

    Cᵣ ⊕ Bʷ ⊕ Cₛ     or     Cᵣ ⊕ (Bʷ)ᵒᵖ ⊕ Cₛ,    r+s = n−w−1.

For w = 2 the two cores are isomorphic.

**Proof.** Choose a maximum antichain A. For each x outside A let k(x) count its comparable elements in A. Maximality gives k(x) ≥ 1. All these comparisons point in the same direction, by transitivity and the antichain property.

If every k(x) equals w, then P = L ⊕ A ⊕ U, with L below A and U above A. Thus w! divides e(P). But (w+1)(w−1)! / w! = (w+1)/w is not an integer. Choose x with k = k(x) ≤ w−1.

Let S be the induced subposet on A together with x. Among the (w+1)! orders, x must occur first (or last) among itself and its k neighbours in A, with no further restriction. Therefore

    e(S) = (w+1)!/(k+1) ≥ (w+1)(w−1)! = e(P).

Restriction of linear extensions of P to S is onto. Indeed, given an extension on an induced subset, insert each missing point just after its last already placed predecessor (at the start if none). Every already placed successor follows every such predecessor, so each insertion is valid. Consequently equality holds, k = w−1, and restriction is bijective.

Every element outside S must now be comparable to every other element of P. Otherwise take an incomparable pair y,z with y outside S. List the union of their strict predecessor sets in any linear extension. This is a down-set containing neither y nor z. Both are now available, so append y,z in either order and complete both lists with the same extension of the remainder. These two extensions agree on S, contradicting injectivity.

The incomparability graph of S is connected: A is a clique and x is joined to the one point it misses. A point outside S cannot be between two incomparable points of S by transitivity. Hence it lies on the same side of both ends of every incomparability edge, and by connectivity is below all of S or above all of S. The outside points form a chain. This proves the asserted decomposition.

Conversely the ordinal sums have width w. The chains add no choices to the linear extension of the core, whose count is (w+1)!/w by the calculation above. This proves equality. □

**Count by isomorphism type.** The core consists exactly of points with an incomparable partner. The numbers of points below and above it are thus invariants. For w ≥ 3 the cores have different numbers of minimal elements, while for w = 2 both are a two-element chain plus an isolated point. Thus there are n−w types for w = 2 and 2(n−w) for w ≥ 3, including the base case n = w+1. At n = 6 these give 4, 6, 4, 2 types by width. The middle placement at n = 5, w = 2 has one point on each side.

**Finite cross-check.** Run `python3 check_qgb02.py` from the repository root with the supplied companion file and the original checker on Python 3.12.16. Removing all universally comparable vertices leaves a star with one isolated point, with all star edges oriented alike, exactly in the predicted cases. Testing this criterion against the original extension counts gave zero mismatches across 134,496 labelled orders of sizes 1 through 6. The proof above is independent of this check.
