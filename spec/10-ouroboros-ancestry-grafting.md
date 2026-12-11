# 10 — Ouroboros Ancestry Grafting (PROPOSE-ONLY spec v0, DO NOT MERGE)

**Status: PROPOSED, NOT EXECUTED.** Docs-only. No training, no fire, no merge, no spend, no registry mutation. Advisory source: Kimi Pro nonce `SZL-KIMI-OPS24-DREAM-CTO-2ND` (echo EXACT, 845 evals, 2026-12-11T01:23Z). Kimi is advisory only and gates nothing. Builds on `szl-holdings/szl-mesh#151` (`szl.dojo.rehearsal/v0` counterfactual rehearsal receipts, OPS23).

## 1. Scope and terms

Ancestor pool: recorded dojo snapshots `r30b..r53` (and future rungs), each identified by immutable sha256. Incumbent: `salad-chaski-frontier-9b-op1-r20-shrink25` sha256 `ca858ea1...` — comparison reference only, never modified. A **graft** fuses one ordered ancestor pair into a small adapter via a deterministic fusion recipe, then (in a future authorized phase) distills the fused behavior into a base. This spec covers only the *plan + proof-carrying receipt* artifacts.

## 2. Graft plan schema — `szl.ouroboros.graft.v0` (see `spec/schemas/szl.ouroboros.graft.v0.json`)

`graft_id`, ordered `parents[2]` with sha256 each, `tensor_coverage` (fraction + map), `adapter_provenance` (recipe sha256, tool version), `normalization`, deterministic `seed`, `evaluator_image` sha256.

## 3. Receipt references

Every graft candidate MUST bind immutable `szl.dojo.rehearsal/v0` receipt IDs (`spec/schemas/szl.dojo.rehearsal.v0.refs.json`). No unlogged ancestor promotion: an ancestor enters the pool only with a wave-logs receipt sha256.

## 4. Proof-carrying result

Hashes for parents, adapters, recipe, environment, dataset, eval output; counterfactual baseline + deltas vs incumbent; signer; UTC timestamp. Receipt sha256 must match wave-logs EXACT before citation (IRON RULE).

## 5. Fail-closed gate matrix

Reject or `inconclusive` (never infer success) on: unknown/missing ancestor; parent cycle or duplicate ancestry; digest/signature mismatch; incomplete tensor coverage; mixed eval versions; missing held-out or incumbent comparison; regression beyond declared thresholds; rehearsal timeout/failure; Blackwell free < 61440 MiB at reservation; nonzero utilization at reservation; ANY human/merge/spend action without owner approval.

## 6. Non-goals

No training/firing; no merge or LIP-registry mutation; no claim that descent improves quality; no cryptography beyond digest/signature verification; no non-memorization claims (that is play B, separate spec); no live serving or KV sync (play C); no gate changes.

## 7. Synthetic example requirements

Two tiny unrelated fake ancestors (clearly marked SYNTHETIC, no weights/secrets/canaries) plus incumbent `ca858ea1` as comparison reference only; deterministic adapters; one deliberately corrupted digest case; one parent-cycle case; passing and regressing counterfactual receipts. Fixtures must validate in CI with stdlib only — no GPU, no network.

## 8. Relationship to #151

`szl.dojo.rehearsal/v0` receipts are the evidence layer: graft candidates consume them as counterfactual baselines. Neither schema may cite the other without hash binding.

## 9. Owner decisions requested (not granted by this doc)

Merge of this spec; any future graft training fire (owner named-yes + gates); LIP registry entry for `szl.ouroboros.graft.v0`.
