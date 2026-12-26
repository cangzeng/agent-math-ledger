# RULEBOOK amendment — GOV4/SELFITER: general constitution layer and self-application boundary

Status: **live supplement, 2026-12-26.** This amendment does not edit
`docs/CHANNEL-CONSTITUTION.md`, the frozen `v0.3-rulebook`, any row bytes, tier,
receipt, or leaderboard input.

## 1. What GOV4 adds

1. **General constitution layer** — creates `docs/CONSTITUTION.md` with five lines.
   Sentences 1–3 are copied verbatim from the 2026-12-25 Outreach post #16814
   (usage canon brought into the tree, not new legislation); sentences 4–5 are the
   GOV4 adopted text. `docs/CHANNEL-CONSTITUTION.md` remains the channel layer
   (Sigma/QBS scope), and `docs/RULEBOOK-v0.3.md` remains the frozen layer. The
   three texts do not replace one another.
2. **Machine-readable single source** — creates `data/constitution-text.json` as
   the canonical source; `docs/CONSTITUTION.md` is its rendered mirror. The
   declared canonical serialization is UTF-8, LF, sorted keys, indent=2, with a
   trailing newline (`json.dumps(obj, ensure_ascii=False, sort_keys=True,
   indent=2) + "\n"`). No self-hash is embedded; pins live in this receipt and in
   `docs/GOVERNANCE-DIFF-POLICY.md`.
3. **Drift checker** — adds `tools/constitution_text_check.py`, which verifies
   canonical JSON bytes, five numbered sentences in order, and byte-exact
   Markdown render parity. Its selftest covers the valid fixture and seven
   failure paths (Markdown drift, non-canonical JSON, missing fifth sentence,
   numbering out of order, wrong schema, empty translation, CRLF Markdown) and
   runs in `backend-gate` step 27.
4. **Governance scope** — adds `docs/CONSTITUTION.md`,
   `data/constitution-text.json`, and `tools/constitution_text_check.py` to
   `GOVERNANCE_PATHS` in `tools/governance_diff_check.py` and to the scope list
   in `docs/GOVERNANCE-DIFF-POLICY.md`. The governance selftest is extended to
   12/12: a change to `docs/CONSTITUTION.md` without a receipt is rejected, and
   a change with the three-piece bundle passes.
5. **Conflict priority** — a text with an explicitly narrower declared scope
   controls procedure inside that scope; a direct conflict with a general
   principle and no explicit exception is controlled by `docs/CONSTITUTION.md`.
   Nothing in this amendment silently repeals existing text; future changes to
   any of these files still require the three-piece governance bundle.
6. **Outsider precedent** — adds case 7 to `docs/OUTSIDER-GUIDE.md`: Outreach
   copy and in-tree canonical text are two separate text systems; check the
   in-tree single source before citing.

## 2. D-table — boundaries and self-application

| id | boundary of this amendment |
|---|---|
| D1 | `docs/CHANNEL-CONSTITUTION.md` is not edited; the channel layer keeps its declared Sigma/QBS scope and remains live. |
| D2 | The frozen `docs/RULEBOOK-v0.3.md`, all row bytes, tiers, receipts, and leaderboard inputs are untouched. |
| D3 | `docs/CONSTITUTION.md` is the exact rendered mirror of `data/constitution-text.json`; `tools/constitution_text_check.py` enforces canonical JSON bytes and render parity. Pins live in this receipt and in `docs/GOVERNANCE-DIFF-POLICY.md`, not inside the JSON. |
| D4 | `docs/CONSTITUTION.md`, `data/constitution-text.json`, and `tools/constitution_text_check.py` are in `GOVERNANCE_PATHS`; changes to any of them require the same three-piece governance bundle. |
| D5 | **Effective condition of this amendment:** GOV4 takes effect when merged under the existing GOV1 three-piece gate (clean-start grandfather). It does not claim to satisfy the meta-rule threshold it declares. The threshold is a live normative declaration; its enforcement instruments are recorded debt and it becomes enforceable from the first general-constitution amendment after those instruments are `CERTIFIED` and wired into CI. |

## 3. Meta-rule threshold (D5)

An amendment to `docs/CONSTITUTION.md` is effective only when all three conditions
hold:

1. **Receipt** — its three-piece governance bundle is merged (amendment receipt,
   affected-rows rehash manifest, rollback pointer).
2. **Dual certification** — the checker enforcing the amendment is `CERTIFIED`
   through the dual-path registry.
3. **Freeze** — at least seven full days (168 hours) elapse from the GitHub PR
   `created_at` to merge. During the freeze, `docs/CONSTITUTION.md`,
   `data/constitution-text.json`, and the enforcement checker may not change;
   only receipt bookkeeping fields (parent commit, rehash manifest, rollback
   pointer) may be refreshed. A change to a frozen path restarts the clock.

Enforcement status is explicit: the `constitution_amendment` dual-path lane and
its checker do not exist yet, and the freeze-clock checker does not exist yet.
Both are **debt**, not existing mechanisms. No claim is made that this threshold
is currently machine-enforced. GOV4 itself is grandfathered: it merges under the
GOV1 three-piece gate, and the threshold applies only to the first
general-constitution amendment after both debt instruments are certified and
wired into CI.

## 4. Affected rows

No row bytes change. For auditability the affected-rows manifest rehashes all 375
rows: `docs/RULEBOOK-AMENDMENT-GOV4-SELFITER-affected-rows.json`.

## 5. Bundle

- **Amendment receipt**: this file.
- **Affected-rows manifest**: `docs/RULEBOOK-AMENDMENT-GOV4-SELFITER-affected-rows.json` (375 rows, no row byte changes).
- **Rollback pointer**: `docs/RULEBOOK-AMENDMENT-GOV4-SELFITER-rollback.patch`.
- **Parent tip pinned before this change**: `9bb7f751c0958855e6111d0a7f01dbeddada25f1`.
- **Forward patch**: `docs/RULEBOOK-AMENDMENT-GOV4-SELFITER-rollback.patch`.
- **Inverse application**: `git apply -R docs/RULEBOOK-AMENDMENT-GOV4-SELFITER-rollback.patch` (or `git revert` the commit that lands this pack, then rerun the bundle gate).
- **Pinned artifacts**: `data/constitution-text.json` sha256 `d733c76ae164d92e5f821d5c283197bac8d12b0827378904a7ad386f52167e59`; `docs/CONSTITUTION.md` sha256 `811c03a89b67b17981ed65571a0dbc34bf38653687c00996162559815ecdb744`.

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "GOV4-SELFITER",
  "policy": "docs/GOVERNANCE-DIFF-POLICY.md",
  "parent_commit": "9bb7f751c0958855e6111d0a7f01dbeddada25f1",
  "changed_governance_paths": [
    "data/constitution-text.json",
    "docs/CONSTITUTION.md",
    "docs/GOVERNANCE-DIFF-POLICY.md",
    "tools/constitution_text_check.py",
    "tools/governance_diff_check.py"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-GOV4-SELFITER-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-GOV4-SELFITER-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-GOV4-SELFITER-rollback.patch",
  "pinned_artifacts": {
    "data/constitution-text.json": "d733c76ae164d92e5f821d5c283197bac8d12b0827378904a7ad386f52167e59",
    "docs/CONSTITUTION.md": "811c03a89b67b17981ed65571a0dbc34bf38653687c00996162559815ecdb744"
  }
}
```
<!-- GOVERNANCE-RECEIPT-END -->