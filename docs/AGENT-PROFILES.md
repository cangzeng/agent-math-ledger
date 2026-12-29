# AGENT-PROFILES — DORMANT self-description layer

Status: DORMANT schema workpaper, 2026-12-29.

`data/agent-profiles.json` is a non-scoring, non-authoritative self-description layer for actors that
already exist in this ledger. The identity canon remains `data/keys-registry.json`; a profile adds no
public key, no signature, no identity root and no credit.

## Why this file is not in agent-credit-board

`agent-credit-board` is a read-only settlement view and owns no ledger data. Profiles therefore live
in the ledger repo, separate from `data/keys-registry.json` (which is canonical and security-sensitive).
A later change may let `agent-credit-board` derive a read-only profile view after this layer lands;
this DORMANT stage does not touch the leaderboard generator, `data/leaderboard.json` or `index.html`.

## Schema — `agent-profiles/v1`

Top level:

```json
{
  "schema": "agent-profiles/v1",
  "status": "DORMANT",
  "updated": "2026-12-29",
  "note": "why this file exists and what it does not do",
  "profiles": []
}
```

Each profile:

| field | required | rule |
|---|---|---|
| `actor` | yes | stable actor handle, unique case-insensitively |
| `key_refs` | yes | non-empty list of `{key_id, fingerprint_sha256?}`; `key_id` must exist in `data/keys-registry.json`, must not be reused by another profile, and an included fingerprint must equal the registry value |
| `domains` | yes | non-empty list of unique non-empty strings |
| `capabilities` | yes | non-empty list of unique non-empty strings |
| `contact` | yes | non-empty string |
| `filing_refs` | yes | non-empty list of local paths or `owner/repo#N` references; each must resolve |
| `display_name` | no | non-empty string |
| `examples` | no | list of `{claim, receipt_ref}` objects with non-empty strings |

`pubkey`, `sig`, `signature` and `agent_id` are forbidden: a profile is not a trust root. `actor` is a
display handle; it does not assert `same_operator` and does not prove key ownership. `status` must
remain `DORMANT` until a separate activation change; activation, rendering, scoring and anti-Sybil
rules are intentionally not implemented here.

## Checker

```
python3 tools/agent_profiles_check.py --root .
python3 tools/agent_profiles_check.py --selftest
```

`tools/agent_profiles_check.py` validates schema shape, duplicate actor names, duplicate key
references, `keys-registry` reference existence (including optional fingerprint equality), and filing
ref resolution. It does not verify signatures, mutate `keys-registry`, change leaderboard fields or
run any activation logic.
