import os, json, subprocess, datetime, urllib.request
os.chdir('C:/SZL')
NL = chr(10)
def log(m):
    with open('ops55_v19s_run.log','a',encoding='utf-8') as f:
        f.write(datetime.datetime.now(datetime.timezone.utc).strftime('%H:%M:%S') + ' ' + m + NL)
def gh(args):
    r = subprocess.run(['gh'] + args, capture_output=True, text=True, timeout=45)
    return r.returncode, r.stdout, r.stderr
log('v19s census v2 start (code-search based)')
repos = []
page = 1
while page <= 10:
    rc, o, e = gh(['api','orgs/szl-holdings/repos?per_page=100&page=%d' % page,'--jq','[.[] | {name, archived, private, default_branch, pushed_at}]'])
    if rc != 0:
        log('repos page %d ERR %s' % (page, e[:120])); break
    arr = json.loads(o)
    if not arr: break
    repos += arr
    page += 1
log('repos listed=%d' % len(repos))
has = set()
page = 1
while page <= 5:
    rc, o, e = gh(['api','search/code?q=org:szl-holdings+filename:SECURITY.md&per_page=100&page=%d' % page,'--jq','[.items[] | .repository.name] | unique'])
    if rc != 0:
        log('codesearch page %d ERR %s' % (page, e[:150])); break
    arr = json.loads(o)
    if not arr: break
    has.update(arr)
    page += 1
log('repos_with_security_md=%d' % len(has))
names = set(r['name'] for r in repos)
without = sorted(names - has)
archived_without = sorted(r['name'] for r in repos if r['name'] in without and r['archived'])
active_without = sorted(r['name'] for r in repos if r['name'] in without and not r['archived'])
cen = {'total': len(repos), 'with_security_md': len(has & names), 'without_security_md': without, 'archived_total': sum(1 for r in repos if r['archived']), 'archived_without_security_md': archived_without, 'active_without_security_md': active_without, 'not_in_org_list': sorted(has - names)}
rc, o, e = gh(['api','search/issues?q=org:szl-holdings+type:pr+SECURITY.md&per_page=100','--jq','{total_count, items: [.items[] | {repo: .repository_url, number, title, state}]}'])
cen['prs_search_all'] = o.strip() if rc==0 else 'ERR '+e[:150]
rc, o, e = gh(['api','search/issues?q=org:szl-holdings+type:pr+SECURITY.md+is:closed&per_page=20','--jq','{total_count, items: [.items[] | {repo: .repository_url, number, title, state, merged: (.pull_request.merged_at != null)}]}'])
cen['prs_search_closed'] = o.strip() if rc==0 else 'ERR '+e[:150]
prs = {}
for repo, num in {'szl-constellation-staging': 2, 'szl-pref-arena-private': 3}.items():
    rc, o, e = gh(['api','repos/szl-holdings/%s/pulls/%d' % (repo, num),'--jq','{state, merged: .merged, head_sha: .head.sha, title}'])
    prs[repo] = o.strip() if rc==0 else 'ERR '+e[:120]
    rc, o, e = gh(['api','repos/szl-holdings/%s/pulls/%d' % (repo, num),'--jq','.head.sha'])
    sha = o.strip()
    rc, o, e = gh(['api','repos/szl-holdings/%s/commits/%s/check-runs?per_page=100' % (repo, sha),'--jq','{total_count}'])
    prs[repo + '_check_runs'] = o.strip() if rc==0 else 'ERR '+e[:120]
cen['our_prs'] = prs
rc, o, e = gh(['api','rate_limit','--jq','.resources.core.remaining'])
cen['gh_core_remaining'] = o.strip()
try:
    with urllib.request.urlopen('http://127.0.0.1:11434/api/ps', timeout=20) as r:
        cen['ollama_ps'] = r.read().decode('utf-8','replace')[:600]
except Exception as ex:
    cen['ollama_ps'] = 'ERR ' + repr(ex)
with open('ops55_v19s_census.json','w',encoding='utf-8') as f:
    json.dump(cen, f, ensure_ascii=False, indent=1)
log('v19s census v2 done')
