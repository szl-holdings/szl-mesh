import json, subprocess, time, hashlib
LOG = open('C:/SZL/ops55_v26s_run.log', 'a', buffering=1)
def log(s): LOG.write(s + '\n')
ESTATE = open('C:/SZL/ops55_v26s_estate.txt').read()
nonce = 'SZL-KIMI-OPS55-V26-DREAM2-20261212-' + hashlib.md5(b'kimi-v26-r2').hexdigest()[:6].upper()
log('kimi retry2 nonce ' + nonce)
prompt = """You are a visionary systems architect in a "dream together" session for the SZL Holdings estate. Nonce: """ + nonce + """
Your FIRST character of your response must be { and your ENTIRE response must be one JSON object, no preamble, no markdown fences.
Schema: {"nonce": "<echo the nonce exactly>", "session": "dream", "ideas": [{"title": str, "one_liner": str, "why_now": str, "first_step": str, "effort": "S|M|L|XL", "risk": str}]}
Generate exactly 6 ideas for THINGS NO ONE HAS DREAMED OF for this estate: bold, novel, concrete proposals combining the estate's real assets in ways no mainstream lab ships. Buildable by a solo owner with one 96GB GPU box, fail-closed doctrine, concrete first step each, name real repos/mechanisms.
Estate context: """ + ESTATE + """
Nonce: """ + nonce + """
"""
body = json.dumps({"model": "kimi-k3.1-pro:cloud", "stream": False, "options": {"temperature": 0.85, "num_predict": 4096}, "prompt": prompt})
p = subprocess.run(['curl', '-s', '-m', '600', 'http://127.0.0.1:11434/api/generate', '-d', body], capture_output=True, text=True)
data = json.loads(p.stdout)
resp = data.get('response', '')
i = resp.find('{')
obj = None
if i >= 0:
    try: obj = json.loads(resp[i:])
    except Exception:
        for cut in range(len(resp), i, -200):
            try: obj = json.loads(resp[i:cut]); break
            except Exception: continue
if obj is None:
    log('kimi retry2 ERROR no_json raw=' + resp[:200])
    raise SystemExit(2)
obj['_echo_ok'] = (obj.get('nonce') == nonce)
obj['_evals'] = data.get('eval_count')
log('kimi retry2 done ideas=' + str(len(obj.get('ideas', []))) + ' echo_ok=' + str(obj['_echo_ok']) + ' evals=' + str(obj.get('_evals')))
json.dump(obj, open('C:/SZL/ops55_v26s_kimi_dream.json', 'w'), indent=1)
for idea in obj.get('ideas', []):
    log('  IDEA [kimi2] ' + str(idea.get('title')) + ' :: ' + str(idea.get('one_liner'))[:140])
log('v26s kimi retry2 done')
