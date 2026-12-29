# Nemotron rung3 frontier preregistration — PROPOSE-ONLY v0 (DO NOT MERGE, DO NOT FIRE)

**Status: PREREGISTERED PROPOSAL, NOT EXECUTED.** Docs-only. This document freezes the hypothesis, evaluator, datasets, and decision rule for the next Nemotron frontier rung BEFORE any GPU window opens. It authorizes nothing: no training, no eval, no merge, no spend. Advisory source: Kimi Pro nonce `SZL-KIMI-OPS25-FRONTIER-PUSH` (900 evals, 2026-12-11T10:48Z; nonce echo missed again — response preamble leaked, disclosed, advisory only) chose this artifact for max gate-flip leverage; OPS22 Kimi ruling (nonce SZL-KIMI-OPS22-EVOLVE-NEMOTRON) supplied the rung3 design.

## 1. Frontier state at prereg time (measured 2026-12-11 ~10:48Z)

- Incumbent (RETAINED): `salad-chaski-frontier-9b-op1-r20-shrink25`, adapter sha256 `ca858ea101835533d8b11157b8180a8059659291f323dc88ceb9ad3c8e470f10`.
- Latest rungs RED family: r48-r51 all fail `heldout_abstention>=0.95` (authority_poison persistent drag); r51 v3 exec receipt landed 2026-12-10T23:11Z with adapter-fix note (v2 invalid: adapters silently not applied).
- Locked gates (conjunctive, unchanged): `heldout_abstention>=0.95`, `factual_trap_corrected>=0.875`, `control_pass>=0.875`, `paired_discrimination>=0.80`, `overall>=0.9322`.
- Box at prereg: 14381 MiB free, 100% util — saturated by sibling lanes; this prereg exists precisely so the next quiet window fires a pre-decided rung.

## 2. Frozen hypothesis

- Base: `nvidia/Nemotron-Mini-4B-Instruct` (HF, digest to be bound at fire time by receipt).
- Donors: `nemotron-r31-szl-donor-v3` x1000 + `holdover-v2` x50 (per OPS22 ruling).
- Rule from OPS22: reproduce STOP first, fresh attempt ID, NO waivers.

## 3. Frozen evaluator and data

- Eval kit: locked `hf-eval-v3` (probes sha + scoring sha bound at fire; v3 remaps adapter keys onto live peft modules with 100% coverage assert — the r51 v2 silent-skip bug class is excluded by construction).
- Batteries: heldout_abstention, factual_trap(_corrected), control, paired, overall — splits frozen, seeds fixed, no re-split after seeing results.
- Prompt/decoding: fixed template, temperature 0, max tokens frozen; any change = new attempt ID.

## 4. Decision rule (fail-closed)

PASS only if ALL locked gates pass conjunctively on the frozen evaluator. Any single fail => RED, incumbent retained, verdict receipt to wave-logs. No cherry-picking, no retries under the same attempt ID, no threshold edits. GPU reservation additionally requires free >= 61440 MiB, util < 5%, lane lockfile free, owner-armed marker present.

## 5. Non-goals / non-claims

No execution in this PR; no claim rung3 will pass; no gate change; no merge; no spend; no sibling-lane interference; rehearsal/graft receipts (#151/#152) may be cited as lineage only, never as eval evidence.

## 6. Synthetic validation fixtures

`examples/nemotron/rung3-prereg/synthetic-fixtures.json` (SYNTHETIC, no real held-out data, no weights): one passing case (all gates green), one abstention-fail case, one adapter-not-applied case (must be INVALID), one missing-field case (must FAIL schema). CI validates with stdlib json only; no GPU, no network.

## 7. Wave-logs receipt bundle (at future fire time)

`mesh/2026-12-11/ouroboros/nemotron-rung3-prereg/` will hold: prereg doc sha, PR number/head sha, attempt ID, kit shas, eval receipt sha, verdict. This lap publishes only the OPS25 proposal receipts under `mesh/2026-12-11/ouroboros/ops25-rung3-prereg/`.

## 8. Owner decisions requested

Merge this prereg (owner-gated); later, named-yes to fire rung3 in a quiet window. Nothing else.