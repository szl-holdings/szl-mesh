import os, json, re, urllib.request, urllib.parse
os.chdir('C:/SZL')
JWT = re.compile(r'eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}')
def scrub(s): return JWT.sub('<JWT>', s)
out = {}
def tabs():
    return json.load(urllib.request.urlopen('http://127.0.0.1:9222/json'))
import websocket
def eval_on(sel, expr):
    ws_url = None
    for t in tabs():
        if t.get('type') == 'page' and sel in t.get('url', ''):
            ws_url = t['webSocketDebuggerUrl']; break
    if not ws_url:
        for t in tabs():
            if t.get('type') == 'page':
                ws_url = t['webSocketDebuggerUrl']; break
    ws = websocket.create_connection(ws_url, timeout=30)
    i = [0]
    def send(method, params=None):
        i[0] += 1
        ws.send(json.dumps({'id': i[0], 'method': method, 'params': params or {}}))
        while True:
            m = json.loads(ws.recv())
            if m.get('id') == i[0]:
                return m
    send('Runtime.enable')
    r = send('Runtime.evaluate', {'expression': expr, 'returnByValue': True})
    ws.close()
    return r.get('result', {}).get('result', {}).get('value')
# 1. live kas token from the logged-in brev tab (used in-memory only, never printed)
tok = eval_on('brev.nvidia.com', "localStorage.getItem('kas-token') || ''")
out['kas_len_live'] = len(tok or '')
org = eval_on('brev.nvidia.com', "localStorage.getItem('brev-active-org-id')")
out['active_org'] = org
out['env_tab_title'] = eval_on('brev.nvidia.com/org', 'document.title')
# page data: environments list text snippet
txt = eval_on('brev.nvidia.com/org', "(document.body.innerText || '').slice(0, 1200)")
out['env_page_text'] = scrub(str(txt))[:1200]
# 2. REST API with live token, in-memory only
base = 'https://brevapi.us-west-2-prod.control-plane.brev.dev'
def api(path):
    req = urllib.request.Request(base + path, headers={'Authorization': 'Bearer ' + (tok or ''), 'Accept': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, r.read().decode('utf-8', 'replace')
    except Exception as e:
        return None, repr(e)[:120]
api_res = {}
for p in ['/api/organizations', '/api/me']:
    st, body = api(p)
    api_res[p] = {'status': st, 'body': scrub(body)[:900]}
out['api'] = api_res
json.dump(out, open('ops55_v25s_brev_live.json', 'w', encoding='utf-8'), indent=1)
print('v25s live scan done')
