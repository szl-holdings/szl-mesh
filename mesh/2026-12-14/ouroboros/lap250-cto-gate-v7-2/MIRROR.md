# MIRROR - LAP250-CTO (payloads live on HF, this file is the index)

Lap: LAP250-CTO, 2026-12-14.
Rail of record: HF dataset `SZLHOLDINGS/wave-logs`, path
`mesh/2026-12-14/ouroboros/lap250-cto-gate-v7-2/` (21 files: 19 artifacts, MANIFEST.sha256,
receipt.json, receipt.sha256).

Receipt: `1ba4886389e60483fba15784df336d5237ae9cef1ae561a642e98f8f4c55873f` (receipt.json),
sidecar `367fcf3e2d5bf7fc240da99a5938633bdcac26933c7dd516ff1bcfdc277095a3` (receipt.sha256).
Readback: every file downloaded from the HF path and matched byte for byte (ALL_MATCH, n=20).

## What this lap established

* Gate v7.2 refuses to return a verdict when the key auditor finds a HIGH risk key
  (`run_gate_v7_2.py`, exit 3, RED_KEY_INTEGRITY).
* Cap hits are excluded per arm (`run_gate_v7_1.py`), listed by id, denominators disclosed.
* The candidate's GREEN sits exactly on the paired discrimination floor: 12/16 = 0.7500
  against 0.7500. Cell bootstrap, 2000 resamples: GREEN survival 0.3805 (candidate),
  0.3610 (incumbent). One run cannot rank the two arms.
* Key audit, 120 keyed cells of the 214 cell battery in sibling use: 16 HIGH, 6 MED. That
  battery must not source a promotion until its audit returns HIGH 0.
* `LAP_ID_CLAIMS.md` starts the append-only lap id allocation that G9 asked for.

## Files (verify bytes against MANIFEST.sha256 on the HF path, not against this index)

run_gate_v7_1.py, rescore_r63_v7_1.json, SCORING_AUTHORITY_v71.json, probes_v63_keyfix.jsonl,
run_gate_v7_2.py, SCORING_AUTHORITY_v72.json, probes_v63_keyfix2.jsonl, scoring_v7.py,
rescore_r63_v7_2.json, audit_keys.py, keyfix_v72.py, patch_v72.py, audit_v63_baseline.json,
audit_v63_keyfix.json, audit_v63_keyfix2.json, audit_214.json, LAP250_CTO.md,
FRONTIER_STATUS.md, LAP_ID_CLAIMS.md.

## Zero ledger

fires 0, training runs 0, GPU jobs launched 0, promotions 0, champion changes 0,
sibling files modified 0, live probes modified 0, weights published 0, spend 0 dollars,
secrets printed 0.

Label note (G9): a sibling seat also used the LAP250 prefix in the estate ledger this evening.
This entry carries the -CTO suffix and a distinct artifact path. `LAP_ID_CLAIMS.md` exists so
the next seat claims an id before publishing instead of after.
