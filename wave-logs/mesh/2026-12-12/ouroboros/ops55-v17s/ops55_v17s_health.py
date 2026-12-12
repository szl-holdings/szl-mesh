import os, json, subprocess, datetime, urllib.request, hashlib
os.chdir('C:/SZL')
NL = chr(10)
def log(m):
    with open('ops55_v17s_run.log','a',encoding='utf-8') as f:
        f.write(datetime.datetime.utcnow().strftime('%H:%M:%S') + ' ' + m + NL)
def gh(args):
    r = subprocess.run(['gh'] + args, capture_output=True, text=True, timeout=120)
    return r.returncode, r.stdout, r.stderr
log('v17s start')
out = {}
rc, o, e = gh(['api','viewer','--jq','.login'])
out['viewer'] = o.strip() if rc==0 else 'ERR '+e[:100]
rc, o, e = gh(['api','rate_limit','--jq','.resources.core.remaining'])
out['gh_core_remaining'] = o.strip() if rc==0 else 'ERR '+e[:100]
prs = [('szl-constellation-staging',2),('szl-pref-arena-private',3)]
prstate = {}
for repo, num in prs:
    rc, o, e = gh(['api','repos/szl-holdings/%s/pulls/%d' % (repo, num),'--jq','{head_sha: .head.sha, state, merged: .merged, title, head_ref: .head.ref}'])
    prstate[repo] = {'pull': (o.strip() if rc==0 else 'ERR '+e[:150])}
    rc, o, e = gh(['api','repos/szl-holdings/%s/pulls/%d' % (repo, num),'--jq','.head.sha'])
    sha = o.strip()
    rc, o, e = gh(['api','repos/szl-holdings/%s/commits/%s/status' % (repo, sha),'--jq','{state, total_count}'])
    prstate[repo]['combined_status'] = (o.strip() if rc==0 else 'ERR '+e[:150])
    rc, o, e = gh(['api','repos/szl-holdings/%s/commits/%s/check-runs?per_page=100' % (repo, sha),'--jq','{total_count, check_runs: [.check_runs[] | {name, conclusion, status}]}'])
    prstate[repo]['check_runs'] = (o.strip() if rc==0 else 'ERR '+e[:150])
    rc, o, e = gh(['pr','diff',str(num),'-R','szl-holdings/'+repo])
    with open('ops55_v17s_diff_%s_%d.diff' % (repo, num),'w',encoding='utf-8') as f:
        f.write(o if rc==0 else 'ERR '+e)
    prstate[repo]['diff_sha256'] = hashlib.sha256((o if rc==0 else 'ERR '+e).encode('utf-8')).hexdigest()
    prstate[repo]['diff_len'] = len(o)
out['prs'] = prstate
try:
    with urllib.request.urlopen('http://127.0.0.1:11434/api/ps', timeout=20) as r:
        out['ollama_ps'] = r.read().decode('utf-8','replace')[:1500]
except Exception as ex:
    out['ollama_ps'] = 'ERR ' + repr(ex)
try:
    with urllib.request.urlopen('http://127.0.0.1:11434/api/tags', timeout=20) as r:
        out['ollama_tags'] = r.read().decode('utf-8','replace')[:1500]
except Exception as ex:
    out['ollama_tags'] = 'ERR ' + repr(ex)
r = subprocess.run(['nvidia-smi','--query-gpu=memory.free,memory.total,utilization.gpu','--format=csv,noheader'], capture_output=True, text=True, timeout=60)
out['gpu_probe'] = r.stdout.strip() if r.returncode==0 else ('ERR '+r.stderr[:150])
with open('ops55_v17s_health.json','w',encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
log('v17s health done prs=%d' % len(prstate))
