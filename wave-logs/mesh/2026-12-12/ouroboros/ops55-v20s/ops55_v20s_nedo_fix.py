import os, json, hashlib, re, subprocess, datetime, base64
os.chdir('C:/SZL')
NL = chr(10)
def log(m):
    with open('ops55_v20s_run.log','a',encoding='utf-8') as f:
        f.write(datetime.datetime.now(datetime.timezone.utc).strftime('%H:%M:%S') + ' ' + m + NL)
def gh(args, inp=None):
    cmd = ['gh'] + args
    if inp:
        cmd += ['--input', inp]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    return r.returncode, r.stdout, r.stderr
log('v20s nedo fix start (tolerant parse of banked kimi gen)')
raw = open('ops55_v20s_kimi_gen.json',encoding='utf-8').read()
o = json.loads(raw)
resp = o['response']
kn = 'SZL-KIMI-OPS55-V20-20261212-1165F9'
fixed = re.sub(r'([{,])([A-Za-z_][A-Za-z0-9_]*)\s*:', r'\1"\2":', resp)
try:
    d = json.loads(fixed)
    content = d.get('content'); echo = d.get('nonce') == kn
except Exception as e:
    log('tolerant parse fail ' + repr(e)[:100])
    content, echo = None, False
if not content:
    i = resp.find('content:')
    j = resp.find('}', i)
    content = json.loads('"' + resp[i+8:j].strip().rstrip(',') + '"') if i >= 0 else None
    echo = kn in resp
log('fix parse content=%s echo=%s' % (str(bool(content)), str(echo)))
ok = bool(content) and echo and content.lstrip().startswith('#') and 'ulnerab' in content.lower() and 400 < len(content) < 8000
log('content ok=%s len=%s' % (str(ok), str(len(content) if content else 0)))
if not ok:
    raise SystemExit(2)
repo = 'szl-nedo'
branch = 'chore/security-md-ops55'
rc, o, e = gh(['api','repos/szl-holdings/%s' % repo,'--jq','.default_branch'])
db = o.strip()
rc, o, e = gh(['api','repos/szl-holdings/%s/git/refs/heads/%s' % (repo, db),'--jq','.object.sha'])
base_sha = o.strip()
with open('tmp_ref.json','w',encoding='utf-8') as f:
    json.dump({'ref': 'refs/heads/' + branch, 'sha': base_sha}, f)
rc, o, e = gh(['api','-X','POST','repos/szl-holdings/%s/git/refs' % repo,'--input','tmp_ref.json'])
os.remove('tmp_ref.json')
if rc != 0 and 'already exists' not in e and 'Reference already exists' not in e:
    log('REF CREATE FAIL ' + e[:200])
    raise SystemExit(3)
log('branch ready from %s (%s)' % (db, base_sha[:12]))
b64 = base64.b64encode(content.encode('utf-8')).decode('ascii')
with open('tmp_put.json','w',encoding='utf-8') as f:
    json.dump({'message': 'chore: add SECURITY.md (ops55 rollout)', 'content': b64, 'branch': branch}, f)
rc, o, e = gh(['api','-X','PUT','repos/szl-holdings/%s/contents/SECURITY.md' % repo,'--input','tmp_put.json','--jq','.commit.sha'])
os.remove('tmp_put.json')
if rc != 0:
    log('PUT FAIL ' + e[:200])
    raise SystemExit(4)
commit_sha = o.strip()
log('put ok commit=%s' % commit_sha[:12])
prbody = 'Adds SECURITY.md from the ops55 estate rollout (Kimi workhorse, nonce ' + kn + '). Census ops55-v19s: 258 repos, 164 with SECURITY.md; per-repo contents re-check ops55-v20s found szl-nedo the only active repo still missing SECURITY.md. No code changes. Merge stays owner-gated. Receipts: szl-holdings/szl-mesh wave-logs/mesh/2026-12-12/ouroboros/ops55-v19s/ and ops55-v20s/.'
with open('tmp_pr.json','w',encoding='utf-8') as f:
    json.dump({'title': 'chore: add SECURITY.md (ops55 rollout)', 'head': branch, 'base': db, 'body': prbody}, f, ensure_ascii=False)
rc, o, e = gh(['api','-X','POST','repos/szl-holdings/%s/pulls' % repo,'--input','tmp_pr.json','--jq','{number, html_url, state}'])
os.remove('tmp_pr.json')
if rc != 0:
    log('PR FAIL ' + e[:200])
    raise SystemExit(5)
pr = o.strip()
log('PR filed ' + pr)
with open('ops55_v20s_pr.json','w',encoding='utf-8') as f:
    json.dump({'repo': repo, 'branch': branch, 'base': db, 'commit': commit_sha, 'pr': pr, 'kimi_nonce': kn, 'content_sha256': hashlib.sha256(content.encode('utf-8')).hexdigest(), 'content_len': len(content)}, f, ensure_ascii=False, indent=1)
log('v20s nedo PR done')
