# GPU fire approval (owner-signed, agent-unwritable)

`gpu_gate.check_gpu_gate` no longer trusts `owner_armed.marker` (or any other file an
agent can write). Arming needs two files in the state dir:

- `owner_approval.json` - the approval record
- `owner_approval.json.sig` - an OpenSSH signature over those exact bytes

Record (UTC timestamps ending in Z, lifetime at most 24h):

```json
{"schema": "szl.gpu-fire-approval.v1", "scope": "gpu-fire", "approver": "stephen",
 "issued_at": "2026-12-15T12:00:00Z", "expires_at": "2026-12-15T18:00:00Z",
 "note": "optional free text"}
```

Verification uses `ssh-keygen -Y verify` against `approval/allowed_signers` in this
repository (namespace `szl-gpu-fire@szl-holdings`). The file ships with no keys, so the gate
stays closed until the owner commits a public key through a reviewed PR.

## Owner steps (the private key never leaves the owner's machine; agents never hold it)

```bash
ssh-keygen -t ed25519 -f ~/.ssh/szl_gpu_approver          # once; commit only the .pub line
# allowed_signers line: stephen namespaces="szl-gpu-fire@szl-holdings" ssh-ed25519 AAAA...
ssh-keygen -Y sign -f ~/.ssh/szl_gpu_approver -n szl-gpu-fire@szl-holdings owner_approval.json
# produces owner_approval.json.sig; copy both files into the state dir
```

Limits: a valid record can be copied by an agent until it expires (24h cap), so keep the
lifetime short. The trust anchor is the reviewed `allowed_signers` on protected main; it is
read from the checkout, never from the state dir or an environment variable.
