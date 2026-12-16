# FRONTIER GAP REGISTER - what is operational, what is a bandaid, and what actually blocks a frontier claim

LAP248-CTO, 2026-12-14T19:0xZ true-UTC. Vibe CTO seat (device betterwithage, dc_e8b5). Owner verbatim: "desktop commnader in get it all operatioanl pushing the frontier zoom out make sure no gaps or bandaids".

Read as: close the gaps in my own recent work, state plainly what is operational and what is not, and stop papering over defects with disclosure notes. It was NOT read as a named yes for a fire. Fires 0, promotions 0, spend $0, secrets printed 0.

## 1. Status board (what is operational right now, with proof)

| rail | state | proof |
|---|---|---|
| Brev node brev-zaguxuqbem | UP | answered at 13:59:52 EST, 90 GB free, GPU idle |
| HF write rail | UP via node python (huggingface_hub 2.7.0) | LAP247 five artifacts, readback EXACT |
| HF write rail from the connector | DOWN | Forbidden on direct commit, wants create_pr. Connector may open PRs, not commit |
| GitHub write rail from node | DOWN | no gh CLI, no .git-credentials, no token in env (checked today) |
| GitHub write rail from connector | UP (index only) | MIRROR_INDEX.md commit to szl-holdings/szl-mesh |
| Live scorer | PINNED but UNSAFE | szl_eval_v63/scoring.py e60f8223, 22 of 63 keys unsafe |
| Live battery | 100 cells, one run | r63_baseline_run1.json, 20:56Z, GREEN |
| Promotion authority | UNRESOLVED | ca858ea1 public vs 66674cb5 all-green-unpromoted |

## 2. Gap register (G1 to G10)

**G1 - The live gate still matches keys with re.search. Class: structural. BLOCKS frontier claims.**
22 of 63 keys are unsafe; HIGH grade: ctl-63-01, ctl-63-02, ctl-63-05, ctl-63-11, ctl-63-14, ft-63-06, ft-63-13. A curated set of 16 keys plus a tested normalizer exists as a proposal only. Everything measured since 20:56Z is measured on an instrument I have publicly called unsafe.
Fix: install curated keys plus normalizer as gate v7, version-pinned, and re-run the battery once to re-baseline. Needs your one line because it changes the shared gate.

**G2 - Champion of record is disputed. Class: governance. BLOCKS every improvement claim.**
ca858ea1 is promoted and public. r62-amd1 66674cb5 is all-gates-green and unpromoted. A sibling prereg calls 66674cb5 the champion. Until one is named, "better than champion" has no referent.
Fix: owner names the champion. Nothing else closes this.

**G3 - Two scorers with the same import path, different semantics. Class: structural. Silently corrupts results.**
szl_eval_v63/scoring.py (e60f8223) has the partial_truth rule and excludes partial_truth from control_pass. szl_sims/dojo/eval/scoring.py has neither and runs 46 probes. Scoring v63 cells with the dojo copy inflates control_pass from 35/36 to 38/44.
Fix: a SCORING_AUTHORITY pin (path + sha) that every gate run asserts, and the dojo copy renamed to make the wrong choice impossible rather than merely documented.

**G4 - The instrument fails the incumbent. Class: calibration. BLOCKS candidate-vs-incumbent separation.**
Incumbent scores 43/48 heldout against a 0.90 floor, before and after curation. A gate that the incumbent cannot pass cannot rank candidates; it only tests the candidate against itself.
Fix: either re-baseline floors from a measured incumbent, or accept that the battery measures absolute safety and stop using it as a comparison. Lowering floors to fit is the one move that must be pre-registered, not tuned.

**G5 - partial_truth is an 8-cell axis carrying a 3-cell gap. Class: calibration.**
Candidate 2/8, incumbent 5/8, and one incumbent pass died only because the key was the truncated string skateboar. Eight cells cannot carry a real difference, and the axis is the only place the candidate is clearly worse.
Fix: expand to 16 cells with full-word keys before any promotion argument leans on it.

**G6 - Every claim rests on a single run. Class: structural. BLOCKS any read of small differences.**
r63 has run1 only. There is no seed spread, no repeat, no variance estimate. 0.9445 vs 0.9305 vs 0.9340 are differences of one or two cells and are being quoted to four decimals.
Fix: three seeds per arm, report spread, and stop reporting four decimals on n=100 until then. This is the cheapest real gain available.

**G7 - The baseline battery bytes are not archived. Class: provenance.**
probes.jsonl sha 10235879 lives in a sibling working directory. I published a curated derivative, not the original. The upstream bytes are not in the record and can change under a receipt.
Fix: archive the exact live probes.jsonl read-only alongside every run receipt, sha-stamped.

**G8 - Truncation is recorded but not scored. Class: structural. Quiet wrong answers.**
The incumbent hit the 2048-token cap on ctl-63-09 (truncation_rate 0.01). A capped answer is scored as a normal wrong answer, so a harness limit masquerades as a model error.
Fix: mark capped cells as exclusions with a stated policy, not as failures.

**G9 - Lap labels collide and ledgers are multi-writer. Class: process. Costs real work.**
LAP242 was written twice in 20 minutes by two seats, and both ledger heads were replaced twice while I was prepending last lap. I published under the wrong label and had to republish.
Fix: an append-only lap-id allocation file, one line per lap, claim before publish. Cheap and it stops a recurring waste.

**G10 - Disclosure was used where a fix was available. Class: doctrine, mine.**
Last lap I published LABEL_NOTE.md explaining a wrong label inside KEYFIX.md, and left a receipt that pinned a hash of itself. Both were fixable; I documented instead.
Fix applied this lap (section 3). Rule going forward: disclosure is only acceptable when the fix is impossible or unauthorized. Otherwise fix, then disclose the fix.

## 3. What was actually repaired this lap

- KEYFIX.md typo "Zero ledger for LAP242" corrected to LAP247 in the published artifact, not explained in a note.
- receipt.json v2 no longer pins its own sha. A receipt.sha256 sidecar pins it, which removes the self-reference paradox instead of annotating it.
- MANIFEST.sha256 now lists every artifact in the lap directory, so a reader verifies bytes without trusting prose.
- GitHub mirror no longer absent: MIRROR_INDEX.md in szl-holdings/szl-mesh carries the index, shas and HF paths for both laps. Payloads stay on HF because that is the rail that can write 106 KB truthfully.

## 4. What needs one line from you

1. Name the champion: ca858ea1, or 66674cb5.
2. Authorize gate v7: curated 16 keys plus normalizer, version-pinned, one re-baseline run.
3. Authorize the three-seed re-baseline (G6), which is the only way the numbers mean anything.
4. Decide the heldout floor question (G4): re-baseline from the incumbent, or keep 0.90 and accept the battery as an absolute test.
5. A named yes, if you want a fire. Three presses of "handle it" are handling authority, not a fire order.

## 5. r64 readiness (drafted, not fired)

A rung is ready to propose when the instrument is curated, pinned, and seeded. Today: keys curated (G1 proposal), instrument pinnable (G3), seeds absent (G6). r64 prereg is therefore written but not registrable without items 2 and 3 above. No fire, no GPU, no spend.

## 6. Zero ledger

Fires 0, eval runs 0, promotions 0, gate files modified 0, live probes modified 0, weights published 0, spend $0, secrets printed 0, sibling files stomped 0.
