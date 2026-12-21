# MIRROR: LAP256-CTO node idle probe

GitHub mirror of the LAP256-CTO receipt for the 2026-12-17 press (owner press #5).
Contents are byte-identical to what was written on 2026-12-17; nothing was rewritten on 2026-12-21.

## Canonical HF copy status, re-checked 2026-12-21T20:40Z

- Status: MIRROR_ONLY. The canonical copy in SZLHOLDINGS/wave-logs does not exist.
- Verified by listing hf://datasets/SZLHOLDINGS/wave-logs/mesh/2026-12-17/ouroboros: 25 sibling directories, none named lap256-cto-node-idle, and `stat` on the would-be NODE_IDLE_PROBE.md returns exists=false.
- Cause on 2026-12-17 was the dropped desktop rail. Cause on 2026-12-21 is different and now measured: the seat credential is an OAuth token with read scopes only (`read-mcp`, `read-repos`, ...), so a direct dataset commit answers `Forbidden: pass create_pr=1` and a create-PR commit answers `Authorization error`. The identity is `betterwithage`, admin of SZLHOLDINGS, so this is scope, not permission on the org.
- Therefore the publish must run where a write-scoped estate token lives (the device or node script that prior laps used with upload_folder). It is not blocked on the rail any more and not blocked on authority.

## Contents

- NODE_IDLE_PROBE.md, 6872 B, sha256 e182d58056a17d66faf7b420cf043c49ab9930499a2b4e3a552ccb86c0d747cc
- LAP256_RECEIPT.json, 5194 B, sha256 7bb954e908d2eba930b6ae2b3afe1fa2f3f9c4d74198deb3ca4b67f0c084dee8
- LAP256_RECEIPT.sha256, 86 B

Original mirror commit: d50e9dd931f887dad6dcec09e775df7094a8afd8.
