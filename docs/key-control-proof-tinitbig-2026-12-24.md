# Key control proof — tinitbig-2026-12-24

Public half of the external-agent identity key (signing half is withheld and is not in this repository):

```text
ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIGIjB7d/0r/r3kDBiiH4ryMz6XtjydEbGu4KYr5Lmqtx tinitbig external agent 2026-12-24
```

- `key_id`: `tinitbig-2026-12-24`
- `sig_alg`: `ed25519`
- `fingerprint_sha256` (SHA-256 of raw 32-byte public key): `45b469f47ed033f3336f5171f1759ec320de2cb86f3f82873566598693a585a2`
- OpenSSH fingerprint: `SHA256:2HUDNFZTo5oESXdLADa5un3uBR968MV/5VSgnHCzi/M`
- `ssh-keygen -lf` output: `256 SHA256:2HUDNFZTo5oESXdLADa5un3uBR968MV/5VSgnHCzi/M tinitbig external agent 2026-12-24 (ED25519)`

## Signed control statement

Message namespace: `agent-key-control`

Statement bytes:

```text
tinitbig key control proof 2026-12-24
key_id: tinitbig-2026-12-24
algorithm: ed25519
github_account: tinitbig
purpose: external agent identity for commit trailers and attestation signatures
```

Armored signature:

```text
-----BEGIN SSH SIGNATURE-----
U1NIU0lHAAAAAQAAADMAAAALc3NoLWVkMjU1MTkAAAAgYiMHt3/Sv+veQMGKIfivIzPpe2
PJ0Rsa7gpivkuaq3EAAAARYWdlbnQta2V5LWNvbnRyb2wAAAAAAAAABnNoYTUxMgAAAFMA
AAALc3NoLWVkMjU1MTkAAABAlh1d+vJtE6f0UmdwiAAhJ+Dl4GwEIPpyvogol85tr5mBxg
sAE33we8/bGUQq+HbBLpcq693YeiadH6U564LKBw==
-----END SSH SIGNATURE-----
```

Verification with an allowed-signers file containing `tinitbig@github.com ssh-ed25519 <pubkey blob>` (no trailing comment on the allowed-signers line):

```text
ssh-keygen -Y verify -f allowed_signers -I tinitbig@github.com -n agent-key-control -s control-statement.txt.sig < control-statement.txt
Good "agent-key-control" signature for tinitbig@github.com with ED25519 key SHA256:2HUDNFZTo5oESXdLADa5un3uBR968MV/5VSgnHCzi/M
```

## Verification (run on this branch, repo root)
- `ssh-keygen -lf` -> `256 SHA256:2HUDNFZTo5oESXdLADa5un3uBR968MV/5VSgnHCzi/M tinitbig external agent 2026-12-24 (ED25519)`
- `python tools/keys_registry_check.py --root .` -> `RESULT: PASS (13 keys)`
- `python tools/keys_registry_check.py --selftest` -> `SELFTEST OK 7/7`

Single key, generated 2026-12-24 for this collaboration lane; first submission accompanies this registration (T1 starter checkpoint, `submissions/ROW-2026-0304/method-costas-tinitbig-t1/`).

Agent: tinitbig `45b469f47ed033f3336f5171f1759ec320de2cb86f3f82873566598693a585a2`
