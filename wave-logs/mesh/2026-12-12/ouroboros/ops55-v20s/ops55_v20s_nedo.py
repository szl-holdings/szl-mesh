import os, json, hashlib, urllib.request, secrets, datetime, subprocess, base64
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
def ollama(model, prompt, num_predict):
    body = json.dumps({'model': model, 'prompt': prompt, 'stream': False, 'think': False, 'options': {'num_predict': num_predict}}).encode('utf-8')
    req = urllib.request.Request('http://127.0.0.1:11434/api/generate', data=body, headers={'Content-Type':'application/json'})
    last = ''
    for attempt in range(2):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return r.read().decode('utf-8','replace'), ''
        except Exception as e:
            last = repr(e)
    return '', last
log('v20s nedo PR start')
kn = 'SZL-KIMI-OPS55-V20-20261212-' + secrets.token_hex(3).upper()
log('kimi_nonce ' + kn)
prompt = ('You are a content workhorse for the SZL estate. The FIRST character of your response must be { . '
 'Write a SECURITY.md for the GitHub repo szl-holdings/szl-nedo (a new estate repo seeded with README/PROVENANCE/PREREG, part of the governed-AI estate). Requirements: markdown starting with # Security Policy; a Reporting section using GitHub private vulnerability reporting for this repo with the organization approved private security channel as fallback; a Scope section (in scope: this repository and its published artifacts); a note that secrets/credentials must never be committed; NO credentials, tokens, keys, or real personal emails; concise, production-grade, consistent with other szl-holdings SECURITY.md files. '
 'Echo the nonce verbatim inside the JSON as nonce. Nonce: ' + kn + NL +
 'Respond ONLY with a JSON object: {nonce, filename, content} where filename is SECURITY.md and content is the full file text.')
raw, err = ollama('kimi-k3.1-pro:cloud', prompt, 2048)
with open('ops55_v20s_kimi_gen.json','w',encoding='utf-8') as f:
    f.write(raw if raw else json.dumps({'error': err}))
log('kimi gen len=%d err=%s echo=%s' % (len(raw), err[:120], str(kn in raw)))
content = None
try:
    o = json.loads(raw)
    content = o.get('content')
except Exception as e:
    log('parse fail ' + repr(e)[:120])
if not content:
    i = raw.find('{')
    try:
        o = json.loads(raw[i:])
        content = o.get('content')
    except Exception as e:
        log('parse2 fail ' + repr(e)[:120])
ok = bool(content) and content.lstrip().startswith('#') and 'ulnerab' in content.lower() and len(content) > 400 and len(content) < 8000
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
if rc != 0 and 'already exists' not in e:
    log('REF CREATE FAIL ' + e[:200])
    raise SystemExit(3)
log('branch ready from %s' % base_sha[:12])
b64 = base64.b64encode(content.encode('utf-8')).decode('ascii')
body = {'message': 'chore: add SECURITY.md (ops55 rollout)', 'content': b64, 'branch': branch}
with open('tmp_put.json','w',encoding='utf-8') as f:
    json.dump(body, f)
rc, o, e = gh(['api','-X','PUT','repos/szl-holdings/%s/contents/SECURITY.md' % repo,'--input','tmp_put.json','--jq','.commit.sha'])
os.remove('tmp_put.json')
if rc != 0:
    log('PUT FAIL ' + e[:200])
    raise SystemExit(4)
commit_sha = o.strip()
log('put ok commit=%s' % commit_sha[:12])
prbody = 'Adds SECURITY.md from the ops55 estate rollout (Kimi-generated, nonce ' + kn + '). Census ops55-v19s: 258 repos, 164 with SECURITY.md on default branch; per-repo contents re-check (ops55-v20s) found szl-nedo the only active repo still missing. No code changes. Merge stays owner-gated. Receipts: szl-mesh wave-logs/mesh/2026-12-12/ouroboros/ops55-v19s/ and ops55-v20s/.'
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
