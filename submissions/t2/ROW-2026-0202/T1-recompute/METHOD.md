# T2 data submission -- ROW-2026-0202 / T1-recompute

Slot obligation (from `rows/ROW-2026-0202.json`):

> Recompute the DT invariant 2875 from the primary table with the volume conventions and compare.
> (`protocol_slots.T1-recompute.task`; the volume's own wording is Measurement 8.1.)

Row target (volume G, section 8.5, Measurement 8.1): the degree-one Donaldson-Thomas invariant of the
quintic threefold is recorded as 2875, marked `[Measured]` and "to be recomputed"; the volume itself says
that the number commonly appears as the degree-one Gromov-Witten invariant and that calling it a DT
invariant "requires checking the DT/GW correspondence and the degree convention". The slot is open because
"the primary DT table and its conventions are not held locally" (`protocol_slots.missing`).

This directory supplies that primary table, its column meanings and its conventions, as candidate data.
It does not decide the row, does not pin anything and does not change a tier.

## 1. What is in this directory

| file | what it is |
|---|---|
| `manifest.json` | the `aml-t2-data-submission/v1` manifest the action card asks for |
| `dt-gw-gv-table.tsv` | the primary degree table, d = 1..4, transcribed from the two sources with per-row DT statements |
| `quotes.txt` | verbatim quotations [A1]-[A3], [B1]-[B2] and the volume's [V1], each with locator and retrieval date |
| `schubert-recompute-2875.txt` | an independent Schubert-calculus recomputation of 2875 from c_6(Sym^5 S^*) on G(2,5), with the full code and unedited output |
| `source-math-0601203.pdf` | Source A, stored byte-for-byte: 182183 bytes, sha256 `7cd790803a0f9421a10a71d954a08a902f1c5b0f471cac07a9531a86c796bd2a` |
| `source-2211.00788v2.pdf` | Source B, stored byte-for-byte: 350924 bytes, sha256 `57c32324baa914457503eb87330104680661902f73c61523489f087384b0917e` |
| `headers-math-0601203.txt`, `headers-2211.00788v2.txt` | unedited HTTP response headers, both `Date: Mon, 28 Dec 2026 04:23:37 GMT` |
| `METHOD.md` | this note |
| `origin.json` / `judge.json` | method-lane bookkeeping so `tools/check_submission.py` can read this directory |

## 2. Column meanings and conventions

- `d` -- the curve degree, i.e. the integer `d = integral over beta of H` for the hyperplane class `H` of the
  quintic (`H^3 = 5`). `L` denotes the line class, so `d = 1` means `beta = L`. The volume's "degree-one"
  is exactly `beta = L`.
- `GW_d` -- the reduced genus-zero Gromov-Witten invariant in degree `d`, as printed in Source B's table
  (rational for `d >= 2`).
- `GV_d` -- the Gopakumar-Vafa invariant in degree `d`, defined by Source B by Moebius inversion of `GW_d`
  (`GV_d = sum_{e|d} mu(e)/e^3 * GW_{d/e}`); integral for the quintic.
- `DT statement` -- what Source A actually asserts in Donaldson-Thomas theory for that degree:
  - `d = 1`: the reduced DT partition function is printed as `Z'_{DT}(Y,L) = 2875 q/(1-q)^2`, whose
    `q`-coefficient is 2875. This is a DT-native statement, not a GW statement.
  - `d = 2`: Source A proves the degree-`2L` GW/DT correspondence and prints the degree-2 reduced DT
    partition function explicitly.
  - `d >= 3`: Source A states that its method does not reach degree three and higher (elliptic curves appear).
    This submission therefore makes no DT statement there.

## 3. Mapping to Measurement 8.1

1. The volume's reading is "degree-one DT invariant = 2875".
2. Source A supplies the DT-native degree-one reading: `Z'_{DT}(Y,L) = 2875 q/(1-q)^2`, so the degree-one
   reduced DT invariant is the `q`-coefficient 2875.
3. Source B supplies the degree-one GW number in the same degree convention: `GW_1 = 2875`, `GV_1 = 2875`.
4. The DT/GW correspondence needed by the volume is proved exactly in degree one by Source A's Corollary 3.3
   (`beta = L`), so the two readings agree: `2875 = 2875`.
5. The independent Schubert-calculus recomputation gives `integral over G(2,5) of c_6(Sym^5 S^*) = 2875`,
   which is the classical count of lines on the quintic and an independent third path to the same integer.

So, for degree one, the volume's caveat ("requires checking the DT/GW correspondence and the degree
convention") is discharged by the supplied primary sources: the DT reading and the GW reading coincide at
2875 under the stated degree convention. This is a statement about degree one only.

## 4. Boundaries

- `DATA_SUBMISSION_WELL_FORMED` is a shape verdict only: no acceptance, no pin, no tier change, no
  `CLOSED` claim, no receipt. The registrar reviews relevance and sufficiency by hand.
- Source A proves the GW/DT correspondence only in degrees one and two; nothing here asserts it in degree
  three or higher.
- The 2875 reading is the `q`-coefficient of `Z'_{DT}(Y,L)`; it is a degree-one statement, not a claim
  about the full DT partition function.
- The header dumps include the local proxy's `200 Connection established` line; headers are stored unedited
  rather than normalised.
