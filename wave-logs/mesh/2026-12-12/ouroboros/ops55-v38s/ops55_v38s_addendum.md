# OPS55-V38S addendum

Order (owner, 2026-12-13 09:18 EST): execute desktop commander in, lets get back to running. Standing order: push the frontier.

## State at 2026-12-13T14:19Z
- Rail live (betterwithage 0db48ea2).
- brev blackwell box: GPU IDLE, 97,887 total / 7,673 used / 89,579 free MiB, 0% util, 27C. Only estate surfaces running (szl_surface x2, jupyter-lab 0.0.0.0:8888, receipt_gateway_v2, meter_daemon). Gate VRAM/util GREEN.
- forever-home: 70,639 used / 26,611 free / 62% / 43C, NO entrypoints.sft procs (owner brain-dojo SFT idle), watcher2 log shows TRAINING_DONE_READY fired 2026-12-06T05:29:30Z but flag file now ABSENT (reconciliation item, open).
- Salad (read-only): 189 groups, 186 stopped / 3 running-state; serve lanes live: bonsai-mouth-v2 (1), szl-serve-flagship54-v2-v1 (1). Salad API HTTP 200. Compute lane still fail-closed (egress dead). ZERO mutations.
- Surfaces: jupyter-zaguxuqbem.gobrev.dev /lab returns 403 to anonymous curl (CF challenge, SSO-gated - expected fail-closed, same as V33S); CF API 3 zones OK (a-11-oy.com, a11oy.net, szlholdings.com).
- HF: ladder max r49, flagship54-v1 newest model; sibling seats pushing datasets this morning (readiness-runs 14:14Z, killinchu-osint-corpus 61,385 dl, frontier-54-runs, commander-bridge). szl-mesh head unchanged since V37S v2 (be713051c2).

## Frontier: Kimi SZL-KIMI-V38S-RESUME (echo EXACT, 1215 evals) verdict QUEUE
brev box meets VRAM/util gates and owner SFT is idle, but r30b is queued-to-Saywa: generic push/get-running orders are NOT named-rung authorization. NO-GO until owner explicitly names FIRE_R30B_ON_BREV (or written Saywa release). Forbidden recipe reaffirmed.
Staged per ruling first_move: /home/ubuntu/szl_estate_lane/r30b_preflight/r30b_preflight_manifest.json on the brev box - go/no-go receipt, locked recipe + GO/STOP thresholds, gate states, artifact inventory (trainer kit szl-holdings/szl-forge, mix candidates, base TBD by hash), required pre-launch receipt set, flag-reconciliation item. STAGED_NOT_FIRED.

## Receipts
szl-mesh main ops55-v38s/ blob-SHA EXACT + v2 push.log selfref; seat readback EXACT.
