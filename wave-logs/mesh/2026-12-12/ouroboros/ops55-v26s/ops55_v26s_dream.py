import json, subprocess, time, hashlib, os
LOG = open('C:/SZL/ops55_v26s_run.log', 'a', buffering=1)
def log(s):
    LOG.write(s + '\n')
log('v26s dream lap start ' + time.strftime('%H:%M:%S'))
ESTATE = """SZL Holdings estate state (2026-12-12): GitHub org szl-holdings 258 repos, wave-logs receipt mesh on szl-mesh main (blob-SHA exact readback doctrine, receipts BEFORE ledger); HF SZLHOLDINGS wave-logs reachable; Brev instance 'blackwell' RTX PRO 6000 96GB idle (~97,252 MiB free, 0% util, $9.14/hr owner-started, SSH wired, nanolize 1.0 installed, survives stop/start); a11oy governed-AI flagship at a-11-oy.com; spec-decode router szl-specdecode with receipted RCCP planner work; x402 + PyPI + Cloudflare monetization directive standing; fail-closed doctrine everywhere (0 check runs = NO-CI, never green); owner-gated: merges, secrets, spend, frontier fire/promotion, rung-3 evals; ~$999.89 Brev credits; box GPU fail-closed below 61,440 MiB free floor. Sibling seats run concurrent laps (zero-stomp)."""
PROMPT_TMPL = """You are a visionary systems architect in a "dream together" session for the SZL Holdings estate. Nonce: {nonce}
Your FIRST character of your response must be { and your ENTIRE response must be one JSON object, no preamble, no markdown fences.
Schema: {{"nonce": "<echo the nonce exactly>", "session": "dream", "ideas": [{{"title": str, "one_liner": str, "why_now": str, "first_step": str, "effort": "S|M|L|XL", "risk": str}}]}}
Generate exactly 6 ideas for THINGS NO ONE HAS DREAMED OF for this estate: bold, novel, concrete proposals that combine the estate's real assets above (96GB idle Blackwell, 258-repo governed estate, receipt mesh, x402/PyPI/Cloudflare monetization) in ways no mainstream lab ships. Each idea must be buildable by a solo owner with one GPU box, respect fail-closed doctrine, and name a concrete first step. Avoid anything requiring spend beyond the existing instance, mergers you cannot do, or secret access. Be specific (name repos/mechanisms), not generic.
Estate context: """ + ESTATE + """
Nonce: {nonce}
"""
def call_ollama(model, nonce):
    prompt = PROMPT_TMPL.replace('{nonce}', nonce)
    body = json.dumps({"model": model, "stream": False, "options": {"temperature": 0.9, "num_predict": 4096}, "prompt": prompt})
    p = subprocess.run(['curl', '-s', '-m', '600', 'http://127.0.0.1:11434/api/generate', '-d', body], capture_output=True, text=True)
    try:
        data = json.loads(p.stdout)
    except Exception as e:
        return {'error': 'parse', 'raw_head': p.stdout[:300]}
    resp = data.get('response', '')
    i = resp.find('{')
    if i < 0:
        return {'error': 'no_json', 'raw_head': resp[:300]}
    try:
        obj = json.loads(resp[i:])
    except Exception:
        # tolerant: try progressively trimmed
        obj = None
        for cut in range(len(resp), i, -200):
            try:
                obj = json.loads(resp[i:cut]); break
            except Exception:
                continue
        if obj is None:
            return {'error': 'json_fail', 'raw_head': resp[i:i+300]}
    obj['_echo_ok'] = (obj.get('nonce') == nonce)
    obj['_evals'] = data.get('eval_count')
    obj['_secs'] = round(data.get('total_duration', 0)/1e9, 1)
    return obj

KIMI_NONCE = 'SZL-KIMI-OPS55-V26-DREAM-20261212-' + hashlib.md5(b'kimi-v26').hexdigest()[:6].upper()
NEMO_NONCE = 'SZL-NEMO-OPS55-V26-DREAM-20261212-' + hashlib.md5(b'nemo-v26').hexdigest()[:6].upper()
log('kimi nonce ' + KIMI_NONCE)
log('nemo nonce ' + NEMO_NONCE)
for name, model, nonce in [('kimi', 'kimi-k3.1-pro:cloud', KIMI_NONCE), ('nemo', 'nemotron-3-ultra:cloud', NEMO_NONCE)]:
    log('calling ' + name + ' ...')
    t0 = time.time()
    r = call_ollama(model, nonce)
    dt = round(time.time() - t0, 1)
    if 'error' in r:
        log(name + ' ERROR ' + r['error'] + ' ' + r.get('raw_head', '')[:200])
        json.dump({'error': r['error'], 'nonce': nonce}, open('C:/SZL/ops55_v26s_' + name + '_dream.json', 'w'))
        continue
    n = len(r.get('ideas', []))
    log(name + ' done secs=' + str(dt) + ' ideas=' + str(n) + ' echo_ok=' + str(r['_echo_ok']) + ' evals=' + str(r.get('_evals')))
    json.dump(r, open('C:/SZL/ops55_v26s_' + name + '_dream.json', 'w'), indent=1)
    for idea in r.get('ideas', []):
        log('  IDEA [' + name + '] ' + str(idea.get('title')) + ' :: ' + str(idea.get('one_liner'))[:140])
log('v26s dream calls done')
