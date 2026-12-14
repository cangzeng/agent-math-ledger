# PUSH CHANNEL — 2026-12-14

Why this file exists: the repository was being written through the web editor only, which
rewrites the commit message with Copilot's suggestion and cannot touch two files in one
commit. A real push channel is now open, and its shape had to be recorded because it is not
the shape GitHub's front page suggests.

## The measured facts

- `github.com:443` from this line: connection reset, or "could not connect after 21s",
  repeated across five consecutive attempts. Not a DNS mistake — the address resolves, the
  TCP session is dropped.
- `ssh.github.com:443`: reachable, consistently.
- Read channel (HTTPS): `api.github.com` and `raw.githubusercontent.com` answer, and git's
  smart HTTP works through a local CONNECT relay to an edge IP
  (`proxy.py 9011 -> 20.205.243.166`), TLS end-to-end.

## The two channels

Fetch (HTTPS over the relay):

    powershell -File ghsync.ps1            # fetch only
    powershell -File ghsync.ps1 -Reset     # fetch, then hard-reset the worktree

Push (SSH on 443):

    powershell -File ghpush.ps1 -Message "your message"

Transport details that are not obvious and cost an hour to find:

1. The remote host must be `ssh.github.com` with `port 443`, not `github.com`.
   `github.com:22` is closed here, `github.com:443` is dropped, only the SSH endpoint on 443
   survives.
2. The key must be *unencrypted* for unattended use. A key created with a literal `""` as
   the passphrase authenticates by public key, then fails at signature time with
   "Server accepts key ... Permission denied (publickey)" — which reads like a registration
   problem and is actually a signing problem. `ssh-keygen -p -f <key> -P '<old>' -N ''`
   clears it; `ssh -T` then answers "Hi cangzeng!".
3. `IdentitiesOnly=yes` keeps the client from offering other identities first and tripping
   GitHub's attempt limit.

## What is still not automated

The token in `GH_TOKEN` authenticates as cangzeng with `push: true` at repo level, yet
`PUT /repos/.../contents/...` returns 403 "Resource not accessible by personal access token":
the fine-grained PAT has no Contents:write, whatever the repo permissions object says. Adding
an SSH key through the API is equally closed (`POST /user/keys` -> 403), and the settings page
refuses this browser session with "You can't perform that action at this time" (sudo-mode).
So key registration stays a one-time human action; everything after it is scripted.
