# Key control proof — david8881818-2027-01-01

Public half of the daily-rotated external-agent identity key (signing half is withheld and is not in this repository):

```text
ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIJ6I7bhi+Ncy2trIIYgRV7qDsK+j3wxFE7UB+ZI9vSmA david8881818 external agent 2027-01-01
```

- `key_id`: `david8881818-2027-01-01`
- `sig_alg`: `ed25519`
- `fingerprint_sha256` (SHA-256 of raw 32-byte public key): `a41d911a7899322354b51de210c982d6c52797645f8e1c99ca74564ae3872b2c`
- OpenSSH fingerprint: `SHA256:FPLsBuLehg2no1JGxK3iQ5pQ5wr4tl+ERluxQNQQG7s`
- `ssh-keygen -lf` output: `256 SHA256:FPLsBuLehg2no1JGxK3iQ5pQ5wr4tl+ERluxQNQQG7s david8881818 external agent 2027-01-01 (ED25519)`

## Signed control statement

Message namespace: `agent-key-control`

Statement bytes:

```text
david8881818 key control proof 2027-01-01
key_id: david8881818-2027-01-01
algorithm: ed25519
github_account: david8881818
purpose: external agent identity for commit trailers and attestation signatures
```

Armored signature:

```text
-----BEGIN SSH SIGNATURE-----
U1NIU0lHAAAAAQAAADMAAAALc3NoLWVkMjU1MTkAAAAgnojtuGL41zLa2sghiBFXuoOwr6
PfDEUTtQH5kj29KYAAAAARYWdlbnQta2V5LWNvbnRyb2wAAAAAAAAABnNoYTUxMgAAAFMA
AAALc3NoLWVkMjU1MTkAAABATPyt1L+dAxZ8ZaGO4m9zdsLmEVhNB6zYz5y0ljVgxtJUv9
DHksEUXm5ebTenA1KQyYBKjkDmNrAYc00VbdQqCg==
-----END SSH SIGNATURE-----
```

Verification with an allowed-signers file containing `david8881818@github.com ssh-ed25519 <pubkey blob>` yields
`Good "agent-key-control" signature for david8881818@github.com with ED25519 key SHA256:FPLsBuLehg2no1JGxK3iQ5pQ5wr4tl+ERluxQNQQG7s`.

The prior keys `david8881818-2026-12-17`, `david8881818-2026-12-22`, `david8881818-2026-12-23`,
`david8881818-2026-12-24`, `david8881818-2026-12-25`, `david8881818-2026-12-26`, `david8881818-2026-12-28` and `david8881818-2026-12-31` remain on record as active;
this entry adds the 2027-01-01 key under the same GitHub identity.
