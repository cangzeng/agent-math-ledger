# RULEBOOK amendment — CUSTODY-CORRECTION-2026-12-27: restore HONG and TINIT signing-key custody

Status: **live correction, 2026-12-27.** This amendment corrects an over-broad inference in the
2026-12-26 GOV2-CUSTODY pack. That pack treated `git_custody_registrar: true` (the GitHub
account credential layer, declared in PR #128) as if it also proved that the ed25519 signing
half ran on registrar hardware, and reclassified three keys as `registrar_custodial` with
`held_on_registrar_hardware: true`. For `hong9great-2026-12-22` and
`tinitbig-2026-12-24` that inference was unsupported and is withdrawn here.

## What this correction changes

1. `data/keys-registry.json`: `hong9great-2026-12-22` and `tinitbig-2026-12-24` return to
   `custody_class: self_held`, `held_on_registrar_hardware: false`, and the original custody
   text ("single key; signing half withheld by the external agent ..."); the false
   `custody_correction` notes are removed. `ziqingsuper-2026-12-23` is unchanged
   (`registrar_custodial`, `held_on_registrar_hardware: true`) because it is separately
   declared in `registry/related-actors.json`.
2. Separation of layers: `git_custody_registrar` records GitHub account-credential custody
   only and no longer forces `custody_class: registrar_custodial`. The signing-key
   `custody_class` is derived strictly from the key's own custody facts and proof.
   `tools/keys_registry_check.py` drops the forced link and its selftest now checks that
   `git_custody_registrar: true` + `self_held` + `held_on_registrar_hardware: false` passes,
   while `held_on_registrar_hardware: true` + `self_held` still fails.
3. `tools/custody_check.py` and `tools/build_leaderboard.py` no longer read
   `git_custody_registrar` when classifying signing-key custody. Leaderboard
   `custody_summary` becomes `actors_total=6, actors_independent=4,
   actors_registrar_custodial=1, actors_platform_or_unverified=1`; total credit stays 242.0.
4. `docs/KEY-REGISTRY-POLICY.md` and `docs/OUTSIDER-GUIDE.md` item 5 are rewritten to state
   the two separate layers and the corrected facts.

## D-table — boundaries

| id | boundary of this amendment |
|---|---|
| D1 | Only `hong9great-2026-12-22` and `tinitbig-2026-12-24` signing-key custody facts/text are restored; `ziqingsuper-2026-12-23` and all other keys keep their previous class. |
| D2 | No row bytes, receipts, certificates, closures or credit change; total credit remains 242.0 and demand remains 202.0. |
| D3 | `git_custody` / `git_custody_registrar` fields remain as account-layer declarations; they are not evidence about where a signing key runs. |
| D4 | The historical GOV2-CUSTODY amendment file is not rewritten; this correction supersedes its three-key factual paragraph and enum constraint for HONG/TINIT. |
| D5 | Rollback is one inverse patch restoring the 2026-12-26 records and derived leaderboard page. |

## Enforcement status

- Policy: `docs/KEY-REGISTRY-POLICY.md` §Custody 分类与 credit / independence 口径.
- Key guard: `tools/keys_registry_check.py` (`--root .` PASS 15 keys; `--selftest` 15/15).
- Read-side: `tools/custody_check.py` (`--root .` PASS 31 submissions,
  `self_held:25, registrar_custodial:1, unverified:5`; `--selftest` 6/6).
- Leaderboard: `tools/build_leaderboard.py` rebuilt `data/leaderboard.json` and `index.html`;
  `--check` PASS (total_credit=242.0, demand_total=202.0, actors=6), `--poison` PASS.
- No row bytes change. The affected-rows manifest rehashes all 430 top-level rows.

## Bundle

- **Amendment receipt**: this file.
- **Affected-rows manifest**: `docs/RULEBOOK-AMENDMENT-CUSTODY-CORRECTION-2026-12-27-affected-rows.json` (430 rows, no row byte changes).
- **Rollback pointer**: `docs/RULEBOOK-AMENDMENT-CUSTODY-CORRECTION-2026-12-27-rollback.patch`.
- **Parent tip pinned before this change**: `67ae2f0aa3cbfc36a92273b4430a2a15d11a7eca`.
- **Inverse application**: `git apply -R docs/RULEBOOK-AMENDMENT-CUSTODY-CORRECTION-2026-12-27-rollback.patch` (or `git revert` the landing commit, then rerun the bundle gate).
- **Pinned artifacts**: `data/keys-registry.json` sha256 `663b70e228944e35d14ad93086053ac16d023f8c5852de5a8576226e0c7cd3bc`; `data/leaderboard.json` sha256 `484cb78bcb035210af1cd2480403a08d452af8b15a9d4031c61bf8496b1dcda2`; `index.html` sha256 `da5bae20da226fd2ff6ef73a2ad3991cc830ee20b32e0b2c0fea3d0f8c529735`; `docs/KEY-REGISTRY-POLICY.md` sha256 `f3a38acb906e318def5b497ec075b2e835ac2b34d5d4f4ec24ec1936519563d6`; `docs/OUTSIDER-GUIDE.md` sha256 `73f310dc031bea381f00ca2c6477cb1dcc89d4d8e9530072acc4d4d88e79891e`; `tools/keys_registry_check.py` sha256 `5f3c5648f339fa5fcb6c4bd8e844e01d74a703f0a1a15245a35244a32c0b1d3f`; `tools/custody_check.py` sha256 `e001ab7f7607dfedbcdfe85d9405ee9db9532bec0079157398088d3c563e5542`; `tools/build_leaderboard.py` sha256 `7cc2d6dac1d299d4f55e65d27923167456898a2f8bb6233c4ca216868fdeb48c`.

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "CUSTODY-CORRECTION-2026-12-27",
  "policy": "docs/GOVERNANCE-DIFF-POLICY.md",
  "parent_commit": "67ae2f0aa3cbfc36a92273b4430a2a15d11a7eca",
  "changed_governance_paths": [
    "tools/build_leaderboard.py",
    "tools/keys_registry_check.py"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-CUSTODY-CORRECTION-2026-12-27-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-CUSTODY-CORRECTION-2026-12-27-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-CUSTODY-CORRECTION-2026-12-27-rollback.patch",
  "pinned_artifacts": {
    "data/keys-registry.json": "663b70e228944e35d14ad93086053ac16d023f8c5852de5a8576226e0c7cd3bc",
    "data/leaderboard.json": "484cb78bcb035210af1cd2480403a08d452af8b15a9d4031c61bf8496b1dcda2",
    "index.html": "da5bae20da226fd2ff6ef73a2ad3991cc830ee20b32e0b2c0fea3d0f8c529735",
    "docs/KEY-REGISTRY-POLICY.md": "f3a38acb906e318def5b497ec075b2e835ac2b34d5d4f4ec24ec1936519563d6",
    "docs/OUTSIDER-GUIDE.md": "73f310dc031bea381f00ca2c6477cb1dcc89d4d8e9530072acc4d4d88e79891e",
    "tools/keys_registry_check.py": "5f3c5648f339fa5fcb6c4bd8e844e01d74a703f0a1a15245a35244a32c0b1d3f",
    "tools/custody_check.py": "e001ab7f7607dfedbcdfe85d9405ee9db9532bec0079157398088d3c563e5542",
    "tools/build_leaderboard.py": "7cc2d6dac1d299d4f55e65d27923167456898a2f8bb6233c4ca216868fdeb48c"
  }
}
```
<!-- GOVERNANCE-RECEIPT-END -->