import os, json, re, urllib.request
os.chdir('C:/SZL')
JWT = re.compile(r'eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}')
def scrub(s): return JWT.sub('<JWT>', s)
tok = open('.kas', encoding='utf-8', errors='replace').read().strip() if os.path.exists('.kas') else ''
base = 'https://brevapi.us-west-2-prod.control-plane.brev.dev'
res = {'kas_len': len(tok)}
def get(path):
    req = urllib.request.Request(base + path, headers={'Authorization': 'Bearer ' + tok, 'Accept': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, r.read().decode('utf-8', 'replace')
    except Exception as e:
        return None, repr(e)[:200]
for p in ['/api/organizations', '/api/instances', '/api/launchables', '/api/stacks', '/api/me']:
    st, body = get(p)
    res[p] = {'status': st, 'body': scrub(body)[:1500]}
json.dump(res, open('ops55_v24s_api.json','w',encoding='utf-8'), indent=1)
print('api scan done')
