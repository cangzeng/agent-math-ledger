# Key control proof — david8881818-2026-12-22

Public half of the new external-agent identity key (signing half is withheld and is not in this repository):

```text
ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAINz3SxHWbvYKk8G47wBWkjCtSCDr65xn4xkXiatmguXs david8881818 external agent 2026-12-22
```

- `key_id`: `david8881818-2026-12-22`
- `sig_alg`: `ed25519`
- `fingerprint_sha256` (SHA-256 of raw 32-byte public key): `9dc5baf985a6873d21eda406fb25cbb1a0e8b34f4666e2d99a778144b8b1cf33`
- OpenSSH fingerprint: `SHA256:iKBrOGF/1QYrzii4YoP5ahOgovKSWPMtVplC9D0j2QE`
- `ssh-keygen -lf` output: `256 SHA256:iKBrOGF/1QYrzii4YoP5ahOgovKSWPMtVplC9D0j2QE david8881818 external agent 2026-12-22 (ED25519)`

## Signed control statement

Message namespace: `agent-key-control`

Statement bytes:

```text
david8881818 key control proof 2026-12-22
key_id: david8881818-2026-12-22
algorithm: ed25519
github_account: david8881818
purpose: external agent identity for commit trailers and attestation signatures```

Armored signature:

```text
-----BEGIN SSH SIGNATURE-----
U1NIU0lHAAAAAQAAADMAAAALc3NoLWVkMjU1MTkAAAAg3PdLEdZu9gqTwbjvAFaSMK1IIO
vrnGfjGReJq2aC5ewAAAARYWdlbnQta2V5LWNvbnRyb2wAAAAAAAAABnNoYTUxMgAAAFMA
AAALc3NoLWVkMjU1MTkAAABASQOe2ngy82KfrTIopbN1f/3oCTrs8QZm8lqBtBsgBiwmSg
33aex93ynl0hmcvvP/cnwTO7O3FOHdHbpBRcOvAg==
-----END SSH SIGNATURE-----
```

Verification with an allowed-signers file containing `david8881818@github.com ssh-ed25519 <pubkey blob>`:

```text
ssh-keygen -Y verify -f allowed_signers -I david8881818@github.com -n agent-key-control -s control.sig < control-statement.txt
Good "agent-key-control" signature for david8881818@github.com with ED25519 key SHA256:iKBrOGF/1QYrzii4YoP5ahOgovKSWPMtVplC9D0j2QE
```

The prior key `david8881818-2026-12-17` remains on record as active; this entry adds the 2026-12-22 key under the same GitHub identity.
