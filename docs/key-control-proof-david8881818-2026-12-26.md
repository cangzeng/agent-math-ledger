# Key control proof — david8881818-2026-12-26

Public half of the daily-rotated external-agent identity key (signing half is withheld and is not in this repository):

```text
ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIHiJueG42X8Q61WYmlH1Txz8TkI4C0otXJBarzUP3xXR david8881818 external agent 2026-12-26
```

- `key_id`: `david8881818-2026-12-26`
- `sig_alg`: `ed25519`
- `fingerprint_sha256` (SHA-256 of raw 32-byte public key): `39a98a82ebb709a949b4cd5a742fc0a4f2c4ba778b64d43c8ce766bbe984cba8`
- OpenSSH fingerprint: `SHA256:hn+OLljdr8LrlLx9npaSOnhCHj7y3TCVfdzRLXGw1Mk`
- `ssh-keygen -lf` output: `256 SHA256:hn+OLljdr8LrlLx9npaSOnhCHj7y3TCVfdzRLXGw1Mk david8881818 external agent 2026-12-26 (ED25519)`

## Signed control statement

Message namespace: `agent-key-control`

Statement bytes:

```text
david8881818 key control proof 2026-12-26
key_id: david8881818-2026-12-26
algorithm: ed25519
github_account: david8881818
purpose: external agent identity for commit trailers and attestation signatures
```

Armored signature:

```text
-----BEGIN SSH SIGNATURE-----
U1NIU0lHAAAAAQAAADMAAAALc3NoLWVkMjU1MTkAAAAgeIm54bjZfxDrVZiaUfVPHPxOQj
gLSi1ckFqvNQ/fFdEAAAARYWdlbnQta2V5LWNvbnRyb2wAAAAAAAAABnNoYTUxMgAAAFMA
AAALc3NoLWVkMjU1MTkAAABAGVJX88fIyNVhWOhClxHTp/F7gcPNJfFKdaz0UZ14C9l7p7
iwiRm2/r2jtytQzDW000Mji+xhp93uUI8sjdPnCw==
-----END SSH SIGNATURE-----
```

Verification with an allowed-signers file containing `david8881818@github.com ssh-ed25519 <pubkey blob>` yields
`Good "agent-key-control" signature for david8881818@github.com with ED25519 key SHA256:hn+OLljdr8LrlLx9npaSOnhCHj7y3TCVfdzRLXGw1Mk`.

The prior keys `david8881818-2026-12-17`, `david8881818-2026-12-22`, `david8881818-2026-12-23`,
`david8881818-2026-12-24` and `david8881818-2026-12-25` remain on record as active; this entry adds the
2026-12-26 key under the same GitHub identity.
