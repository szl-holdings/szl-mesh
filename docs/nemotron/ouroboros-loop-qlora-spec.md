# QLoRA ouroboros loop: unifying Full vs LoRA vs QLoRA into one closed training loop (LAP-108, propose-only)

Date: 2026-12-11. Status: PROPOSE-ONLY documentation. This PR changes no code, CI, config, or existing PR state.
Merges remain owner-personal (OPS17/OPS20/OPS25 precedent). Advisory consult: Kimi nonce
`SZL-KIMI-OPS29-QLORA-OUROBOROS`, echoed EXACT in `ops29_kimi.json` (wave-logs bundle
`mesh/2026-12-11/ouroboros/ops29-qlora-ouroboros/`).

## 0. Verdict: not crazy

Owner question (2026-12-11, with TheAiEdge.io diagram "LLM fine-tuning: Full vs LoRA vs QLoRA"): unify the three
panels and make QLoRA into a full ouroboros loop. Answer: the three panels are not mutually exclusive; published
work already merges them, and the estate already owns the governance half of the loop (dojo rungs, locked gates,
receipts, prereg). The loop below is ReLoRA with a quantized carrier plus task-arithmetic merge semantics, wrapped
in fail-closed receipts.

## 1. The three panels as uploaded

| Panel | Trainable params | Optimizer state | Forward | Memory driver |
| --- | --- | --- | --- | --- |
| Full | W (all) | AdamW m,v on W | h = W x | W + grads + m,v + activations |
| LoRA | A (r x n), B (m x r) only; W frozen | m,v on A,B only | h = W x + (alpha/r) B A x | activations + small adapters |
| QLoRA | A,B only; W in 4-bit NF4, dequantized to BF16 on the fly | paged, on A,B only | h = dequant(W) x + (alpha/r) B A x; backward flows through dequant | activations + 4-bit W |

The unification insight: LoRA/QLoRA produce a low-rank *delta* (B A); Full is just the special case where the delta is
applied directly to W. So "Full" and "LoRA" differ only in *where the update lands*, and QLoRA differs only in *what the
base is stored as*. A loop that merges the delta into the base after each rung makes every rung a QLoRA rung whose
effect accumulates full-rank over cycles: QLoRA inside, Full outside, ouroboros closed.

## 2. Leader mapping (web-verified 2026-12-11)

| Leader | Key | What it contributes to the loop |
| --- | --- | --- |
| ReLoRA | arXiv 2307.05695, OpenReview DLJznSp6X3, NeurIPS 2024 | The loop itself: train LoRA, periodically merge delta into base, reinit adapters, repeat. Follow-up arXiv 2606.02606: reusing adaptations when the backbone evolves |
| Task arithmetic | arXiv 2212.04089, github.com/mlfoundations/task_vectors, AdapterHub | Merge step is task-vector addition (delta = finetuned minus pretrained); also gives rollback (subtract a rung delta) |
| PiSSA | arXiv 2404.02948 | Best adapter re-init: principal-SVD of the evolved base, faster rungs across merge cycles |
| GaLore | arXiv 2403.03507, github.com/jiaweizzhao/galore | The unifier as a mechanism: full-W updates at low-rank memory via gradient projection; fallback engine inside a rung |
| APOLLO | arXiv 2412.05270, github.com/zhuhanqing/APOLLO | AdamW-level quality at SGD-like memory via low-rank orthogonal gradient projection; fallback optimizer inside a rung |
| QLoRA | arXiv 2305.14314 (Dettmers et al.), peft + bitsandbytes + unsloth | The 4-bit carrier: quantized base, dequant-on-forward, paged optimizers |

Ranking by fit for *this loop* (Kimi OPS29 Q2): ReLoRA > task-arithmetic > PiSSA > GaLore > APOLLO.
GaLore/APOLLO are engines inside a rung, not loop structures; ReLoRA + task-arithmetic + PiSSA are the loop itself.

## 3. Refined cycle spec (Kimi OPS29 Q1: confirmed, with three refinements)

```
rung k:    QLoRA on Q(W_k)            -> A_k, B_k            (4-bit NF4 base, BF16 dequant)
merge:     W_{k+1} = W_k + (alpha/r) * B_k A_k               (in the BF16/FP32 master, never in 4-bit)
requant:   Q(W_{k+1})                                        (NF4 + double quantization)
gate:      locked eval on W_{k+1} AND on Q(W_{k+1}); fail-closed; promotion criterion = the 4-bit artifact
receipt:   sha256(W_{k+1}), sha256(Q(W_{k+1})), sha256(A_k,B_k), eval hash -> EXACT readback -> ledger,
           hash-chained to previous cycle
reinit:    fresh A,B (or PiSSA-style SVD of W_{k+1}); optimizer state reset; rung k+1 starts on Q(W_{k+1})
```

Refinements over the naive statement: (1) keep a BF16/FP32 master copy of W as the canonical, hashed artifact; never
merge into a dequantized-then-discarded copy, or quantization noise accumulates with no audit trail. (2) adapter re-init
is part of the loop, not an afterthought; without it rung k+1 silently continues rung k's subspace and the
"full-rank over time" property is lost. (3) requant drift is a first-class gate: even a zero adapter changes W at
requant, so eval both the master and the 4-bit artifact to attribute regressions to the learned delta vs the requant
step.

## 4. Proposed file layout inside szl-mesh

```
dojo/ouroboros/
  driver.py            # loop driver: rung -> merge -> requant -> gate -> receipt -> reinit -> next
  merge_requant.py     # BF16 merge of B A, NF4 requant, double-quant, drift probe
  adapter_reinit.py    # fresh / PiSSA-style reinit, optimizer state reset
  gates.py             # locked eval gates, fail-closed, requant-drift attribution
  receipts.py          # sha256 emit + EXACT readback, L0-L3 conformance (PR #156)
  prereg/ouroboros_r1.prereg.json   # locked pre-run: rung count, rank, alpha, LR, gate thresholds
  configs/ouroboros_r1.yaml
dojo/rungs/r54_ouroboros/          # next rung after r53; per-rung artifacts land here
receipts/ouroboros/<cycle_id>.receipt.json   # one per cycle, hash-chained
wave-logs/ouroboros_r1/manifest.json + <cycle_id>/   # logs, eval dumps, receipt copies
```

Incumbent `ca858ea1` is W_0; its sha256 is the genesis entry of the receipt chain.

## 5. Governance (unchanged standing doctrine)

- Propose-only: no self-merges; "green light / CTO" grants do not manufacture merge or fire authority; merges remain owner-personal.
- Fail-closed GPU gates: a cycle may only fire with free VRAM >= 61440 MiB, util < 5%, lane lock free, and an
  owner-armed marker; bare "execute" is not a named-yes. No cycle executes until the prereg PR is owner-merged
  (prereg pattern of PR #154).
- Receipts: sha256 readback EXACT before ledger (IRON RULE); conformance levels L0-L3 per PR #156.
- Zero-stomp: this loop never touches sibling PRs or lanes.
- No spend, tokens never printed; Kimi is advisory only (nonce echo tracked, misses disclosed).

## 6. Prereg schema stub (synthetic, no real run)

```json
{
  "prereg_id": "ouroboros_r1",
  "genesis": { "incumbent": "ca858ea1", "sha256": "<genesis hash recorded at lock time>" },
  "cycles": 3, "rank_r": 64, "alpha": 16, "lr": 2e-4, "quant": "NF4+double",
  "gates": { "locked_eval": "dojo r53 gate set", "promotion_artifact": "4bit", "drift_tolerance": 0.0 },
  "fail_closed": { "min_free_mib": 61440, "max_util_pct": 5, "lane_lock": "required-free",
                  "owner_armed_marker": "required" }
}
```

## 7. Synthetic fixtures (no GPU required)

Fixture loop on a small random matrix (e.g. 64x64 BF16) with a fake 4-bit quantizer: verify (a) merge math
W + (alpha/r) B A equals a reference full update, (b) requant-drift attribution flags a pure-requant regression even
with a zero adapter, (c) the receipt chain hash-links cycle k to cycle k-1 and readback is EXACT. These run in CI
Python checks; they never touch a GPU, a lane, or the network.

## 8. Non-goals

No GPU fire, no merges, no spend, no token printing, no changes to sibling PRs, no changes to CI config, no HF
publishes beyond the wave-logs receipt bundle for this doc PR.

## 9. PR skeleton (as shipped by this PR)

- Branch: `docs/lap108-qlora-ouroboros-loop` (this PR), base `main`.
- Labels: `propose-only`, `documentation`, `lap108`, `enhancement`.
- Wave-logs bundle: `mesh/2026-12-11/ouroboros/ops29-qlora-ouroboros/`.

## 10. Rollback semantics

Task-vector subtraction: a failed rung k can be reverted by subtracting (alpha/r) B_k A_k from the BF16 master before
requant, then re-gating. Because every cycle is receipted and hash-chained, rollback is auditable end to end.

## References

- ReLoRA: https://arxiv.org/abs/2307.05695 , https://openreview.net/forum?id=DLJznSp6X3 , follow-up https://arxiv.org/abs/2606.02606
- Task arithmetic: https://arxiv.org/abs/2212.04089 , https://github.com/mlfoundations/task_vectors
- PiSSA: https://arxiv.org/abs/2404.02948
- GaLore: https://arxiv.org/abs/2403.03507 , https://github.com/jiaweizzhao/galore
- APOLLO: https://arxiv.org/abs/2412.05270 , https://github.com/zhuhanqing/APOLLO
- QLoRA: https://arxiv.org/abs/2305.14314 , https://github.com/huggingface/peft , https://github.com/unslothai/unsloth
- TheAiEdge.io diagram (owner-uploaded 2026-12-11): "LLM fine-tuning: Full vs LoRA vs QLoRA"
