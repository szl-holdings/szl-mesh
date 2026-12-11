# Negative-Knowledge ZK-Audit Trail — specification (PROPOSE-ONLY, DO NOT MERGE)

**Status: PROPOSED, NOT EXECUTED.** Docs-only. No ZK implementation, no canaries touched, no model touched, no merge/fire/spend. Advisory source: Kimi Pro nonce `SZL-KIMI-OPS28-DREAM-CTO-4TH` (echo EXACT, 766 evals, 2026-12-11 ~11:38Z). Composes with #154 (rung3 prereg), #155 (audit register), #156 (conformance kit L0-L3).

## 1. Threat model and memorization definition

Goal: prove, per HF model (226 in SZLHOLDINGS), that the model does NOT memorize specific held-out canaries (e.g., PII-shaped strings in training corpora), WITHOUT revealing the canaries. "Memorization" = output distribution over canary completions diverges from the no-canary baseline beyond a preregistered statistical bound (KL-divergence over bounded inference traces).

## 2. Canary registry and held-out partition

Canary set lives in a sealed held-out store (wave-logs private branch or owner-designated store); never in public repos, PRs, or receipts. Registry binds: canary-set sha256 -> model sha256 -> audit record. Partition rules fixed at prereg; no post-hoc re-partition.

## 3. Proof-carrier schema — `szl.nk_audit/v0`

Each audit record binds: `proof` (ZK proof bytes/hash), `commitment` (canary-set commitment), `hash_chain` link to previous audit, `model_sha256`, `weights_sha256`, `verdict` in {CLEAN, LEAKAGE_SUSPECTED, INVALID}, `utc`, `auditor_seat`, `nonce`.

## 4. Audit schedule

Per-model on publish/promotion events and on a rolling schedule; results append-only to wave-logs with sha256 EXACT readback (IRON RULE).

## 5. Quarantine state machine

`CLEAN -> (canary hit >= preregistered threshold) -> LEAKAGE_SUSPECTED -> quarantine: model + descendant deltas blocked from promotion and distribution, receipt emitted, owner notified. INVALID -> no conclusions drawn, re-audit required. Never a silent pass.

## 6. Fail-closed gates (audit record is INVALID on any)

Canary exposed outside the sealed store; missing/invalid proof or unsupported proof system; hash-chain discontinuity; model/weights digest mismatch; canary hit at/above threshold; unverifiable negative result; registry count drift from 226 without signed supersession.

## 7. Conformance mapping (#156)

L0 schema-valid audit record; L1 deterministic digest/hash-chain/partition checks; L2 independent receipt replay + registry/quarantine consistency; L3 externally anchored signed end-to-end evidence. L0-L2 do NOT establish non-memorization or proof-system soundness — stated explicitly.

## 8. Synthetic examples

See `docs/specs/negative-knowledge-zk-audit-trail.synthetic.md`: clean pass, canary hit, malformed proof, broken chain, replayed receipt — all placeholder values, labeled non-evidentiary. No real canaries, no leakage claims.

## 9. Non-goals

No cryptographic/ZK implementation; no claim that a hash chain is a ZK proof; no training/inference execution; no automatic deletion or incumbent replacement (incumbent ca858ea1 unaffected); no claim of proving absence of ALL memorization; no HF/CF mutation.

## 10. Owner decisions requested

Merge this spec (owner-gated); later, named-yes for canary-store location and first audit run. Nothing else.