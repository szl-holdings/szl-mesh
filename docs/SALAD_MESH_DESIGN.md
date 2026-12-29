# SZL GPU mesh on SaladCloud only: design (PLAN ONLY)

Written Dec 3 2026, about 8:30 PM ET. Direction: Stephen, Dec 3 8:12 PM ET (t224u): "use a mesh lets harndess something find whatever salad can give".
Policy: Stephen, Dec 3 3:06 PM ET (relayed by YUH 2): Salad only, no new Massed. Massed hosts in older files here are historical.
Nothing was launched, created, pushed, spent or signed. No Salad API call was made (no working key).

## 1. What Salad gives a mesh (docs read Dec 3 2026)
| Salad feature | Fact | Mesh consequence |
|---|---|---|
| Container group | One GPU per instance; choosing several GPU classes only picks which single class an instance gets | No multi-GPU node on Community. Each replica = one 24 GB card. |
| Replicas | Up to 10,000+ claimed; separate third-party nodes (home/small-business) | Many independent single-GPU workers. Standing SZL cap: max 6 nodes. |
| Priorities | High (not preempted by other workloads, still reallocated on node disconnect), Medium/Low (preemptible), Lowest/Batch | Mesh workers run at High; `restart_policy: never`; hard wall-clock deadline. |
| Job queue | HTTP jobs to a port on the container; FIFO; retried up to 3 times (4 attempts), immediately, possibly on the same instance; interruption = failure noticed only when the lease runs out (minutes); 10 MB response cap; queue connection fixed at group creation; completed jobs deleted after 24 h | Good for short, idempotent jobs (eval shards, judge matches). Bad for multi-hour training as one job. Queue results are not durable: receipts go to the sink. |
| Queue autoscaler | Scales replicas on pending queue length, min 0 | Not used for the mesh: autoscaling can add nodes past a cost cap. Fixed replica counts. |
| Container gateway | Inbound HTTPS load-balanced across replicas; 100 s response timeout | Fine for a small CPU coordinator API. Not for long jobs or peer sync. |
| Replica-to-replica network | No documented private network. Tailscale in userspace mode gives TCP/UDP via a local SOCKS5/HTTP proxy | Optional control channel only. No RDMA, so no NCCL. |
| Disk | Ephemeral: wiped on reallocation/recreation | Every checkpoint and receipt leaves the node to the sink. |
| Long tasks | Salad guidance: checkpoint to cloud storage, resume; Kelpie + Cloudflare R2 (no egress fees) for long tasks | Sink = R2 (or private HF repo; but no HF token to training hosts is a standing rule, so R2 is preferred). |
| Tiers | Community (consumer RTX 3060-5090, third-party nodes), Dedicated (reserved single-tenant RTX PRO 6000 Blackwell 96 GB, quote only), Private Cloud (your own devices, self-hosted control plane) | No separately priced "Secure" tier found. Dedicated could be a trusted boundary for PHI/sealed data, but price UNKNOWN and Blackwell is sm_120 (blocked on cu126 images). |
| Prices (High) | 4090 24 GB $0.44/h; 3090 24 GB $0.20/h; 5090 32 GB $0.60/h (blocked) | Planning GPU: 4090 High. |

## 2. What does NOT work on Salad, and why
- Synchronous data-parallel (DDP/FSDP/ZeRO) across replicas: every step needs an all-reduce of gradients. Replicas are on separate residential networks; latency and bandwidth vary; one slow or dropped node stalls every step.
- NCCL / torch.distributed over the internet or over Tailscale userspace: NCCL wants NVLink/InfiniBand-class links; Tailscale userspace only proxies TCP/UDP through SOCKS5. Throughput would collapse. Not justified.
- Tensor or pipeline parallelism across nodes, multi-GPU in one container: no multi-GPU node, no NVLink.
- Models above 32 GB bf16 weights (Qhapaq 27B about 50 GiB, Nemotron Super/Ultra, gpt-oss-120b): not possible on Community.
- Long training as one Salad queue job: 4-attempt retry limit, interruptions counted as failures, 10 MB reply cap.
- Trusting queue "succeeded" as DONE: completed jobs are deleted after 24 h and disk is ephemeral. DONE only with uploaded artifact sha256 in the sink.

## 3. What works: an asynchronous, receipt-passing mesh
All coordination goes through a durable object-store sink (R2). Nodes never need to talk to each other directly.

Roles (each = one Salad container group, one GPU, fixed replicas, High, restart_policy never):
1. League islands (L1..L4): each runs the existing Hamut'aq league recipe (shared Qwen3.5-0.8B base, multi-LoRA, 6 main policies + 1 exploiter, GRPO/DAPO/DrGRPO/GSPO variants). Different seeds and curriculum settings per island.
2. Rollout / generator replica (optional, G1): generates extra rollouts with the current winner adapters for the islands to learn from (asynchronous RL). For 0.8B the islands already do their own rollouts, so G1 is optional; it matters more for 4B.
3. Judge / eval-shard replica (J1): scores adapters pulled from the sink on sharded held-in dev (dev_v3 committed, receipt-grounding dev 1,120). Pairwise model-vs-model outcomes for Bradley-Terry. Deterministic verifiers only; no LLM judge from a closed API.
4. Coordinator: NOT a Salad node. A script on the box (or a CPU container) that lists the sink, verifies receipts, builds the next exchange manifest, and writes the cross-island tournament on dev_v3.

Sink layout (content-addressed):
- sink/base/<base_sha256>/                       base model, once
- sink/islands/<island>/<round>/adapters/*.safetensors
- sink/islands/<island>/<round>/receipts/{rollouts.jsonl, completions.jsonl, merkle.jsonl}
- sink/islands/<island>/<round>/manifest.json    {files: {path: sha256}, prev_manifest_sha256, island, round, verifier_sha256, pool_sha256, image_digest, salad_machine_id}
- sink/exchange/<epoch>/manifest.json            coordinator's signed-off list of what each island may pull
- sink/failures/<island>/<round>/probes.jsonl    exploiter probes the mains failed (reward <= 0 for >= 50% of mains), decontaminated
- sink/judge/<shard>/results.json + receipt

Receipt chain (fail-closed):
- Each island manifest chains to its previous manifest (prev_manifest_sha256), like the league's per-round Merkle roots.
- Coordinator accepts an artifact only if: file sha256 matches manifest; manifest chain intact; verifier_sha256 equals the pinned verifier; pool_sha256 equals the approved PHI-free pool; image digest equals the pinned digest; no sealed-probe or salt content present.
- Any mismatch: artifact quarantined, island flagged, nothing trained on it. Missing upload: not DONE.
- Staleness bound: ignore exchange items older than K epochs (proposal K=2; assumption).

Exchange at epoch boundaries (asynchronous):
- Exploiter-failure feed: failures from all islands are pooled, decontaminated (exact + 8-gram + near-dup vs heldout v1/v2, dev_v3, sealed 124), deduped, and added to each island's next pool at up to 25% (exploit_share). This is the "harder and harder" loop across GPUs.
- Cross-island distillation of winners: each epoch the coordinator ranks island winners on dev_v3 (commit-reveal verified first). The top winner's verified completions (receipts replayed) become SFT/distill targets for the other islands' mains at a small mix share (proposal 10%; assumption). No raw PHI.
- Cross-island tournament: after training ends, J1 (or the box CPU) runs pairwise matches between island winners on dev_v3; Bradley-Terry with bootstrap CI; Wilson gates. Sealed probes stay off Salad: sealed scoring happens only after a trusted place exists or Stephen accepts exposure.
- Population growth: round-2 harder curriculum (higher abstention threshold t, adversarial Khipu, longer evidence) from ROUND2_CURRICULUM.md can be assigned per island, so islands explore different difficulty levels in parallel.

## 4. Replica counts and policies
| Shape | League islands | Judge | Rollout | GPU nodes | Policies training (6 mains + 1 exploiter per island) |
|---|---|---|---|---|---|
| Pilot `hamutaq-mesh-pilot-salad4090-r1` | 2 | 0 (box CPU verifies) | 0 | 2 | 12 mains + 2 exploiters |
| First mesh `hamutaq-mesh-salad4090-r1` | 4 | 1 | 0 | 5 | 24 mains + 4 exploiters |
| Full 6-node mesh | 4 | 1 | 1 | 6 | 24 mains + 4 exploiters (+ extra rollouts) |

Per-card density (ESTIMATE from vram_estimate.json: 8 mains + 1 exploiter = 18.9 GB shared-base multi-LoRA; +0.152 GB per extra adapter):
- 12 + 2 = 19.7 GB; 16 + 2 = 20.3 GB; 24 + 3 = 21.6 GB, all under 24 GB nominal, never measured on a GPU.
- Time-bound: the league is a wall-clock budget, so more adapters per card = fewer rounds per policy. Prefer more islands over denser cards.

## 5. Cost (Salad RTX 4090 High $0.44/h list, read Dec 3; re-pin at launch)
Hours are wall-clock budgets from Saywa packet 1 (league 5.6 h expected, 7.5 h hard stop), not measured throughput.
| Run | Nodes | Expected | Hard stop | vs caps |
|---|---|---|---|---|
| Kernel/mesh smoke (optional, 15 min, 1x 4090) | 1 | $0.11 | $0.11 | ok |
| Pilot: 2 islands x 4.0 h (shortened budget, ASSUMPTION) / hard 5.5 h | 2 | 2 x 4.0 x 0.44 = $3.52 | 2 x 5.5 x 0.44 = $4.84 | under $5 |
| First mesh: 4 islands x 5.6 h + 1 judge x 2 h (ASSUMPTION) / hard 4 x 7.5 h + 1 x 4 h | 5 | $9.86 + $0.88 = $10.74 | $13.20 + $1.76 = $14.96 | under $100/run |
| Full 6-node: + rollout replica 5.6 h / 7.5 h | 6 | $13.20 | $18.26 | under $100/run |
| Worst case 6 nodes x 7.5 h | 6 | n/a | $19.80 | under $100/run, $500/day |
3090 High ($0.20/h) would cut these by 0.20/0.44 = 0.45x, but 3090 throughput is UNKNOWN.
Storage (R2) cost not included; LoRA adapters are small (10.2 M params each, about 20 MB bf16).

## 6. Blockers (all open)
1. Working Salad org API key for alloyscape (both box keys 404; WINK job 401).
2. GHCR pull token for private szl-train-pinned / szl-eval-pinned.
3. Durable sink: R2 bucket + scoped credential (preferred; no HF token on hosts).
4. Image digest: league image with vLLM 0.34.0 does not exist yet (UNKNOWN); mesh worker needs the queue worker or a plain long-running entrypoint plus sink client.
5. PHI rows: 2,857 rows (khipu-structure-sft-v3) flagged not-for-release. Proposal: mesh uses a PHI-free pool = mix v1.1 minus those rows = 67,253 rows (counted). Other Khipu sources (khipu-yachay-research-v0 1,256, khipu-scholars-sft-v2 770) stay, so Khipu is still in the mix. Clean league pool rebuild NOT_RUN.
6. Sealed probes, dev_v3 salt, heldout cycle-1 kept off Community.
7. Code/data delivery channel into containers (overlay image or private fetch).
8. Mesh exchange code (manifest chain, coordinator verifier) not written; no draft PR (plan only, push nothing).
9. YUH 2 ledger claim row before each launch; Saywa launches.

## 7. Named-yes lines for Stephen
- "Yes, create a private Cloudflare R2 bucket as the mesh sink, with a scoped credential I enter myself; no HF token on Salad nodes."
- "Yes, build a PHI-free league pool from mix v1.1 minus the 2,857 khipu-structure-sft-v3 rows (67,253 rows) for Salad Community mesh runs."
- "Yes, keep sealed probes, the dev_v3 salt and heldout cycle-1 off Salad Community; cross-island tournaments rank on dev_v3 only."
- "Yes, launch hamutaq-mesh-pilot-salad4090-r1: 2 Salad RTX 4090 High league islands, expected 4.0 h / $3.52, hard stop 5.5 h / $4.84."
- "Yes, launch hamutaq-mesh-salad4090-r1: 4 league islands + 1 judge replica on Salad RTX 4090 High, expected about $10.74, hard stop about $14.96."
- Keys: Stephen adds a new Salad org key and GHCR pull token himself through the secure form.

## 8. Update Dec 3 2026, ~8:30 PM ET: Stephen's approval, the R2 sink, and the PHI-free pool
Stephen's card answer, verbatim: "Yes: create a private Cloudflare R2 bucket as the mesh sink, with a scoped credential I enter myself and no HF token on Salad nodes; build a PHI-free league pool from mix v1.1 minus the 2,857 khipu-structure-sft-v3 rows (67,253 rows) for Salad Community mesh runs; keep sealed probes, the dev_v3 salt and heldout cycle-1 off Salad Community, with cross-island tournaments ranked on dev_v3 only. No launch yet."

### Durable sink: R2 bucket `szl-mesh-sink` (created)
- Cloudflare account: `d2d4084c615189c795286ea5eaec2229` ("Stephenlutar2@gmail.com's Account"), the only account the connector sees; prior estate notes treat it as the SZL account.
- Created 2026-12-04 01:29 UTC = Dec 3 8:29 PM ET, location ENAM, Standard, jurisdiction default. Bucket id a5181b85e7e54dcab7ffeb37f20ad500.
- Private: r2.dev managed domain **enabled: false**; custom domains: **none**; objects: **0** (nothing uploaded).
- Other buckets in the account (untouched): szl-mesh-artifacts, szl-model-artifacts, szl-platform-db-backups, szl-release-artifacts.
- No API token or access key was created. Stephen creates the scoped credential himself.

Stephen's steps for the scoped credential (Cloudflare dashboard):
1. Sign in at dash.cloudflare.com and pick the account.
2. Open Storage & databases, then R2, then Overview.
3. In Account Details, click Manage next to API Tokens.
4. Click Create Account API token (stays valid if a user leaves the account).
5. Name it, e.g. `szl-mesh-sink-rw`.
6. Under Permissions, choose **Object Read & Write**.
7. Under bucket scope, choose **Apply to specific buckets only** and select **szl-mesh-sink** only.
8. Optional: set a TTL/expiry instead of Forever.
9. Click Create Account API Token.
10. Copy the Access Key ID and Secret Access Key into his own secret store. The secret is shown only once. Do not paste them in chat.
11. S3 endpoint: `https://d2d4084c615189c795286ea5eaec2229.r2.cloudflarestorage.com`.

### PHI-free pool (built locally, uploaded nowhere)
- File: `/workspace/estate/training-data-census-2026-11-27/mix/szl-mesh-pool-phi-free-v1.jsonl`
- Rows: **67,253** (70,110 input minus 2,857 dropped khipu-structure-sft-v3 rows). Matches the approved figure.
- sha256: `b456524d5de69b9a6bd3821e997b2ede386b5fa4d1c0187d8d066b8bdd7932cf` (v1, SUPERSEDED by v1.1 `61367db4…`; see section 9)
- Roles: sft 48,472; cpt_text 17,868; rl_prompt 752; dpo 161. Sources: 75.
- Build receipt: `mix/szl-mesh-pool-phi-free-v1.build-receipt.json` (sha256 166b442d…a57e). Script: `gpu-mesh-2026-11-27/pool/build_phi_free_pool.py`.
- Other PHI/not-for-release flags in kept rows: none at row-flag level. Amaru ASSETS.csv marks `lutar-axioms-sft-v1` (160 rows, no row flags) USE-WITH-CONDITIONS with a card-level clinical/PHI-review mention; kept, listed for Stephen/Amaru.
- Absence checks (prompt level): receipt dev split 1,120: 0 exact prompt, 0 row-hash matches (13-gram hits are shared templates). Sealed probes v1/v2 (124): 0 exact, 0 n-gram. dev_v3 salt: string absent. heldout cycle-1 (100): 0 exact, 0 n-gram.
- Caveat: dev_v3 (the approved ranking set) overlaps the pool: 151 of 355 dev_v3 prompts appear verbatim (governed-grounded-sft-v1 80, unified-corpus-v2 70, frontier-mix-v6-rebalanced 1). Remove them from the pool or from dev_v3 before using dev_v3 to rank islands.

## 9. Update Dec 14 2026, ~7:45 PM ET: pool pin v1.1 (YUH)
- **Current pool pin: v1.1.** File `/workspace/estate/training-data-census-2026-11-27/mix/szl-mesh-pool-phi-free-v1.1.jsonl`, **67,102 rows**, sha256 `61367db4fa4977f907494c9b945f5ab44643a706f7d419eaa90dd2dcc3bffa92` (re-hashed on the box Dec 14 2026).
- v1 (`b456524d…`, 67,253 rows, section 8) is **superseded**; coordinators reject manifests whose `pool_sha256` is not v1.1.
- Exchange code: `exchange/szl_mesh_exchange.py` (draft PR to szl-holdings/szl-mesh) pins `POOL_SHA256_V1_1` and enforces it in `check_policy`/`pull`.
- Still open: the dev_v3 near-duplicate decision (remove from pool or from dev_v3) needs Stephen's call before any mesh run.
