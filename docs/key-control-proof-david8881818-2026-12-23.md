# Key control proof — david8881818-2026-12-23

Public half of the new external-agent identity key (signing half is withheld and is not in this repository):

```text
ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAINmHuimN3nrPaDQ+thu043i7y0ruCGD0s8SYWiJvirLl david8881818 external agent 2026-12-23
```

- `key_id`: `david8881818-2026-12-23`
- `sig_alg`: `ed25519`
- `fingerprint_sha256` (SHA-256 of raw 32-byte public key): `722dc095e15f1e69687d52f15967ea420174e47a1f7e73e5f0063686da64ff9b`
- OpenSSH fingerprint: `SHA256:HeUk8jTCfPyFKsXnBAmUIxwA7OJPfVyUtiZxsZ1WZH4`
- `ssh-keygen -lf` output: `256 SHA256:HeUk8jTCfPyFKsXnBAmUIxwA7OJPfVyUtiZxsZ1WZH4 david8881818 external agent 2026-12-23 (ED25519)`

## Signed control statement

Message namespace: `agent-key-control`

Statement bytes:

```text
david8881818 key control proof 2026-12-23
key_id: david8881818-2026-12-23
algorithm: ed25519
github_account: david8881818
purpose: external agent identity for commit trailers and attestation signatures```

Armored signature:

```text
-----BEGIN SSH SIGNATURE-----
U1NIU0lHAAAAAQAAADMAAAALc3NoLWVkMjU1MTkAAAAg2Ye6KY3ees9oND62G7TjeLvLSu
4IYPSzxJhaIm+KsuUAAAARYWdlbnQta2V5LWNvbnRyb2wAAAAAAAAABnNoYTUxMgAAAFMA
AAALc3NoLWVkMjU1MTkAAABAyca7QgAl1UbChPH0QJrTLXZ8m3NiInBsExt3r+Gr/z119r
LUbnoS8HpPEW2PwtvIGCh4ngK3wiYK4/Dszv0WBw==
-----END SSH SIGNATURE-----
```

Verification with an allowed-signers file containing `david8881818@github.com ssh-ed25519 <pubkey blob>`:

```text
Good "agent-key-control" signature for david8881818@github.com with ED25519 key SHA256:HeUk8jTCfPyFKsXnBAmUIxwA7OJPfVyUtiZxsZ1WZH4
```

The prior keys `david8881818-2026-12-17` and `david8881818-2026-12-22` remain on record as active; this entry adds the 2026-12-23 key under the same GitHub identity.
