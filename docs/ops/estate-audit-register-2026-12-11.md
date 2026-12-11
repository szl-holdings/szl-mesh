# Estate Audit Register — 2026-12-11 (PROPOSE-ONLY, DO NOT MERGE)

**Status: OBSERVATION REGISTER, not an action plan executed.** Docs-only. Advisory source: Kimi Pro nonce `SZL-KIMI-OPS26-PARALLEL-AUDIT` (echo EXACT, 900 evals, 2026-12-11 ~11:14Z). Proposer seat: Vibe web seat via dc_e8b5 betterwithage (0db48ea2-42bb-4903-be97-0244dd293851). This seat never merges, fires, spends, or mutates CF/DNS/IAM/HF.

## 1. Purpose and doctrine

Observed vs inferred vs proposed are kept separate. Every row carries source + UTC timestamp. Unknown stays unknown. No "active/healthy/delegated" inference from readability of settings.

## 2. Snapshot and provenance (all measured 2026-12-11 ~11:08-11:12Z)

- Blackwell box @ 11:08:22Z: GPU free 11130 MiB, util 100%, 6 training/eval procs; lane_nemotron holds LAP141_ARMED_BY_OWNER + RUNG3 locks => lane gates RED; sibling automation owns the window.
- GitHub org szl-holdings: 71 open PRs, 342 open issues; page-1 (100 most-recently-pushed): 4 private, 26 archived, 0 license-null, 27 pushed since 2026-12-10; hot: platform, .github, a11oy, ouroboros, szl-cookbook, szl-trust, szl-brand, lutor-lean, vsp-otel, szl-otel-mesh. This seat's open propose-only PRs on szl-mesh: #151 (dojo-v2 rehearsal), #152 (ancestry grafting), #154 (nemotron rung3 prereg); sibling draft #153 stacked on #152.
- HF org SZLHOLDINGS: 226 models / 203 datasets / 89 spaces; wave-logs dataset live at sha `9bef4c1dca06cb8800fe0de9c7083ebdc425ee44` (last commit 2026-12-11 11:08:09Z); GGUF kernel inventory: SZL-Khipu-1.5B-GGUF, SZL-Qwen2.5-7B-Instruct-GGUF, willay-r1-GGUF, brain-navigator-r2-GGUF, chaski-GGUF, chaski-5050-GGUF, chaski-r2-GGUF, khipu-r3-GGUF.
- Cloudflare account (token file the account-level CF token file in the edge-debug slot (filename withheld from docs, gitleaks-safe), read-only use): zones a-11-oy.com ACTIVE, a11oy.net ACTIVE, szlholdings.com **PENDING** (name servers desiree/simon.ns.cloudflare.com assigned but not delegated at registrar). Zone settings readable (http3 on, brotli on, advanced_ddos on, cache aggressive, always_use_https on). `dns_records` API returned 403 => current token lacks Zone/DNS read on these zones. Public DNS: szlholdings.com still resolves to 34.111.179.208 (Google); a-11-oy.com resolves to Cloudflare (2606:4700:20::681a:eb7) and serves 200.

## 3. Normalized register

| surface | resource | observed_state | evidence (UTC) | classification | blocking_class | proposed_next_check | owner |
|---|---|---|---|---|---|---|---|
| GPU | Blackwell box | 11130 MiB free, 100% util | ssh nvidia-smi 11:08:22Z | observed | lane gates RED | re-probe next lap | automation lanes |
| GH | org szl-holdings | 71 open PRs / 342 issues, mostly propose-only owner-gated | gh api search 11:08Z | observed | none (owner merge queue) | triage count drift | owner |
| GH | szl-mesh | #151/#152/#154 open labeled propose-only; sibling draft #153 | gh api 11:08Z | observed | owner merge | owner review | owner |
| HF | SZLHOLDINGS | 226M / 203D / 89S; wave-logs sha 9bef4c1d @ 11:08Z | HfApi 11:08Z | observed | none | count drift + quota watch | seat watch |
| HF | GGUF kernels | 8 GGUF repos listed | HfApi 11:08Z | observed | no benchmark claims | receipt-bound bench only if owner fires | owner |
| CF | szlholdings.com zone | PENDING; public A still 34.111.179.208 | CF zones API + nslookup 11:12Z | observed | OWNER registrar NS delegation to desiree/simon.ns.cloudflare.com | re-check NS after owner click | owner |
| CF | DNS records API | 403 with current token | CF api 11:12Z | observed | TOKEN scope (needs Zone/DNS read; Analytics:Read bump also pending) | owner pastes least-privilege token | owner |
| CF | a-11-oy.com | ACTIVE, public resolves to CF, health 200 | CF api + nslookup + http 11:12Z | observed | none | none | n/a |

## 4. Correlation (not just inventory)

The szlholdings.com chain is: zone PENDING -> public NS/A still Google -> owner delegation absent -> DNS-records token 403. Two DISTINCT blocker classes: (a) owner-side registrar click, (b) token scope. They must not be conflated: fixing the token does not activate the zone; activating the zone does not fix the 403.

## 5. Owner-action list (nothing executed by automation)

1. Registrar: delegate szlholdings.com NS to exactly `desiree.ns.cloudflare.com` + `simon.ns.cloudflare.com` if approved; then re-read public NS and CF zone status.
2. Token: paste a least-privilege token with Zone:Read + DNS:Read (and Analytics:Read) into the usual edge-debug slot; secret values never appear in receipts.
3. Merge queue: #151/#152/#154 (+ sibling #153) remain owner-personal merges.

## 6. Fail-closed verification matrix

Every register row must carry source + timestamp; conflicting evidence blocks the affected conclusion; synthetic fixtures never validate production claims; no completeness claim beyond observed pages/scope.

## 7. Non-goals

No CF activation or DNS cutover; no PR triage/merge; no kernel execution or benchmark; no HF mutation; no incident or security certification; no license clearance inference; no gate change.

## 8. Next-lap re-audit triggers

Re-run when: PR/issue counts drift >20%, wave-logs sha changes without a known lap, CF zone status changes, public NS for szlholdings.com changes, GPU free crosses 61440 MiB, or 24h elapsed.

## Synthetic fixture

See `docs/ops/examples/estate-audit-register.synthetic.json` — all rows fake, clearly marked; cannot be mistaken for live evidence.