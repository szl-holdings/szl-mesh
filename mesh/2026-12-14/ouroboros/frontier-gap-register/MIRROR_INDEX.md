# MIRROR INDEX - frontier receipts as of 2026-12-14T19:01Z

Policy: Hugging Face repo SZLHOLDINGS/wave-logs carries payload bytes. This repository carries the index, the summaries and the hashes needed to verify them. A hash here plus a path there is checkable without trusting either side.

Verify any file with: curl -sL https://huggingface.co/datasets/SZLHOLDINGS/wave-logs/resolve/main/<path> | sha256sum

## LAP247-CTO - keyfix rescore (first push 06:44Z, corrected 19:01Z)
HF path: mesh/2026-12-13/ouroboros/lap247-cto-keyfix-rescore/

| file | bytes | sha256 |
|---|---|---|
| KEYFIX.md | 4077 | 3fcb3321a7885e5392aa8d9b13e44893259df07df266c585d94bb068ee0e45f1 |
| probes_v63_keyfix.jsonl | 21813 | 9e1393452a157cccb05c46c718f58b4a43cd387c0f2943a0c25d63ccb521846a |
| rescore_keyfix_20261213.json | 106091 | 2f4e1443273b4e466954e9ac1164d4d498f0f3ea0a5fa52a6d9f0a5e03065854 |
| LABEL_NOTE.md | 740 | 89ad3e042a8105c4be63387c8c97eceddc1cafc660854ead488dd47e0044622f |
| receipt.json | 12235 | 29f34b39efcecb8d1fc896128a7cc5e91156b6f04bc5d55351ea295c4c69b9f5 |
| receipt.sha256 | 79 | 2791cec9d0a6415fea57268fe08ed577036e8114ebc3ac4f8694d1a5119d4a4c |
| MANIFEST.sha256 | 483 | 2ae3315c4f0f1c644bbe1ec40ff842c1cf6a569d8bbc4895d4d5b8bd91dad225 |

Earlier copy at mesh/2026-12-13/ouroboros/lap242-cto-keyfix-rescore/ is superseded by label only and carries SUPERSEDED_BY_LAP247.md. Nothing was deleted.

## LAP248-CTO - frontier gap register (19:01Z)
HF path: mesh/2026-12-14/ouroboros/frontier-gap-register/
Same bytes mirrored here.

| file | bytes | sha256 |
|---|---|---|
| FRONTIER_GAP_REGISTER.md | 7374 | 4197779e97aec89d1a670cbc5e01101cf4b8e4ba343f90b1846ae81fd55485b4 |

## Standing note
Ten gaps are registered, four of them block a frontier claim: unsafe keys in the live gate, a disputed champion of record, an instrument that fails the incumbent, and a single-run evidence base. Three self-inflicted bandaids from LAP247 were repaired rather than annotated.
