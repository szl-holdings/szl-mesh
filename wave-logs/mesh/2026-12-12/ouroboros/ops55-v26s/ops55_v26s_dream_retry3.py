import json, subprocess, time, hashlib
LOG = open('C:/SZL/ops55_v26s_run.log', 'a', buffering=1)
def log(s): LOG.write(s + '\n')
ESTATE = open('C:/SZL/ops55_v26s_estate.txt').read()
nonce = 'SZL-KIMI-OPS55-V26-DREAM3-20261212-' + hashlib.md5(b'kimi-v26-r3').hexdigest()[:6].upper()
log('kimi retry3 nonce ' + nonce)
prompt = """Visionary "dream together" session for the SZL Holdings estate. Nonce: """ + nonce + """
FIRST character of your response must be { and the ENTIRE response must be one JSON object, no preamble, no fences.
Schema: {"nonce": "<echo nonce exactly>", "session": "dream", "ideas": [{"title": str, "one_liner": str, "why_now": str, "first_step": str, "effort": "S|M|L|XL", "risk": str}]}
Generate exactly 6 bold novel concrete ideas for THINGS NO ONE HAS DREAMED OF for this estate, combining its real assets in ways no mainstream lab ships; buildable by a solo owner with one 96GB GPU box under fail-closed doctrine; name real repos/mechanisms; concrete first step each.
Estate context: """ + ESTATE + """
Nonce: """ + nonce + """
"""
body = json.dumps({"model": "kimi-k3.1-pro:cloud", "stream": False, "options": {"temperature": 0.8, "num_predict": 3072}, "prompt": prompt})
p = subprocess.run(['curl', '-s', '-m', '420', 'http://127.0.0.1:11434/api/generate', '-d', body], capture_output=True, text=True)
try:
    data = json.loads(p.stdout)
except Exception:
    log('kimi retry3 ERROR http raw=' + p.stdout[:150]); raise SystemExit(2)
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
    log('kimi retry3 ERROR no_json raw=' + resp[:200]); raise SystemExit(3)
obj['_echo_ok'] = (obj.get('nonce') == nonce)
obj['_evals'] = data.get('eval_count')
log('kimi retry3 done ideas=' + str(len(obj.get('ideas', []))) + ' echo_ok=' + str(obj['_echo_ok']) + ' evals=' + str(obj.get('_evals')))
json.dump(obj, open('C:/SZL/ops55_v26s_kimi_dream.json', 'w'), indent=1)
for idea in obj.get('ideas', []):
    log('  IDEA [kimi3] ' + str(idea.get('title')) + ' :: ' + str(idea.get('one_liner'))[:140])
log('v26s kimi retry3 done')
