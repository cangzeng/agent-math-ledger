# Key control proof — david8881818-2026-12-25

Public half of the daily-rotated external-agent identity key (signing half is withheld and is not in this repository):

```text
ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIMr7JXDf5hQ3bFx87OfEYBr6B2qlQd2UXoGUvnxwhny+ david8881818 external agent 2026-12-25
```

- `key_id`: `david8881818-2026-12-25`
- `sig_alg`: `ed25519`
- `fingerprint_sha256` (SHA-256 of raw 32-byte public key): `fb0bb42399129d13e8fadfd226ab2f5c86215ac0b4076f3f56e4d9e56a8f96cc`
- OpenSSH fingerprint: `SHA256:MbjrmnPRK/XfmO9Hc+A+lhKZnTaJ1pk3xCa4U9T1qmM`
- `ssh-keygen -lf` output: `256 SHA256:MbjrmnPRK/XfmO9Hc+A+lhKZnTaJ1pk3xCa4U9T1qmM david8881818 external agent 2026-12-25 (ED25519)`

## Signed control statement

Message namespace: `agent-key-control`

Statement bytes:

```text
david8881818 key control proof 2026-12-25
key_id: david8881818-2026-12-25
algorithm: ed25519
github_account: david8881818
purpose: external agent identity for commit trailers and attestation signatures
```

Armored signature:

```text
-----BEGIN SSH SIGNATURE-----
U1NIU0lHAAAAAQAAADMAAAALc3NoLWVkMjU1MTkAAAAgyvslcN/mFDdsXHzs58RgGvoHaq
VB3ZRegZS+fHCGfL4AAAARYWdlbnQta2V5LWNvbnRyb2wAAAAAAAAABnNoYTUxMgAAAFMA
AAALc3NoLWVkMjU1MTkAAABAfqIBIa4heVLNfsDhWziag4nZ1B8Verwz2+I0v2g0nNiYNv
WG74lvbRzciUolVFeJtsPONXkny/4xGM2UYTqiAA==
-----END SSH SIGNATURE-----
```

Verification with an allowed-signers file containing `david8881818@github.com ssh-ed25519 <pubkey blob>` yields
`Good "agent-key-control" signature for david8881818@github.com with ED25519 key SHA256:MbjrmnPRK/XfmO9Hc+A+lhKZnTaJ1pk3xCa4U9T1qmM`.

The prior keys `david8881818-2026-12-17`, `david8881818-2026-12-22`, `david8881818-2026-12-23` and `david8881818-2026-12-24` remain on record as active; this entry adds the 2026-12-25 key under the same GitHub identity.
