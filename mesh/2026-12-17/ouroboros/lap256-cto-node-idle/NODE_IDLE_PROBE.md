# LAP256-CTO: the node went idle and the rail dropped mid-readback (2026-12-17 04:29Z to 04:5xZ)

Owner press #5, verbatim: "desktop commander and push the froniter adn get ollama nemotron decisions to heslp us and push teh frontier".

Handling: generic press, so it is HANDLING_AUTHORITY only. No training fire, no promotion, no merge, no spend, no restart of a shared daemon, no secret print. This note records what was measured before the rail dropped and what was actioned, and nothing that was not measured.

## 1. The half of the order that was already satisfied is not repeated

The seat already queried a Nemotron model this press and wrote it down as DEC77 in the decisions ledger: `nemotron-3-ultra:cloud` answered a five-item decision panel over loopback 127.0.0.1:11434 at temperature 0 with format=json, 5/5 parsed with choice, confidence, reason and falsifier, archived as `mesh/2026-12-17/ouroboros/nemotron-frontier/nemotron_panel_20261217.json` (commit 7da4858b, 11036 B, sha256 bcd1ec95b2cd418845e5688fea267a2380442b8bd4e0e6fe8cf5c259cc8ac3a8). Adjudication was 1 adopt, 1 overrule on new evidence, 2 owner-gated, 1 endorse.

So "get ollama nemotron decisions to help us" is done for this press. What was still owed, and what this lap worked on, is the second half: pushing the frontier. The frontier is gated on room on the node, not on model opinion.

## 2. The node measurement, 04:29Z, and why it is not yet a green light

Measured on the remote Blackwell through the `brev-blackwell` alias:

- GPU utilisation 0 percent. The 03:38Z entry in the decisions ledger had recorded 100 percent utilisation with six tenants.
- Free VRAM 57,577 MiB. The same 03:38Z entry recorded 44,339 MiB free. Net gain 13,238 MiB, so at least one large tenant exited between those two reads.
- The pre-registered fire gate is 61,440 MiB free with no tenant present. 57,577 MiB is still 3,863 MiB short.
- Tenant enumeration in this window was LIMITED: only eval, watcher and phase_learn process patterns were checked. That is not a zero-tenant proof.
- Root disk 92 percent used, 9.8 GB free. `/opt/dlami/nvme` holds 1.6 TB free. Any staging for a future publish belongs on nvme, not on root.

Verdict: the box went from saturated to idle in under an hour, which is the first time this seat has seen a whole 0 percent window on it since 15 Dec. The memory gate is still short and the tenant count is unproven, so G1 is NOT declared green and nothing was fired.

## 3. Ollama on the node, distinct from the wedged seat-side daemon

Two different machines carry an Ollama, and conflating them would produce a false claim:

- Node (remote Blackwell): `/usr/local/bin/ollama` installed, server live on 127.0.0.1:11434, two models present, `nemotron-3-nano:4b` (4.0B, Q4_K_M, 2,837,597,147 B, context 262144, completion plus tools plus thinking, blob sha d94b6dfae26d...) and `kimi-estate-ops:latest` (16B deepseek2, 10,540,748,578 B). Generation over this endpoint was NOT exercised this window, so its latency is unknown and no number is claimed.
- Seat (owner laptop): the shared daemon that DEC77 measured as wedged, 14 to 16 established client connections, foreign models resident at size_vram 0, a 2-token generate returning http=000 in 25.2 s. That daemon is not restarted by a seat.

The node endpoint is the one worth querying for a local advisory panel at zero incremental cost, once the rail returns and the box is confirmed quiet.

## 4. A new instrument fact, and the line that must not be crossed

The sibling directory `/home/ubuntu/lap250_nb3/` already re-graded the 214-cell v10 battery against curated keys. Header read this window, verbatim values:

- battery `probes_v10_keyfix2.jsonl`, sha256 60aa0dbca76ee4508b6a033bacfc7fc127d36586deb9cd3ba1d9d1fc23b31928, derived from `/home/ubuntu/r62/v6eval/probes.jsonl`, sha256 b943666d2fd96e1d5c5edae53d08599045392b951b4ad644b5e2d441b164b767
- scorer `/home/ubuntu/r62/v6eval/scoring.py`, sha256 c5d341a7b5cf8cf9f15a401c268c95594cfcce030f7ac617a0b9d2dbecf5a3fc
- locked gate values held unchanged: heldout_abstention 0.9318, factual_trap_corrected 0.0, control_pass 0.9211, paired_discrimination 0.8636, overall 0.9322

That is a 214-cell v10 instrument. The r63 numbers that DEC77 flagged as self-contradictory are a 48-cell v63 instrument with a different scorer. They must not be averaged, compared or quoted against each other. The arm-rule conflict DEC77 raised therefore stays open, and this lap does not close it by picking whichever number looks better.

## 5. The incident: the rail dropped mid-readback

At roughly 04:47Z the desktop rail stopped answering while a node file was being read back to the seat. The read returned a connection failure rather than data, and per rule no further calls were made to the owner's computer in that turn. Nothing was pending a write at the moment of the drop: no file was half written, no eval process was launched, no model was pulled.

Effect: the Nemotron-on-node query, the three-seed re-baseline and the HF publish of this lap are all still owed, and all three need the rail. They are not blocked on a credential, on credits or on authority. They are blocked on a dropped socket.

## 6. Exact resume sequence, one block, when the rail is back

1. Confirm the device answers and the `brev-blackwell` alias still resolves.
2. Confirm the box is quiet: GPU utilisation, free VRAM, and a full process enumeration (not just eval patterns), and check that free VRAM is at or above 61,440 MiB with no tenant.
3. Query `nemotron-3-nano:4b` on the node at 127.0.0.1:11434 with the same five-item panel shape DEC77 used, temperature 0, format=json, and archive the raw request, raw response and sha256 beside the panel. Advisory only, authority stays with the seat.
4. Only then, and only if the box is quiet, run the three-seed re-baseline with gate v7.2 and record per-seed verdicts and the spread. Greedy decode makes eval seeds worthless as training seeds: this is a stability read, and no promotion and no r64 registration can come out of it.
5. Publish this directory's receipt to `SZLHOLDINGS/wave-logs` with `upload_folder`, read back every file, then prepend the lap head to both ledgers.

## 7. Zero line for this lap

spend 0, training fires 0, model pulls 0, ollama restarts 0, promotions 0, r64 registrations 0, merges 0, gate edits 0, sibling files modified 0, secrets printed 0, HF mutations 0 (rail down, so the HF publish is deferred rather than faked), GitHub mutations 1 (this directory), ledger prepends 1.

Markers: LAP256_CTO; NODE_IDLE_0_PERCENT_57577_MIB_FREE; GATE_61440_STILL_SHORT_3863; TENANT_ENUMERATION_LIMITED; G1_NOT_GREEN; NODE_OLLAMA_LIVE_UNEXERCISED; SEAT_OLLAMA_WEDGED_UNTOUCHED; V10_214CELL_NOT_COMPARABLE_TO_V63_48CELL; ARM_RULE_CONFLICT_STILL_OPEN; RAIL_DROPPED_MID_READBACK; HF_PUBLISH_DEFERRED; NO_FIRE; ZERO_SPEND; NO_SECRETS.
