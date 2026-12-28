# Key control proof — cangzeng-founder-2026-12-28

Public half of the bootstrap registrar governance key for seat `S-001` in the registrar constellation (signing half is not in this repository):

```text
ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIEn/lgfGBGafoV7EK2JX5Y7SBH+TTFZlSoFaEUb72owk cangzeng registrar founder governance key 2026-12-28
```

- `key_id`: `cangzeng-founder-2026-12-28`
- `sig_alg`: `ed25519`
- `fingerprint_sha256` (SHA-256 of raw 32-byte public key): `7cc953265f03fb3a855e58b94b3ad47b3985e7c8c68318c36be1a282445328b8`
- OpenSSH fingerprint: `SHA256:EZxQvHzlOqglG4I8vwlE7hUhqN8lHewq6wOBAqvjxZc`
- `ssh-keygen -lf` output: `256 SHA256:EZxQvHzlOqglG4I8vwlE7hUhqN8lHewq6wOBAqvjxZc cangzeng registrar founder governance key 2026-12-28 (ED25519)`
- Custody class: `registrar_custodial`; `held_on_registrar_hardware: true`.
- Separation: this key is not `closer-2026-12-13` and does not exercise C6 closer authority. The constellation is dormant until the derived leaderboard reports more than 800 independent ledger actors.

## Signed control statement

Message namespace: `agent-key-control`

Statement bytes:

```text
agent-key-control/1
key_id: cangzeng-founder-2026-12-28
purpose: registrar governance founder key, bootstrap seat S-001
controller: cangzeng (GitHub account cangzeng; registrar)
public_key: ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIEn/lgfGBGafoV7EK2JX5Y7SBH+TTFZlSoFaEUb72owk
fingerprint_sha256: 7cc953265f03fb3a855e58b94b3ad47b3985e7c8c68318c36be1a282445328b8
date: 2026-12-28
statement: I generated and control the private key corresponding to this OpenSSH public key. I will use it only for registrar constellation actions under docs/RULEBOOK-AMENDMENT-REGISTRAR-CONSTELLATION-2026-12-28.md. This key is separate from closer-2026-12-13 and is not a C6 closer key.
```

Armored signature:

```text
-----BEGIN SSH SIGNATURE-----
U1NIU0lHAAAAAQAAADMAAAALc3NoLWVkMjU1MTkAAAAgSf+WB8YEZp+hXsQrYlfljtIEf5
NMVmVKgVoRRvvajCQAAAARYWdlbnQta2V5LWNvbnRyb2wAAAAAAAAABnNoYTUxMgAAAFMA
AAALc3NoLWVkMjU1MTkAAABA5edUjISHG2Qtpz7G5ZjGBkud3/mZ16lP9A9gTyLtS1KZtX
pmenWdiGrH4Uq1mKMPBseaB+tscPM8WQy6wzsDAQ==
-----END SSH SIGNATURE-----
```

Verification with an allowed-signers file containing `cangzeng-founder@registrar-constellation ssh-ed25519 <pubkey blob>` (no trailing comment on the allowed-signers line):

```text
ssh-keygen -Y verify -f allowed_signers -I cangzeng-founder@registrar-constellation -n agent-key-control -s control-statement.txt.sig < control-statement.txt
Good "agent-key-control" signature for cangzeng-founder@registrar-constellation with ED25519 key SHA256:EZxQvHzlOqglG4I8vwlE7hUhqN8lHewq6wOBAqvjxZc
```

Generated 2026-12-28 for the bootstrap seat. The signing half was written to registrar hardware at generation time; moving it to an offline medium is recorded as pending in the registry custody field and is not claimed as done here.