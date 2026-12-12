import os, json, re, datetime
os.chdir('C:/SZL')
NL = chr(10)
lines = open('ops55_v20s_run.log', encoding='utf-8').read().split(NL)
pat = re.compile(r'^\d\d:\d\d:\d\d repo (\d+)/59 (\S+) has_now=(True|False) open=(\S+)$')
seen = {}
for ln in lines:
    m = pat.match(ln.strip())
    if m:
        seen[m.group(2)] = {'name': m.group(2), 'security_md_on_default_now': m.group(3) == 'True', 'open_pr_count': m.group(4)}
cen = json.load(open('ops55_v19s_census.json', encoding='utf-8'))
active = cen['active_without_security_md']
queue = []
for name in active:
    q = seen.get(name, {'name': name, 'security_md_on_default_now': None, 'open_pr_count': 'UNKNOWN'})
    queue.append(q)
out = {'source': 'ops55_v20s_run.log v2 per-repo pass (contents API per repo, 15s timeouts)', 'active_without_count': len(active), 'security_md_now_present': [q['name'] for q in queue if q.get('security_md_on_default_now') is True], 'still_missing': [q['name'] for q in queue if q.get('security_md_on_default_now') is False], 'unresolved': [q['name'] for q in queue if q.get('security_md_on_default_now') is None], 'queue': queue}
with open('ops55_v20s_queue.json','w',encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
with open('ops55_v20s_run.log','a',encoding='utf-8') as f:
    f.write(datetime.datetime.now(datetime.timezone.utc).strftime('%H:%M:%S') + ' v20s queue rebuilt from log: present=%d missing=%d unresolved=%d' % (len(out['security_md_now_present']), len(out['still_missing']), len(out['unresolved'])) + NL)
