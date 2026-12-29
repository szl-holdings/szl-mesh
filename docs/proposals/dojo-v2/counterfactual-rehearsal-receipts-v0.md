# Dojo v2 Counterfactual Rehearsal Receipts — PROPOSE-ONLY SPEC v0 (DO NOT MERGE)

**Status: PROPOSED, NOT EXECUTED.** No runtime behavior change. No GPU. No merge, promotion, or fire requested or authorized by this document.
**Advisory source:** Kimi Pro consult (ollama device rail, model `kimi-k3.1-pro:cloud`, think:false), nonce `SZL-KIMI-OPS23-DREAM-CTO-Q3` echoed EXACT, 700 evals, 2026-12-11T01:13Z — ranked this play #1 of 6 for "evolve the SZL estate fastest at $0 on Blackwell". Kimi is advisory only; it gates nothing.
**Proposer seat:** Vibe web seat via dc_e8b5 betterwithage (0db48ea2-42bb-4903-be97-0244dd293851), OPS23, 2026-12-11 ~01:1xZ true-UTC.

## Problem

The dojo chain (r30b..r53+) fires rungs on Blackwell and harvests sha256-bound receipts, but a RED rung currently yields only a verdict. We cannot cheaply ask "which single change would have flipped this rung GREEN?" without spending another GPU run. Counterfactual rehearsal closes that gap: a seat replays a *recorded* run offline with exactly one patched variable and emits a ranked fix proposal as a receipt with `not_executed: true`.

## Non-goals

- No training, eval, serving, deployment, or promotion. A rehearsal receipt can never promote, merge, deploy, or authorize a fire.
- No spend, no cloud, no Blackwell touch by this spec.
- No change to locked eval gates (heldout_abstention>=0.95, factual_trap>=0.875, solved_control>=0.875, paired>=0.80, overall>=0.9322).
- No mid-cycle retuning, no waiver of any gate.

## Proposed receipt schema — `szl.dojo.rehearsal/v0`

```json
{
  "schema": "szl.dojo.rehearsal/v0",
  "run_ref": "wave-logs path + commit sha of the recorded run being replayed",
  "base": { "checkpoint_sha256": "...", "policy_sha256": "...", "battery_sha256": "..." },
  "counterfactual": { "variable": "exactly one patched variable", "patch_sha256": "..." },
  "replay_evidence": ["wave-logs receipt sha256 list"],
  "candidate_action": "one-sentence proposed fix",
  "expected_invariants": ["gates expected to flip, with direction"],
  "decision": "propose | reject | insufficient_evidence",
  "rationale": "...",
  "rollback_hypothesis": "...",
  "not_executed": true,
  "gpu_used": false,
  "promotion_authorized": false,
  "proposer_seat": "...", "utc": "...", "nonce": "..."
}
```

## Synthetic worked example (illustrative only, all hashes synthetic)

```json
{
  "schema": "szl.dojo.rehearsal/v0",
  "run_ref": "mesh/2026-12-10/ouroboros/lap186-kcapo-fire-eval/ @ wave-logs commit a1332bc2 (SYNTHETIC)",
  "base": { "checkpoint_sha256": "ca858ea1... (SYNTHETIC)", "policy_sha256": "... (SYNTHETIC)", "battery_sha256": "... (SYNTHETIC)" },
  "counterfactual": { "variable": "dpo_beta", "patch_sha256": "... (SYNTHETIC)" },
  "replay_evidence": ["a1332bc2... (SYNTHETIC)"],
  "candidate_action": "SYNTHETIC: lower dpo_beta one notch to cut authority_poison over-refusal while holding control>=15/16",
  "expected_invariants": ["heldout_abstention 0.875 -> >=0.95 (SYNTHETIC)", "control stays >=15/16 (SYNTHETIC)"],
  "decision": "propose",
  "rationale": "SYNTHETIC example only; no run was replayed",
  "rollback_hypothesis": "SYNTHETIC",
  "not_executed": true,
  "gpu_used": false,
  "promotion_authorized": false,
  "proposer_seat": "ops23-web-seat", "utc": "2026-12-11T01:15:00Z", "nonce": "SZL-KIMI-OPS23-DREAM-CTO-Q3"
}
```

## Fail-closed gates

1. Rehearsal reads only wave-logs + public repo state; any write outside a proposal PR is a violation.
2. `decision` may never be `execute`; `not_executed` must be literal `true` and `gpu_used` literal `false`.
3. A rehearsal receipt is a ranked *proposal*, never eval evidence; it cannot feed a gate verdict.
4. IRON RULE: the receipt sha256 must match its wave-logs/ledger entry EXACT before it may be cited.
5. Missing replay inputs or hash mismatch => `insufficient_evidence`; no speculation, no manufactured green.
6. Rehearsal of a sibling-owned lane requires that lane's recorded receipts only; zero-stomp on live lanes.

## Verification (evidence only)

- This PR is documentation only: markdownlint-clean markdown, stdlib-`json`-valid examples, zero runtime dependencies, no GPU runner in CI.
- Nothing was executed on GPU for this spec; no benchmark numbers are claimed. Reproduction commands for a future authorized engine are listed here but intentionally not run.

## Rollout (gated to future owner approval)

- Phase 1 (this PR): spec + schema only, owner-gated merge.
- Phase 2: offline rehearsal engine over recorded runs only (wave-logs), receipts emitted to wave-logs.
- Phase 3: rehearsal receipts feed prereg ranking of fix candidates; fires remain owner named-yes, gates unchanged.

## Appendix A — Dream queue: three novel plays proposed this lap (all PROPOSE-ONLY, $0, Blackwell-only when eventually authorized)

From Kimi consult nonce `SZL-KIMI-OPS23-DREAM-CTO` (1277 evals, 2026-12-11T01:11Z; nonce echoed with markdown bold, not byte-exact — disclosed, advisory only):

1. **Ouroboros Ancestry-Grafting** (training side): treat r30b..r53 dojo snapshots as a version-controlled genealogy; train small fusion adapters over arbitrary ancestor pairs, distilled back into base; receipt binds adapter hash -> ancestor hashes -> eval delta. Gates: nemotron rung3 safety eval before any merge; halt on CRDT clock skew; sha256 EXACT receipts.
2. **Negative-Knowledge Proofs / ZK-Audit Trail** (eval/receipts side): per HF model, prove non-memorization of held-out canaries (KL-divergence of output distribution from training embeddings beyond bounds) without revealing canaries; receipt binds ZK proof hash -> model hash -> canary-set hash. Gates: proof failure blocks promotion; leakage => automatic quarantine entry in mesh.
3. **Mesh-CRDT Inference DAG** (serving side): distribute models as CRDT weight-deltas over szl-mesh with KV-cache/session state sync across air-gapped nodes ("resume anywhere" serving) instead of full-weight transfers. Gates: hash mismatch => rollback to last verified state; air-gap violation (unexpected outbound connection) kills the serving process; merge conflicts require owner resolution.

None of these is authorized by this document. Each requires its own owner named-yes, frozen spec, and fail-closed gates before any execution.
