import os, json, subprocess, datetime, urllib.request
os.chdir('C:/SZL')
NL = chr(10)
def log(m):
    with open('ops55_v18s_run.log','a',encoding='utf-8') as f:
        f.write(datetime.datetime.utcnow().strftime('%H:%M:%S') + ' ' + m + NL)
def gh(args):
    r = subprocess.run(['gh'] + args, capture_output=True, text=True, timeout=120)
    return r.returncode, r.stdout, r.stderr
log('v18s start')
out = {}
prnums = {'szl-constellation-staging': 2, 'szl-pref-arena-private': 3}
prs = {}
for repo, num in prnums.items():
    rc, o, e = gh(['api','repos/szl-holdings/%s/actions/workflows?per_page=100' % repo,'--jq','{total_count, workflows: [.workflows[] | {name, state, path}]}'])
    prs[repo] = {'workflows': (o.strip() if rc==0 else 'ERR '+e[:150])}
    rc, o, e = gh(['api','repos/szl-holdings/%s/pulls?state=all&per_page=20' % repo,'--jq','[.[] | {number, title, state, merged: (.merged_at != null), updated_at}]'])
    prs[repo]['recent_prs'] = (o.strip() if rc==0 else 'ERR '+e[:150])
    rc, o, e = gh(['api','repos/szl-holdings/%s/pulls/%d' % (repo, num),'--jq','.head.sha'])
    sha = o.strip()
    rc, o, e = gh(['api','repos/szl-holdings/%s/commits/%s/check-runs?per_page=100' % (repo, sha),'--jq','{total_count, check_runs: [.check_runs[] | {name, conclusion, status}]}'])
    prs[repo]['check_runs'] = (o.strip() if rc==0 else 'ERR '+e[:150])
    rc, o, e = gh(['api','repos/szl-holdings/%s/commits/%s/status' % (repo, sha),'--jq','{state, total_count}'])
    prs[repo]['combined'] = (o.strip() if rc==0 else 'ERR '+e[:150])
out['prs'] = prs
try:
    with urllib.request.urlopen('http://127.0.0.1:11434/api/ps', timeout=20) as r:
        out['ollama_ps'] = r.read().decode('utf-8','replace')[:800]
except Exception as ex:
    out['ollama_ps'] = 'ERR ' + repr(ex)
rc, o, e = gh(['api','rate_limit','--jq','.resources.core.remaining'])
out['gh_core_remaining'] = o.strip()
with open('ops55_v18s_health.json','w',encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
log('v18s health done')
