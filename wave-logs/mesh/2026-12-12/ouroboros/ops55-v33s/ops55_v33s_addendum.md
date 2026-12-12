# OPS55-V33S addendum - jupyter-zaguxuqbem.gobrev.dev wiring / fully operational

- lap: OPS55-V33S, 2026-12-12 ~22:05Z, device betterwithage (dc_e8b5), workdir C:/SZL
- order (verbatim): "https://jupyter-zaguxuqbem.gobrev.dev wire utp and make sus fully oepraitonal desktoop commadner in"
- scope: verify/wire the Jupyter surface on Brev blackwell (env zaguxuqbem). No merges, no spend, no owner-gated items.

## Findings

1. PUBLIC URL via authenticated Edge (SSO session): https://jupyter-zaguxuqbem.gobrev.dev/lab -> HTTP 200, JupyterLab UI fully loaded (title "scoring.py - JupyterLab", main dock + launcher present, no login wall). OPERATIONAL.
2. PUBLIC URL unauthenticated (curl, no cookies): HTTP 403 (SSO/WAF). Fail-closed for anonymous clients. Expected.
3. DEVICE-LOCAL TUNNEL: ssh pid 52968 listening on 127.0.0.1:18888 -> box. GET / = 302, GET /lab = 200, GET /api = 200 {"version":"2.21.2"}; API routes without token = 403 Forbidden (auth enforced, fail-closed).
4. ON-BOX (SSH brev-zaguxuqbem, 2026-12-12T22:03Z): jupyter-lab --ip=0.0.0.0 --no-browser on 0.0.0.0:8888 (pid 138327); ipykernel ACTIVE (pid 143895, kernel-6d8dcae7-2f71-49c1-a9bd-5691337c2405); GPU RTX PRO 6000: 97,887 MiB total / 29,395 MiB used / 48% util / 39C. Box healthy with a live kernel.
5. CHAIN VERIFY on-box vs live main @ 8df5efd21b63c793c0dfbb79d14b790771c9d50a: ops55-v32s 9/9 blob-SHA EXACT, receipt_sha256 b4aa0d49ca0008c0ec4f18f84f0903bba4ccd6dcb4960b29117e855be08e282e.

## Verdict
Jupyter surface FULLY OPERATIONAL. Wired paths: (a) public SSO URL in an authenticated browser, (b) device-local ssh tunnel 127.0.0.1:18888, (c) box jupyter-lab directly on 0.0.0.0:8888 with a live python3 kernel. Anonymous public access is 403 fail-closed.

## Gates held
merges 0; spend $0 (no Brev create/stop/delete); no secrets printed (no tokens needed/handled); nemotron rung-3 untouched; a11oy freeze untouched; no frontier fire/promotion; PRs propose-only (szl-mesh#165 remains open/unmerged); zero-stomp on sibling lanes; receipts pushed before any ledger line.
