# Receipt Conformance Kit — machine-checkable receipt validation spec (PROPOSE-ONLY, DO NOT MERGE)

**Status: SPECIFIED, NOT IMPLEMENTED.** Docs-only. No validator code shipped this lap; no network execution; no HF/CF mutation; no gate re-scoring; no merge/fire/spend. Advisory source: Kimi Pro nonce `SZL-KIMI-OPS27-DREAM-CTO-3RD` (echo EXACT, 836 evals, 2026-12-11 ~11:27Z). Follows the estate audit register (#155).

## 1. Scope

Machine-checkable validators for every receipt type the estate emits: `szl.dojo.rehearsal/v0` (#151), `szl.ouroboros.graft.v0` (#152), estate audit register rows (#155), nemotron rung3 prereg (#154), plus legacy wave-logs receipts under `mesh/YYYY-MM-DD/ouroboros/...`.

## 2. Conformance levels

- **L0** well-formed JSON + declared schema version known.
- **L1** field semantics: sha256 shapes (64 hex), UTC timestamps, digest algorithm declared, monotone timestamps within a linked chain.
- **L2** cross-receipt linkage: graft ancestry resolves to real receipt shas; rehearsal counterfactuals reference real wave-logs paths + commit shas.
- **L3** fail-closed gate echo: receipt records which locked gates were evaluated and their verdicts (heldout_abstention>=0.95, factual_trap_corrected>=0.875, control_pass>=0.875, paired_discrimination>=0.80, overall>=0.9322); a `pass` verdict without an evidence-blob reference fails.

## 3. Fail-closed rejection gates (validator MUST reject)

Unknown schema version; missing or incumbent-digest mismatch (incumbent `ca858ea1` retained — any receipt claiming a successor without owner-gate evidence fails); gate verdict absent; non-monotone timestamps across a linked chain; wave-logs sha not matching live lineage (currently `9bef4c1dca06cb8800fe0de9c7083ebdc425ee44`); any `not_executed:false` receipt on a propose-only artifact.

## 4. Corpus plan

256 GH repos in org szl-holdings; 71 open PRs are read-only inputs — validators never auto-comment, merge, or triage. Discovery by schema field, dedup by content sha256, owner-gated handling throughout.

## 5. Synthetic fixtures (all SYNTHETIC-DO-NOT-TRUST, inline below)

Passing L3 example (fake): `{"schema":"szl.dojo.rehearsal/v0","decision":"propose","not_executed":true,"gpu_used":false,"promotion_authorized":false,"gates_echo":{"heldout_abstention":{"gate":0.95,"verdict":"not_evaluated"}},"receipt_sha256":"0000000000000000000000000000000000000000000000000000000000000000"}` => L3 PASS (proposal receipts never claim gate pass).
Failing example (fake): a receipt with `"decision":"execute"` or `"promotion_authorized":true` => REJECT code FORBIDDEN_DECISION. A graft receipt citing a parent sha that resolves to nothing => REJECT UNKNOWN_ANCESTOR.

## 6. Non-goals

No validator implementation this lap; no network execution; no HF/CF mutation (CF NS click and dns_records 403 remain owner actions); no re-scoring of locked gates; no claims of estate-wide compliance beyond the observed corpus.

## 7. Coverage matrix

See `docs/ops/receipt-conformance-matrix.csv` (stub: receipt type x L0-L3 status, all PLANNED).

## 8. Owner-gated dependencies

71 open PRs (owner merge queue), CF szlholdings.com NS delegation (owner registrar), CF dns_records token scope (owner paste), rung3 fire (owner named-yes + green gates). None actioned by this document.