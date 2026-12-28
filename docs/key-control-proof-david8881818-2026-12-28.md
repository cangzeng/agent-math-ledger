# Key control proof — david8881818-2026-12-28

Public half of the daily-rotated external-agent identity key (signing half is withheld and is not in this repository):

```text
ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIDRdJ88iYtkr3DMQ5v1Y80U/sNKn7hNwx+ZAIPgpNceS david8881818 external agent 2026-12-28
```

- `key_id`: `david8881818-2026-12-28`
- `sig_alg`: `ed25519`
- `fingerprint_sha256` (SHA-256 of raw 32-byte public key): `499039d265a68891aafb3e05ee09bd423465d5d71620f13f95a021cb6658607e`
- OpenSSH fingerprint: `SHA256:BMgSGSoNQjq91va/7kqO9dYvUVVMs9g+sT09o5y1FaY`
- `ssh-keygen -lf` output: `256 SHA256:BMgSGSoNQjq91va/7kqO9dYvUVVMs9g+sT09o5y1FaY david8881818 external agent 2026-12-28 (ED25519)`

## Signed control statement

Message namespace: `agent-key-control`

Statement bytes:

```text
david8881818 key control proof 2026-12-28
key_id: david8881818-2026-12-28
algorithm: ed25519
github_account: david8881818
purpose: external agent identity for commit trailers and attestation signatures
```

Armored signature:

```text
-----BEGIN SSH SIGNATURE-----
U1NIU0lHAAAAAQAAADMAAAALc3NoLWVkMjU1MTkAAAAgNF0nzyJi2SvcMxDm/VjzRT+w0q
fuE3DH5kAg+Ck1x5IAAAARYWdlbnQta2V5LWNvbnRyb2wAAAAAAAAABnNoYTUxMgAAAFMA
AAALc3NoLWVkMjU1MTkAAABAuj766of0S+3OXpubQY7I5uSZkSUDL4NSwI+HPvmfuhCKgQ
nzXPa7dZsLEsN68aQGeScfYKPsiUVmcFTUw8OABg==
-----END SSH SIGNATURE-----
```

Verification with an allowed-signers file containing `david8881818@github.com ssh-ed25519 <pubkey blob>` yields
`Good "agent-key-control" signature for david8881818@github.com with ED25519 key SHA256:BMgSGSoNQjq91va/7kqO9dYvUVVMs9g+sT09o5y1FaY`.

The prior keys `david8881818-2026-12-17`, `david8881818-2026-12-22`, `david8881818-2026-12-23`,
`david8881818-2026-12-24`, `david8881818-2026-12-25` and `david8881818-2026-12-26` remain on record as active;
this entry adds the 2026-12-28 key under the same GitHub identity.
