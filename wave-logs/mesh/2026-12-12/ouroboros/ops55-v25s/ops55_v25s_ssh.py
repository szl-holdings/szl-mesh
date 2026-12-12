import os, json, re, subprocess, datetime
os.chdir('C:/SZL')
NL = chr(10)
JWT = re.compile(r'eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}')
def scrub(s): return JWT.sub('<JWT>', s)
def log(m):
    with open('ops55_v25s_run.log','a',encoding='utf-8') as f:
        f.write(datetime.datetime.now(datetime.timezone.utc).strftime('%H:%M:%S') + ' ' + scrub(m) + NL)
key = os.path.expanduser('~/.ssh/brev_blackwell_key')
cmd = ['ssh','-i',key,'-p','16816','-o','StrictHostKeyChecking=no','-o','UserKnownHostsFile=C:/SZL/ops55_v25s_known_hosts','-o','ConnectTimeout=15','-o','BatchMode=yes','ubuntu@global.prd.ga.run.brev.nvidia.com','hostname; uptime; nvidia-smi --query-gpu=name,memory.total,memory.used,memory.free,utilization.gpu,temperature.gpu --format=csv,noheader; nvidia-smi -L']
r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
out = scrub(r.stdout)
log('ssh ubuntu rc=%d' % r.returncode)
log('out=' + out[:400].replace(NL,' | '))
res = json.load(open('ops55_v25s_blackwell_verify.json',encoding='utf-8'))
res['ssh_exec_ubuntu'] = {'rc': r.returncode, 'out': out[:800], 'err': scrub(r.stderr)[:200]}
json.dump(res, open('ops55_v25s_blackwell_verify.json','w',encoding='utf-8'), indent=1)
log('ubuntu exec banked')
