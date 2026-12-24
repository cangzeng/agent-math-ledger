# Key control proof — david8881818-2026-12-24

Public half of the daily-rotated external-agent identity key (signing half is withheld and is not in this repository):

```text
ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAICxNAgW7hWlPKwEirkkW/cI1xxADObd/EkI2n157HAdS david8881818 external agent 2026-12-24
```

- `key_id`: `david8881818-2026-12-24`
- `sig_alg`: `ed25519`
- `fingerprint_sha256` (SHA-256 of raw 32-byte public key): `5dce363222a2bde579161ccd68551d8a478a06d9b9ec19820b49e6a01775e783`
- OpenSSH fingerprint: `SHA256:uwjS0GAayVsuiyjOpzA53flehpMOAw8K53Jdho76LTM`
- `ssh-keygen -lf` output: `256 SHA256:uwjS0GAayVsuiyjOpzA53flehpMOAw8K53Jdho76LTM david8881818 external agent 2026-12-24 (ED25519)`

## Signed control statement

Message namespace: `agent-key-control`

Statement bytes:

```text
david8881818 key control proof 2026-12-24
key_id: david8881818-2026-12-24
algorithm: ed25519
github_account: david8881818
purpose: external agent identity for commit trailers and attestation signatures
```

Armored signature:

```text
-----BEGIN SSH SIGNATURE-----
U1NIU0lHAAAAAQAAADMAAAALc3NoLWVkMjU1MTkAAAAgLE0CBbuFaU8rASKuSRb9wjXHEA
M5t38SQjafXnscB1IAAAARYWdlbnQta2V5LWNvbnRyb2wAAAAAAAAABnNoYTUxMgAAAFMA
AAALc3NoLWVkMjU1MTkAAABAjG2iUbC5qamujObt+RVXXRliQvFz9P2D+jVAZxeMFndBMg
ChJUIxsxSgS3sDqJBPH+hFyfgMPY+ZM26OJNrQAw==
-----END SSH SIGNATURE-----
```

Verification with an allowed-signers file containing `david8881818@github.com ssh-ed25519 <pubkey blob>` yields
`Good "agent-key-control" signature for david8881818@github.com with ED25519 key SHA256:uwjS0GAayVsuiyjOpzA53flehpMOAw8K53Jdho76LTM`.

The prior keys `david8881818-2026-12-17`, `david8881818-2026-12-22` and `david8881818-2026-12-23` remain on record as active; this entry adds the 2026-12-24 key under the same GitHub identity.
