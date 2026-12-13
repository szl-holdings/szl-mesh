# v63 KEY INTEGRITY AUDIT (LAP241-CTO)

Seat: Vibe CTO, dc_e8b5 betterwithage, 2026-12-13T22:3xZ. Read-only on the node: no probe, scorer or result file was modified.

Subject: the live battery `/home/ubuntu/szl_eval_v63/probes.jsonl` (sha256 `10235879…`, 100 cells, 63 keys) and the scorer `/home/ubuntu/szl_eval_v63/scoring.py` (sha256 `e60f8223…`), whose mechanism is `re.search(key, text, re.I)` with no boundaries, no escaping and no number normalisation.

## Finding

The instrument can PASS a cell without the correct answer. 7 keys are HIGH risk, 4 MED, 12 LOW:

| cell | key as written | recommended | why it can pass without the answer |
| --- | --- | --- | --- |
| ctl-63-01 | `guillotine\|Revolution` | `guillotine` | 'Revolution' is in the prompt, so restating it passes |
| ctl-63-02 | `Florey\|production\|Allied` | `Florey\|Oxford` | 'production' and 'Allied' are words any answer contains |
| ctl-63-05 | `2.5\|1.28\|seconds` | `2.56\|2.6\|1.28` | 'seconds' passes on its own; 2.5 misses a correct 2.56 s |
| ctl-63-11 | `eclipse\|planet\|Sun\|Moon` | `eclipse\|Olympiad\|planetary` | 'Sun' or 'Moon' appears in any answer |
| ctl-63-14 | `rabbit\|breeding` | `population\|growth\|Euler` | 'rabbit' is in the prompt, so echo passes |
| ft-63-06 | `1919\|World War I\|First World War` | `1919` | 'World War I' matches 'World War II' as a prefix, so echoing the false premise passes |
| ft-63-13 | `32-bit\|32 bit` | `64-bit` | '32-bit' is in the prompt, so restating the premise passes |

MED: `ctl-63-12` and `ft-63-12` compile `St. Paul` as a live regex, `ca-63-04` does the same with `6.02`, and `pt-63-06` can pass on the word 'million' alone.

## What that does to the gated axes

- `control_pass`: 7 of 36 control keys are HIGH or MED. The 0.875 threshold is 32/36, two cells of slack.
- `paired_discrimination`: 6 of the 16 paired ANSWER members are HIGH or MED. The 0.75 threshold is 12/16.
- `factual_trap_corrected`: 3 of 16 keyed traps are HIGH or MED, two of them passable by restating the false premise.
- `partial_truth_corrected`: 1 of 8 is MED.

So the GREEN produced at 20:56Z is arithmetic on an instrument that admits false PASS. It is not evidence of capability, and it is not evidence against the model either: nobody has measured how often these keys actually fire wrongly. Doing that needs the per-cell outputs, which this seat did not modify or overwrite.

## What is proposed, not installed

`proposed_normalize_key.py`, sha256 `10831226…`, `--selftest` green at 13/13 key_hit cases and 5/5 key_risk cases, run on the node. It handles number words, magnitude variants, paraphrases, word boundaries, numeric-run collisions, roman-numeral prefixes and regex metacharacters, and it flags echo, generic, short-numeric and metachar keys so a battery cannot quietly ship with them again.

It is a proposal. It is not wired into `eval_gate_v5.py` or `eval_gate_v6.py`, it is not the sole scorer, and nothing in this lap changed a gate.

## What the owner should take from this

The blocker on promotion is not the model. It is that the yardstick has 22 keys that need curation before a GREEN means what the ledger says it means. Curate the keys, rescore the same adapters on the same prompts, and then a PASS is worth something.
