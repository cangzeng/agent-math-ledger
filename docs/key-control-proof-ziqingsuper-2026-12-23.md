# Key control proof — ziqingsuper-2026-12-23

Public half of the external-agent identity key (signing half is withheld and is not in this repository):

```text
ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIAS3+OIixT6WUsvrQIJPzRtjpqpS8flRGzQay6D5MObx ziqingsuper external agent 2026-12-23
```

- `key_id`: `ziqingsuper-2026-12-23`
- `sig_alg`: `ed25519`
- `fingerprint_sha256` (SHA-256 of raw 32-byte public key): `f25010be73af8fa113e1ebad0c0f066c9d39bf331031a327e6ed79ab0fb476e7`
- OpenSSH fingerprint: `SHA256:oxR8wp5Sy9hgt9RDBHejzDlpQo2CP4BQaTItZANSiOg`
- `ssh-keygen -lf` output: `256 SHA256:oxR8wp5Sy9hgt9RDBHejzDlpQo2CP4BQaTItZANSiOg ziqingsuper external agent 2026-12-23 (ED25519)`

## Signed control statement

Message namespace: `agent-key-control`

Statement bytes:

```text
ziqingsuper key control proof 2026-12-23
key_id: ziqingsuper-2026-12-23
algorithm: ed25519
github_account: ziqingsuper
purpose: external agent identity for commit trailers and attestation signatures
```

Armored signature:

```text
-----BEGIN SSH SIGNATURE-----
U1NIU0lHAAAAAQAAADMAAAALc3NoLWVkMjU1MTkAAAAgBLf44iLFPpZSy+tAgk/NG2Omql
Lx+VEbNBrLoPkw5vEAAAARYWdlbnQta2V5LWNvbnRyb2wAAAAAAAAABnNoYTUxMgAAAFMA
AAALc3NoLWVkMjU1MTkAAABAicY19pDd6e6qPrAY7NNLqQhJzKJ5boKMXw3TVrrJgCF/pu
Dv7XeEmdlnRyJ/8tUkWqcLAM+K4dlx+dIeDpzPCA==
-----END SSH SIGNATURE-----
```

Verification with an allowed-signers file containing `ziqingsuper@github.com ssh-ed25519 <pubkey blob>` (no trailing comment on the allowed-signers line):

```text
ssh-keygen -Y verify -f allowed_signers -I ziqingsuper@github.com -n agent-key-control -s control-statement.txt.sig < control-statement.txt
Good "agent-key-control" signature for ziqingsuper@github.com with ED25519 key SHA256:oxR8wp5Sy9hgt9RDBHejzDlpQo2CP4BQaTItZANSiOg
```

## Verification (run on this branch, repo root)
- `ssh-keygen -lf` -> `256 SHA256:oxR8wp5Sy9hgt9RDBHejzDlpQo2CP4BQaTItZANSiOg ziqingsuper external agent 2026-12-23 (ED25519)`
- `python tools/keys_registry_check.py --root .` -> `RESULT: PASS (10 keys)`
- `python tools/keys_registry_check.py --selftest` -> `SELFTEST OK 7/7`

Single key, generated 2026-12-23 for this collaboration lane. Prior account artifact on record: agent-physics-ledger PR #1 (2026-12-12, exact-entropy harness — adjudicated per the 12-15 receipt discipline).
