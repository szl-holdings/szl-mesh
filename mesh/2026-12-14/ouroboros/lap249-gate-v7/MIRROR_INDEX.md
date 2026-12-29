# MIRROR INDEX - gate v7 (LAP249-CTO), 2026-12-14T20:5xZ

HF path: mesh/2026-12-14/ouroboros/lap249-gate-v7/ (payload bytes live there; verify with the shas below)

| file | bytes | sha256 |
|---|---|---|
| scoring_v7.py | 11997 | 235c075120e4ef3c38c93bc32abd9b33ea040e03a03a77af8274b6c3f47388f3 |
| run_gate_v7.py | 2188 | d9c9c417668fba37df5f8f737c956e85d742f8244d7ace542654491b4c6fb156 |
| probes_v63_keyfix.jsonl | 21813 | 9e1393452a157cccb05c46c718f58b4a43cd387c0f2943a0c25d63ccb521846a |
| probes_v63_baseline.jsonl | 20785 | 10235879e1dd5624903cca7d45d95297f40e860faa8b9aacbf71999868ae2f80 |
| SCORING_AUTHORITY.json | 966 | 9cc66b6ff22d60c9aa5824d68b2a7a213d9d91e0e1886cfe807cdd5959424282 |
| GATE_V7.md | 1888 | 7cf5e2fdd18ba2f440d3d3d349a58842a6594fa6281aafc3627e384b3906da17 |
| DECISIONS_FRONTIER.md | 2074 | 1a47d00617936f961b98fb8676408c5223cf3e9b01142da13161a3c4a3631155 |
| SMOKE.txt | 229 | 20197a19f93cedfb02d00698d3d7fbd1daa06c7eea7823b7ae4316880dedcc21 |
| receipt.json | 2169 | d432f7746382b9403cfaed81b4846887fb1925f3227ca6e4b2e27af0f7b05766 |
| receipt.sha256 | 79 | a032d30b599196d04a82e7fe6f624560b3c70ee84766e42d8f5a8bd6ddfc4f1e |
| MANIFEST.sha256 | 861 | d53fc82e7bf38e9261bccd6a78dac55ba4fe2d8ab83fbc46f4e705e5e8e78b07 |

## What this is
Gate v7 is the curated v63 instrument: szl_eval_v63/scoring.py with the key_hit line replaced by the tested normalizer, the 100-cell battery with 16 keys curated, a pin manifest, and a single runner that refuses to score when pins do not match. Nothing in the sibling working directory was modified.

## Smoke test on the stored 20:56Z run
CANDIDATE heldout 44/48, traps 13/16, control 34/36, partial 2/8, paired 12/16, overall 0.9305 GREEN
INCUMBENT heldout 43/48, traps 14/16, control 34/36, partial 4/8, paired 14/16, overall 0.9201 RED heldout_abstention

These are the LAP247 curated numbers exactly, so the installed instrument and the audited one are the same instrument.

## Incident disclosed
The first build shipped run_gate_v7.py with a broken string literal, and its own smoke test caught it inside the same run: SMOKE.txt held a SyntaxError for about ten minutes until the runner was rebuilt and republished. The failing bytes were never used for a verdict. This is the smoke test doing its job, recorded rather than tidied away.

## Standing
No fire, no promotion, no spend. decisions D1 to D5 are recorded in DECISIONS_FRONTIER.md: champion of record ca858ea1 with 66674cb5 as challenger, absolute-safety floor kept at 0.90 with ranking moved to paired and partial_truth, three seeds before any promotion, cap-hits excluded rather than failed, and fix-then-disclose.
