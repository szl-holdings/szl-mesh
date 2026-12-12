import os, json, subprocess, datetime
os.chdir('C:/SZL')
NL = chr(10)
def log(m):
    with open('ops55_v20s_run.log','a',encoding='utf-8') as f:
        f.write(datetime.datetime.now(datetime.timezone.utc).strftime('%H:%M:%S') + ' ' + m + NL)
def gh(args):
    r = subprocess.run(['gh'] + args, capture_output=True, text=True, timeout=15)
    return r.returncode, r.stdout, r.stderr
log('v20s queue v3 start (fixed aggregation key)')
cen = json.load(open('ops55_v19s_census.json', encoding='utf-8'))
active = cen['active_without_security_md']
repos = []
page = 1
while page <= 10:
    rc, o, e = gh(['api','orgs/szl-holdings/repos?per_page=100&page=%d' % page,'--jq','[.[] | {name, archived, private, default_branch, pushed_at, size, description}]'])
    if rc != 0: break
    arr = json.loads(o)
    if not arr: break
    repos += arr
    page += 1
rmap = {r['name']: r for r in repos}
log('repos=%d active_without=%d' % (len(repos), len(active)))
queue = []
for i, name in enumerate(active):
    r = rmap.get(name, {})
    db = r.get('default_branch','main')
    rc, o, e = gh(['api','repos/szl-holdings/%s/contents/SECURITY.md?ref=%s' % (name, db),'--jq','.sha'])
    has_now = rc == 0
    rc2, o2, e2 = gh(['api','repos/szl-holdings/%s/pulls?state=open&per_page=10' % name,'--jq','length'])
    nopen = o2.strip() if rc2 == 0 else 'ERR'
    queue.append({'name': name, 'private': r.get('private'), 'pushed_at': r.get('pushed_at'), 'size': r.get('size'), 'description': (r.get('description') or '')[:120], 'security_md_on_default_now': has_now, 'open_pr_count': nopen})
out = {'active_without_count': len(active), 'security_md_now_present': [q['name'] for q in queue if q['security_md_on_default_now']], 'queue': queue}
with open('ops55_v20s_queue.json','w',encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
log('v20s queue v3 done present_now=%d' % len(out['security_md_now_present']))
