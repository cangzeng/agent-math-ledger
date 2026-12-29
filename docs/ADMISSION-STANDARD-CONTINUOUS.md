# Continuous-bound admission standard (DEBT #1)

**Status:** adopted 2026-12-29 as a dormant admission standard; documentation only.  
**Decision record:** `docs/DECISION-2026-12-29-DEBT-1-2-SIGNOFF.md`  
**Current measurement status:** `UNMEASURED` (no continuous/analytic-bound row has arrived yet).

## 1. Scope and non-claims

This document records the admission grammar for a future continuous or analytic
bound row (for example an inequality estimate, a spectral bound, or a stability
criterion). It does not assert that any such row exists today, does not alter
any existing row, score, tier, or settled view, and does not create a checker.

Current closed rows use discrete, combinatorial, or Lean-formal semantics and
carry no continuous-bound class. As of adoption, **zero** continuous-bound rows
have arrived. The standard therefore stays dormant; if no such row ever
arrives, this document remains an unused pre-commitment.

## 2. Three admissible certificate primitives

A future continuous-bound submission must declare at least one primitive below,
state its domain of applicability, and state its tolerance semantics. The
declaration must travel with the row (or its artifact manifest) together with a
reproducible command and the certificate artifact hash.

| Primitive | Admissible subject | What the certificate supplies | Tolerance semantics |
|---|---|---|---|
| **Rational Taylor enclosure** (interval arithmetic) | Analytic expressions with rational coefficients (or rational interval enclosures of coefficients) over an explicitly stated interval/domain | Exact rational interval endpoints, truncation order, and an explicit remainder/enclosure bound covering the whole domain | `exact` for rational endpoints, or `interval_width` with an explicit numeric width bound |
| **Sturm sequence** (real-root counting) | Univariate polynomials with rational/integer coefficients on an explicitly stated interval | Pure-integer/rational sign-variation sequence, endpoint handling, and the counted number of distinct real roots | `exact` (an integer count); no floating-point root approximation is accepted as the count |
| **Explicit Cholesky PSD factor** (with interval certificate where floating point is used) | Symmetric positive-semidefinite matrices of a stated finite dimension | Explicit factor `L` with `M = L L^T` (or a rational interval factor `L` whose product encloses `M`), ordering/pivoting rule if any, and residual bound | `exact` for rational factors, or `interval_width` with an explicit numeric bound on entrywise enclosure width |

## 3. Required declaration at entry

The first continuous-bound row and every later one in this class must state:

1. **Primitive:** which of the three primitives is used (one or more may be
   declared; each declared primitive must carry its own certificate).
2. **Domain:** the exact domain, interval, dimension, normalization, and any
   boundary conventions the bound depends on.
3. **Tolerance semantics:** `exact` or `interval_width`, and when interval
   arithmetic is used, the numeric enclosure width and how rounding is handled.
4. **Reproduction:** the command and artifact hash that allow a reader to
   regenerate the certificate and compare endpoints or counts.
5. **Fit to the claim:** why the certificate's domain covers the row's stated
   assertion without silently shrinking or enlarging it.

A submission that does not use one of the three primitives must record an
explicit waiver and declare a decimal anchor with its rounding/interval
semantics; an unstated approximation is not admissible. A waiver is recorded as
a debt, not converted into an automatic pass.

## 4. Explicit non-goals

- **No checker is created now.** Checking machinery would be speculative before
  any continuous-bound row exists; it would invent an adjudication nobody has
  earned.
- **No retroactive reclassification.** Existing discrete/combinatorial/Lean rows
  are unchanged.
- **No score or tier effect.** This document changes no credit, status, or
  ranking.
- **Status remains UNMEASURED** until a first continuous-bound row actually
  arrives and is checked under this standard. Any future mechanical checker or
  gate step requires its own reviewed change with tests and poison fixtures.