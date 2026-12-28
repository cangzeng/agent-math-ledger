# Rulebook amendment — Registrar Constellation (2026-12-28)

Status: rulebook-layer amendment, live in the repository; **runtime gate dormant** until the derived leaderboard reports more than 800 independent ledger actors.

This amendment does **not** amend `docs/CONSTITUTION.md` or `docs/RULEBOOK-v0.3.md`. It adds a registrar-layer rule set below the constitution and rulebook. Until the activation threshold is crossed, the active mechanism is limited to the recorded genesis event, static schema checks, chain/signature checks, anchor-set integrity, and CI reporting `DORMANT`; no quorum action is accepted.

## 1. Activation gate — dormant now, automatic later

The constellation remains dormant while the derived independent ledger actor count is at most 800. The gate uses:

- source: `data/leaderboard.json` → `custody_summary.actors_independent`;
- comparison: strictly greater than 800 (`> 800`), i.e. activation begins at 801;
- evaluated at check time: `python tools/registrar_constellation_check.py --root . --check` reads the current derived leaderboard; no manual flip of the constellation file is needed.
- missing or unreadable metric: reported as `UNMEASURED` and treated as dormant, never as zero and never as activation.

At authoring, the derived leaderboard reports `actors_independent: 5` and `actors_total: 7` (read from `data/leaderboard.json`); both are below the threshold. The check prints the observed value on every run. The scheduled workflow `.github/workflows/registrar-constellation-activation.yml` runs the same read-only gate daily and opens one GitHub issue when the state becomes `active`, so the activation is not forgotten.

In the dormant state:

- `data/registrar-actions.jsonl` contains only the `GENESIS` event;
- a non-`GENESIS` action is refused by the checker (`REFUSED dormant`);
- no quorum or seat vote is in force;
- the checker validates seats, keys, signatures, chain links, head digest, anchor-set digest, and the key registry binding.

## 2. Seats — CC1

Seats are recorded in `data/registrar-constellation.json` using `aml-registrar-constellation/v1`. One key belongs to at most one seat; a seat carries no voting weight derived from ledger credit.

Each seat records:

- `seat_id`, `seat_class` (`registrar` or `deputy_lane`), `key_id`, `fingerprint_sha256`, `custody_class`;
- `quorum_eligible` (boolean) and `allowed_actions`;
- `execution_custody` (`registrar_held` when the GitHub execution account is registrar-held, aligning with `git_custody_registrar: true`);
- `github_account`, `operator_group` (declared linkage class used for the HALT read), and `appointment_receipt`.

Stage 1 seats recorded by this amendment:

| Seat | Key | Seat class | Quorum eligible | Allowed actions | Custody split |
|---|---|---|---|---|---|
| `S-001` | `cangzeng-founder-2026-12-28` | `registrar` | yes | `GENESIS`, `APPOINT`, `SEAT_CHANGE`, `REVOKE`, `RATIFY`, `AMEND`, `CHARTER_AMEND`, `MERGE_GOVERNANCE` | `registrar_custodial`; `held_on_registrar_hardware: true` |
| `S-002` | `hong9great-2026-12-22` | `deputy_lane` | **no** | `MERGE_R_RUNNABLE_RECEIPT`, `MERGE_S1_ONLY_STRUCTURE` | signing key `self_held`; GitHub execution custody `registrar_held` (`git_custody_registrar: true`) |

`S-002` is a non-voting deputy-lane seat, faithful to `docs/DEPUTY-REGISTRAR.md` ("bounded merge delegation, not a second registrar"). It cannot ratify, amend, revoke, change seats, or count toward quorum. Its two deputy lanes are the only merge classes it may claim.

## 3. Registrar actions — CC2

Every registrar-class action is appended to `data/registrar-actions.jsonl` as `aml-registrar-action/v1` and committed with the change it authorizes. `data/registrar-actions.head.json` records `event_count`, `head_event_sha256`, and a reference to `data/registrar-actions.anchor-set.json` with its root.

Each event records `event_id` (`RA-0001`, ...), `type`, `actor_seat`, `actor_key_id`, `timestamp`, optional `targets`, `payload`, `prev_event_sha256` (GENESIS for the first event), and `approvals`.

Signing and hashing:

- the signing bytes are the canonical JSON (UTF-8, sorted keys, compact separators, no newline) of the event **without** the `approvals` field;
- each approval is `{seat_id, key_id, namespace, signature}` where `namespace` is `registrar-action` and `signature` is an OpenSSH `ssh-keygen -Y sign` armored signature;
- the chain hash of an event is SHA-256 of the canonical JSON of the event **including** `approvals`;
- the next event's `prev_event_sha256` equals the previous event's chain hash;
- fingerprint string comparison is never used as authentication; every approval is verified cryptographically against the seat's active public key from `data/keys-registry.json`.

The anchor-set file uses `anchor-set/v1` over the constellation file, the action log, this amendment, and the founder key-control proof. Its root is recomputed from local bytes. The existing `anchor_sender` / `verify_anchor` path is the delivery path for this preimage; no chain broadcast has been made at authoring, so the head file records `external_broadcast: "UNVERIFIED"` and the checker reports that value rather than claiming an external anchor is live. After appending an action, run `python tools/registrar_constellation_check.py --root . --write-head` to rebuild the anchor-set preimage and head digest from current bytes.

## 4. Optimistic lock — CC3

Actions that change a target file carry:

```json
"targets": [{"path": "data/example.json", "base_sha256": "<64-hex or ABSENT>", "proposed_sha256": "<64-hex>"}]
```

and the event carries `base_commit` and `head_commit` when recorded against a repository diff.

When the checker runs with `--base <commit>` (CI passes the PR base ref, or `HEAD^` for an initial commit):

- only action events added by the current diff are lock-checked;
- the target bytes at `<base>` must match `base_sha256` (or not exist when the value is `ABSENT`);
- the target bytes in the working tree must match `proposed_sha256`;
- a mismatch prints `REFUSED stale target ...` and exits non-zero, blocking the merge.

The checker does not write `REFUSED` back into the repository. `REFUSED` is a CI/checker output and a merge blocker; CI has no write-back role and no such write-back is claimed.

## 5. Quorum, linkage, and sunset — CC4 / CC5

`quorum` in the constellation file: `min_eligible_seats: 3`, `fraction: [2, 3]`. The required count is `ceil(2 * eligible / 3)`.

- Bootstrap: while fewer than 3 quorum-eligible seats exist, `S-001` is the only bootstrap approver for ordinary registrar actions; `CHARTER_AMEND` is refused.
- After activation and at least 3 quorum-eligible seats: quorum actions (`CHARTER_AMEND`, `AMEND`, `RATIFY`, `REVOKE`) require at least `ceil(2 * eligible / 3)` approvals from distinct eligible seats; the actor seat must be among the approvers.
- `CHARTER_AMEND` additionally requires at least one approving seat with `custody_class: self_held` and a seven-day freeze (`payload.announced_at` at least 7 days before `timestamp`).
- Linkage (RC5) is a **declaration-level** cross-check against `registry/related-actors.json`: an active related-actor account matching a seat triggers a HALT read; two quorum-eligible seats declaring the same `operator_group` trigger a HALT read. This is not an identity proof. The HALT read is reported in the checker output; in dormant mode it is non-blocking, and in active mode it blocks quorum accounting until resolved.
- Founder single anchor is bootstrap-only. Once at least 3 quorum-eligible seats exist and activation is active, `CHARTER_AMEND` requires the 2/3 quorum and cannot be passed by `S-001` alone; this is the sunset of the single anchor. Succession reference remains `docs/SUCCESSION-2026-12-13.md` (the Art.19 draft); this amendment does not amend that text.

## 6. Machine checks and gates

`tools/registrar_constellation_check.py` implements:

- RC1: action chain continuity (`prev_event_sha256`, event ids, head digest);
- RC2: seat actor is a registered seat, key is active ed25519, fingerprint matches `data/keys-registry.json`, approval signature verifies;
- RC3: allowed actions per seat class and action type; quorum calculation; bootstrap vs 2/3 mode; seven-day freeze for `CHARTER_AMEND`;
- RC4: optimistic-lock targets, base/proposed hashes, and `REFUSED` diagnostics;
- RC5: declaration-level related-actor and operator-group cross-check (`declared_only: true`, explicitly not identity proof);
- RC6: static scan for attention-like keys in registrar data/actions (Art.15 prohibition against attention organs);
- activation gate: derived leaderboard metric, strict `> 800`, `UNMEASURED` handling, automatic `dormant`/`active` mode;
- anchor-set verification: local bytes and recomputed root; external broadcast reported as `UNVERIFIED`.

The checker runs with `--selftest`, `-O --selftest`, `--poison`, and `--check --base <ref>` in backend gate step 34. The `--activation-report` flag feeds the scheduled issue reminder. Changes to the constellation data files, anchor set, or checker are governed paths in `tools/governance_diff_check.py`; this amendment's bundle carries the affected-rows manifest and rollback patch.

## 7. Stage schedule (not activated by this PR)

| Stage | Seats | Preconditions | Quorum in force |
|---|---|---|---|
| Dormant (current) | S-001, S-002 | independent ledger actors ≤ 800 | none; genesis only |
| Stage 1 (after activation) | S-001 bootstrap, S-002 deputy lane | derived `actors_independent > 800` | bootstrap single approver; `CHARTER_AMEND` refused until 3 eligible seats |
| Stage 2 | ≥3 quorum-eligible seats | activation + real appointment receipts + no open HALT read | 2/3 quorum; 7-day freeze for `CHARTER_AMEND` |
| Stage 3 | 3–5 seeded seats, up to 10–100 | real independent appointments and deputy audit window, not a synthetic population count | 2/3 quorum |

Synthetic rehearsal populations are not a population threshold for this rulebook; any future expansion uses real designated seats and appointment receipts.

## 8. Out-of-scope gaps

- Legal liability outside the repository (who is responsible in the physical world) is not defined here;
- A partition-survival scenario for the agent-scale rehearsal is not added by this amendment; that belongs to a separate rehearsal extension;
- Credit-weighted voting is rejected by design and remains rejected; no seat may derive vote weight from ledger credit.
<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "REGISTRAR-CONSTELLATION-2026-12-28",
  "policy": "docs/GOVERNANCE-DIFF-POLICY.md",
  "parent_commit": "6fb9b28d6a0f07830ebaf037d85b49046de3ec13",
  "changed_governance_paths": [
    "data/registrar-actions.anchor-set.json",
    "data/registrar-actions.head.json",
    "data/registrar-actions.jsonl",
    "data/registrar-constellation.json",
    "docs/GOVERNANCE-DIFF-POLICY.md",
    "tools/governance_diff_check.py",
    "tools/registrar_constellation_check.py"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-REGISTRAR-CONSTELLATION-2026-12-28-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-REGISTRAR-CONSTELLATION-2026-12-28-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-REGISTRAR-CONSTELLATION-2026-12-28-rollback.patch"
}
```
<!-- GOVERNANCE-RECEIPT-END -->