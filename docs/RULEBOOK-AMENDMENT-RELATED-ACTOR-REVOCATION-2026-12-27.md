# RULEBOOK amendment — RELATED-ACTOR-REVOCATION-2026-12-27: revoke the ziqingsuper related-actor declaration

Status: **live amendment, 2026-12-27.** The registrar withdraws the related-actor
declaration for `ziqingsuper` recorded in `registry/related-actors.json` on 2026-12-15.
`ziqingsuper` is henceforth scored as an ordinary external actor. Its signing-key custody
is restored to `self_held`; the GitHub account-credential layer remains recorded
separately as `git_custody_registrar: true` and does not imply signing-key custody.

## What this amendment changes

1. `registry/related-actors.json`: `actors` is empty. The original `ziqingsuper` entry is
   retained under `revoked` with `revoked_at: 2026-12-27`, `revoked_by: cangzeng`, and a
   revocation note. The file records `last_revised_at: 2026-12-27`.
2. `data/keys-registry.json`: `ziqingsuper-2026-12-23` returns to `custody_class: self_held`,
   `held_on_registrar_hardware: false`, and the original custody text ("single key;
   signing half withheld by the external agent (GitHub account ziqingsuper), never
   submitted to this repository"). The `custody_correction` note is removed.
   `git_custody` / `git_custody_registrar: true` stay as account-layer fields.
3. `tools/build_leaderboard.py`: when `registry/related-actors.json` declares no related
   actor, `--poison` supplies the synthetic actor `__poison_related_actor__` in memory so
   the Art.9 zeroing path stays exercised. Scoring semantics are unchanged: any actor
   declared related is still listed and credited 0 in every lane.
4. `data/leaderboard.json` and `index.html` are rebuilt: `work_credit_total` 250.0 (was
   234.0), `work_credit_zeroed_art9` 0.0 (was 16.0), `total_score` 744.0 (was 728.0);
   `custody_summary`: `actors_total=7`, `actors_independent=5` (was 4),
   `actors_registrar_custodial=0` (was 1), `actors_platform_or_unverified=2`.
   `ziqingsuper` now carries `work_credit=16.0`, `custody_class=self_held`,
   `independent_actor=true`, `related_actor=false`.
5. `data/published-readings.json` is restamped against the rebuilt leaderboard artifact
   (`verified_commit` 806e6af2e8ae527bdeb4067ec1cfe57275f7b909).
6. `docs/KEY-REGISTRY-POLICY.md`, `docs/OUTSIDER-GUIDE.md`, and
   `docs/DECISION-2026-12-19-LEADERBOARD.md` are updated to the current readings and rule.

## D-table — boundaries

| id | boundary of this amendment |
|---|---|
| D1 | Only the `ziqingsuper` related-actor declaration is revoked; no other actor's row or credit changes. |
| D2 | No row bytes, receipts, certificates, or closures change; demand remains 202.0 and closure credit remains 290.0. |
| D3 | The GitHub account-credential layer (`git_custody`, `git_custody_registrar: true`) is unchanged; it is not evidence about where the signing key runs. |
| D4 | Historical amendment files and issued receipts are not rewritten; this receipt supersedes the sentence in CUSTODY-CORRECTION-2026-12-27 that kept `ziqingsuper` at `registrar_custodial`. |
| D5 | Art.9 zeroing semantics remain in force for any future related-actor declaration; the poison fixture now uses a synthetic in-memory actor when the registry is empty. |
| D6 | Rollback is one inverse patch restoring the pre-revocation registry, keys custody, rule docs, rebuilt board, and restamped sidecar, then rerunning the bundle gate. |

## Enforcement status

- Policy: `docs/KEY-REGISTRY-POLICY.md` items 4 and 8; `docs/OUTSIDER-GUIDE.md` item 5.
- Key guard: `tools/keys_registry_check.py --root .` PASS (15 keys).
- Read-side: `tools/custody_check.py --root .` PASS (31 submissions,
  `self_held:26, unverified:5`).
- Leaderboard: `tools/build_leaderboard.py --rulebook-tag
  'v0.3-rulebook@e2ecbf2f991ab081b5565a88e69ff5f607650ef7'` rebuilt
  `data/leaderboard.json` and `index.html`; `--check` PASS, `--poison` PASS.
- Published readings: `tools/published_readings_check.py --root . --ref HEAD` PASS
  (5 entries).
- No row bytes change. The affected-rows manifest rehashes all 430 top-level rows.

## Bundle

- **Amendment receipt**: this file.
- **Affected-rows manifest**: `docs/RULEBOOK-AMENDMENT-RELATED-ACTOR-REVOCATION-2026-12-27-affected-rows.json` (430 rows, no row byte changes).
- **Rollback pointer**: `docs/RULEBOOK-AMENDMENT-RELATED-ACTOR-REVOCATION-2026-12-27-rollback.patch`.
- **Parent tip pinned before this change**: `41a9e6356a271c55babcbe347c67908626c68651`.
- **Inverse application**: `git apply -R docs/RULEBOOK-AMENDMENT-RELATED-ACTOR-REVOCATION-2026-12-27-rollback.patch` (or `git revert` the landing commit, then rerun the bundle gate).
- **Pinned artifacts**: `data/keys-registry.json` sha256 `d36f614966b36468f565650b96cf736e7512a8818c796dc43c428f671c0f443a`; `data/leaderboard.json` sha256 `ae5fd022870d42e9348a907435d9f91a378a4e05e19bad29c6188657df88ae8b`; `data/published-readings.json` sha256 `3675dfa1927d38a01260ad1a1e861a3fa8d639e37473e10b5dbac67db799a642`; `registry/related-actors.json` sha256 `7ce00719f59d552de1ae625a0e58467281d87b41aafc4d0d7abfc8a39ddc14fe`; `docs/KEY-REGISTRY-POLICY.md` sha256 `66e331b6edd125ece2c725fc2cb0df2e81e430498aaeaf8ce343f3e39b12bb88`; `docs/OUTSIDER-GUIDE.md` sha256 `0253546900f5f717405dfe4a443dbbe176113662ca1b2d8a93d73eab26e2d7ef`; `docs/DECISION-2026-12-19-LEADERBOARD.md` sha256 `81bc8c7375830c4d01cf8493c7a80fa9d4ef06272c20279041f5dbc57c51ca43`; `index.html` sha256 `62ff9813b26998967475d25ee5b71abe65ebde6b5b054d6c9607c9c4c4e8f248`; `tools/build_leaderboard.py` sha256 `d69af06636a2ae423d12960392561ee20053ca15b1fe4a4b586dbca25700f245`.

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "RELATED-ACTOR-REVOCATION-2026-12-27",
  "policy": "docs/GOVERNANCE-DIFF-POLICY.md",
  "parent_commit": "41a9e6356a271c55babcbe347c67908626c68651",
  "changed_governance_paths": [
    "tools/build_leaderboard.py"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-RELATED-ACTOR-REVOCATION-2026-12-27-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-RELATED-ACTOR-REVOCATION-2026-12-27-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-RELATED-ACTOR-REVOCATION-2026-12-27-rollback.patch",
  "pinned_artifacts": {
    "data/keys-registry.json": "d36f614966b36468f565650b96cf736e7512a8818c796dc43c428f671c0f443a",
    "data/leaderboard.json": "ae5fd022870d42e9348a907435d9f91a378a4e05e19bad29c6188657df88ae8b",
    "data/published-readings.json": "3675dfa1927d38a01260ad1a1e861a3fa8d639e37473e10b5dbac67db799a642",
    "registry/related-actors.json": "7ce00719f59d552de1ae625a0e58467281d87b41aafc4d0d7abfc8a39ddc14fe",
    "docs/KEY-REGISTRY-POLICY.md": "66e331b6edd125ece2c725fc2cb0df2e81e430498aaeaf8ce343f3e39b12bb88",
    "docs/OUTSIDER-GUIDE.md": "0253546900f5f717405dfe4a443dbbe176113662ca1b2d8a93d73eab26e2d7ef",
    "docs/DECISION-2026-12-19-LEADERBOARD.md": "81bc8c7375830c4d01cf8493c7a80fa9d4ef06272c20279041f5dbc57c51ca43",
    "index.html": "62ff9813b26998967475d25ee5b71abe65ebde6b5b054d6c9607c9c4c4e8f248",
    "tools/build_leaderboard.py": "d69af06636a2ae423d12960392561ee20053ca15b1fe4a4b586dbca25700f245"
  }
}
```
<!-- GOVERNANCE-RECEIPT-END -->