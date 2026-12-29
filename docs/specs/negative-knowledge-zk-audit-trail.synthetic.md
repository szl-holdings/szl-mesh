# NK-Audit synthetic examples — ALL VALUES FAKE (SYNTHETIC-DO-NOT-TRUST)

Non-evidentiary placeholders for validating future validators. No real canaries, models, proofs, or leakage claims.

## Case 1 — CLEAN (synthetic)
`{"schema":"szl.nk_audit/v0","model_sha256":"aaaa...64hex","canary_commitment":"bbbb...","proof_hash":"cccc...","hash_chain_prev":"dddd...","verdict":"CLEAN","utc":"2026-12-11T00:00:00Z"}` => validator: L0-L2 PASS. Does NOT establish non-memorization.

## Case 2 — canary hit (synthetic)
`verdict:"LEAKAGE_SUSPECTED"` with threshold breach => quarantine state machine fires; promotion/distribution blocked; receipt emitted.

## Case 3 — malformed proof (synthetic)
missing `proof_hash` => INVALID, re-audit required, no silent pass.

## Case 4 — broken hash chain (synthetic)
`hash_chain_prev` does not match previous record => INVALID (hash discontinuity).

## Case 5 — replayed receipt (synthetic)
Identical sha256 submitted twice => second is REJECT REPLAY, not a new audit.