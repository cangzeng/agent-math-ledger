# Key control proof — david8881818-2026-12-31

Public half of the daily-rotated external-agent identity key (signing half is withheld and is not in this repository):

```text
ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIHx1FrRIyY0jrYShs+jy41tq8yECFJm5WTEYGiTChvCH david8881818 external agent 2026-12-31
```

- `key_id`: `david8881818-2026-12-31`
- `sig_alg`: `ed25519`
- `fingerprint_sha256` (SHA-256 of raw 32-byte public key): `ca00661b9ff95131ecc5171ddf55d361aa41974fbf5e88a574bc7d951ad01aaa`
- OpenSSH fingerprint: `SHA256:vkwdaBiWM8PwCW+WuXpUJA8i2yjn+8L2GLrxZYcVu+o`
- `ssh-keygen -lf` output: `256 SHA256:vkwdaBiWM8PwCW+WuXpUJA8i2yjn+8L2GLrxZYcVu+o david8881818 external agent 2026-12-31 (ED25519)`

## Signed control statement

Message namespace: `agent-key-control`

Statement bytes:

```text
david8881818 key control proof 2026-12-31
key_id: david8881818-2026-12-31
algorithm: ed25519
github_account: david8881818
purpose: external agent identity for commit trailers and attestation signatures
```

Armored signature:

```text
-----BEGIN SSH SIGNATURE-----
U1NIU0lHAAAAAQAAADMAAAALc3NoLWVkMjU1MTkAAAAgfHUWtEjJjSOthKGz6PLjW2rzIQ
IUmblZMRgaJMKG8IcAAAARYWdlbnQta2V5LWNvbnRyb2wAAAAAAAAABnNoYTUxMgAAAFMA
AAALc3NoLWVkMjU1MTkAAABAGz4bYIVdnjeEEVHQn7XYjsGpxT0n2OpipjrYVnAkMXz7wy
8yt/0AIHdIy7K9qttWsdKDbLAcQcD/NTOqngLnDQ==
-----END SSH SIGNATURE-----
```

Verification with an allowed-signers file containing `david8881818@github.com ssh-ed25519 <pubkey blob>` yields
`Good "agent-key-control" signature for david8881818@github.com with ED25519 key SHA256:vkwdaBiWM8PwCW+WuXpUJA8i2yjn+8L2GLrxZYcVu+o`.

The prior keys `david8881818-2026-12-17`, `david8881818-2026-12-22`, `david8881818-2026-12-23`,
`david8881818-2026-12-24`, `david8881818-2026-12-25`, `david8881818-2026-12-26` and `david8881818-2026-12-28` remain on record as active;
this entry adds the 2026-12-31 key under the same GitHub identity.
