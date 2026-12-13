# examples/ouroboros - QLoRA ouroboros loop reference implementation (propose-only)

Reference implementation of the "QLoRA ouroboros loop" specified in PR #158
(`docs/nemotron/ouroboros-loop-qlora-spec.md`). PROPOSE-ONLY: no GPU, no network, no spend;
pure Python standard library; merges remain owner-personal.

## Files

- `merge_requant.py` - matmul, BF16 master rounding, LoRA delta merge `W + (alpha/r) B A`, NF4 4-bit
  quantize/dequantize with double quantization, requant, drift metric.
- `adapter_reinit.py` - fresh init and PiSSA-style principal-SVD init (pure-stdlib power iteration),
  optimizer state reset.
- `gates.py` - fail-closed locked eval gate, drift check, delta-vs-requant attribution.
- `receipts.py` - canonical JSON, sha256, hash-chained per-cycle receipts, EXACT readback (IRON RULE),
  L0-L3 conformance levels, chain verification.
- `driver.py` - cycle orchestration: rung -> merge -> requant -> dual gate -> receipt -> reinit -> next.
- `test_fixture.py` - synthetic no-GPU fixture; prints `FIXTURE_PASS` when merge math, drift attribution,
  and the receipt chain all verify.
- `prereg/ouroboros_r1.prereg.json` - pre-registration record (deterministic, generated from the fixture).

## Run

```bash
cd examples/ouroboros
python test_fixture.py    # prints FIXTURE_PASS
```

## Non-goals

No GPU fire, no merges, no spend, no real model training (synthetic_train is a deterministic toy),
no changes to CI, receipts policy, or sibling PRs. Codegen: Kimi Pro via local ollama (cloud model),
rounds R1-R6C, nonces echoed (2 misses disclosed in wave-logs), seat-adjudicated patches marked
`# seat patch (OPS30)` in `driver.py` and `test_fixture.py`.
