# LAP254 RECOVERY - the r62 chassis is recoverable without the lost node

Published 2026-12-26. Every artifact below was re-downloaded today and hash-checked against the pin the
estate recorded while the node was alive. This directory exists because the chassis lived only on that
node and was one disk failure away from being unreproducible.

## What matched exactly

| artifact | pin | recovered | verdict |
|---|---|---|---|
| 214-cell probes `eval_v2_probes.jsonl` | `b943666d2fd96e1d5c5edae53d08599045392b951b4ad644b5e2d441b164b767` | same sha, 214 rows, families ctl 76 / ft 44 / ap 44 / un 44 / seen 6 | **EXACT MATCH** |
| mix v3 corpus `r62_paired_factual_trap_v3.jsonl` | `9c7786f4...f87e0d` | same sha, 38,673 B | **EXACT MATCH** |

## What is close but not identical, and is labelled as such

- **Chassis.** `phase_learn_1.0.0.py` recovered from HF (38,529 B, sha `be77a3d7...`). The recorded 1.0.1
  (sha `b4d5b498...`, 39,246 B) does not exist outside the lost node. It was rebuilt from 1.0.0 by
  applying exactly the two defects LAP247 recorded: sibling pattern gains `train_wave`, and
  `LEAKY_MIX_SHAS` plus a `mix_not_leaky` refusal gate. Result: 39,216 B, sha
  `128249808f7da807cfa963fa89454fbb227c741c7949ebd5f96253812392525f`. It is 30 bytes away from the
  original and must be cited as **1.0.1-r (rebuild)**, never as 1.0.1.
  Behaviour proven by execution, not by comment: the v1 pin and the no-pin default both print
  `REFUSED mix_not_leaky false` and exit before any GPU work.
- **Scorer.** The pinned scorer `c5d341a7...` is not archived. Every copy on the Hub
  (`kits/hf-eval-v3/scoring.py`, `lap169ak-gate-replay/scoring.py`, `burst-stack-r1/scoring.py`, all 3,929 B)
  hashes `67397de8d711e32493aed76af45cfbe9bad8cabb3cd37073b0e09855910802f4`. Any new run must therefore
  rebaseline on `67397de8` and must not be compared numerically with rung E's absolute numbers.
- **Base model.** `Qwen/Qwen3.5-9B` per the estate card. Downloaded digest `25ad546a9ae50233` (1 MiB
  streaming heads) against prereg `213068ca` recorded on the node. The chassis reports the prereg value
  without comparing equality, so this is disclosed, not silently accepted.
- **Champion adapter `ca858ea1`** (r20-shrink25) was node-local and is **lost**. Its per-cell behaviour
  survives as recorded text inside the published eval JSONs, which is enough to keep the comparison honest
  only if new runs are labelled as rebaselined.

## What runs now on forever-home

`~/szl_prod/`: `r62src/` (recovered sources), `lane/phase_learn.py` (1.0.1-r), `data/` (mix v3, pinned),
`models/Qwen3.5-9B`, `venv/` (torch 2.6.0+cu124, transformers 5.27.1, peft 0.22.0, accelerate 1.16.0,
datasets 5.2.0; trl and bitsandbytes absent, needed only for the qlora path), `gate.sh`, `logs/`, `state/`.

`phase_learn.py --check` on 2026-12-26T16:28:56Z, verdict `chassis_ok TRUE`, `fire_gates_green FALSE`:

    owner_named_yes      RED    owner-go flag file absent (before the host-scoped GO was written)
    mix_sha              GREEN  sha exact 9c7786f4cd08
    floor                RED    free 31780 MiB vs floor 61440
    quiet                GREEN  util 0 pct vs under 5
    no_sibling_trainer   RED    siblings 2
    no_fire_lock         GREEN  FIRE_LOCK absent
    data                 92 rows, 68 pairs, 0 malformed, abstain_share 0.6087
    families             false_premise 24, invented_artifact 24, correct_then_refuse 20, nonevent 6,
                         unanswerable 6, answer_control 12
    span probe           12 rows, span_ok 12, tokens mean 64.2, assistant segment decodes

## The gate, and why it refuses today

`szl-chassis-gate.timer` every 20 minutes runs `gate.sh`, which fires the chassis only when every
predicate is green: artifacts present, mix sha exact, owner-go present, GPU free >= 61,440 MiB, util < 5,
zero sibling trainers, disk >= 20 G. First run after the GO was installed:

    [2026-12-26T16:29:44Z] REFUSE floor: free 32417 MiB vs floor 61440 (used 65470/97887)

That is the correct outcome on a shared card. It is a queue, not a bandaid: the moment the card frees,
the lane starts rung F by itself and writes `state/rung_done`.

## Files here

- `RECOVERY.md` (this file)
- `gate.sh` - the fail-closed launcher
- `patch_101.py` - the 1.0.0 -> 1.0.1-r patch, asserts each replacement
- `R62_OWNER_GO` - host-scoped GO carrying the owner's verbatim 2026-12-26 instruction; explicitly not a signature
- `szl-chassis-gate.service`, `szl-chassis-gate.timer` - the lane timer
- `szl-prod-probe.service`, `szl-prod-probe.timer` - the production probe timer
