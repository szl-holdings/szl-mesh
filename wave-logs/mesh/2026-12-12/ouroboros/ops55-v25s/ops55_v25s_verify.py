import os, json, re, socket, subprocess, urllib.request, datetime
os.chdir('C:/SZL')
NL = chr(10)
JWT = re.compile(r'eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}')
def scrub(s): return JWT.sub('<JWT>', s)
def log(m):
    with open('ops55_v25s_run.log','a',encoding='utf-8') as f:
        f.write(datetime.datetime.now(datetime.timezone.utc).strftime('%H:%M:%S') + ' ' + scrub(m) + NL)
log('v25s operational verify of blackwell start')
res = {}
# 1. HTTPS probe jupyter endpoint
try:
    req = urllib.request.Request('https://jupyter-zaguxuqbem.gobrev.dev', headers={'User-Agent':'szl-ops55-probe/1.0'})
    with urllib.request.urlopen(req, timeout=20) as r:
        res['jupyter'] = {'status': r.status, 'final_url': r.url, 'snippet': r.read(150).decode('utf-8','replace')[:120]}
except Exception as e:
    res['jupyter'] = {'error': repr(e)[:160]}
log('jupyter -> ' + json.dumps(res['jupyter'])[:120])
# 2. SSH TCP banner on 16816
try:
    s = socket.create_connection(('global.prd.ga.run.brev.nvidia.com', 16816), timeout=15)
    s.settimeout(10)
    banner = s.recv(64).decode('utf-8','replace').strip()
    s.close()
    res['ssh_banner'] = banner
except Exception as e:
    res['ssh_banner'] = 'ERR ' + repr(e)[:120]
log('ssh_banner=' + res['ssh_banner'][:60])
# 3. ssh keys present (names only)
sshdir = os.path.expanduser('~/.ssh')
res['ssh_keys'] = sorted(os.path.basename(f) for f in os.listdir(sshdir) if f.endswith('.pub')) if os.path.isdir(sshdir) else []
log('ssh_keys=' + json.dumps(res['ssh_keys']))
# 4. read-only SSH exec: nvidia-smi + uptime (only if key auth works)
if res['ssh_keys']:
    key = os.path.join(sshdir, [f for f in res['ssh_keys'] if f.endswith('.pub')][0].replace('.pub',''))
    cmd = ['ssh','-i',key,'-p','16816','-o','StrictHostKeyChecking=no','-o','UserKnownHostsFile=C:/SZL/ops55_v25s_known_hosts','-o','ConnectTimeout=15','-o','BatchMode=yes','root@global.prd.ga.run.brev.nvidia.com','nvidia-smi --query-gpu=name,memory.total,memory.used,utilization.gpu --format=csv,noheader; uptime']
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
    out = scrub(r.stdout)
    res['ssh_exec_rc'] = r.returncode
    res['ssh_exec_out'] = out[:600]
    res['ssh_exec_err'] = scrub(r.stderr)[:200]
    log('ssh_exec rc=%d out=%s' % (r.returncode, out[:100].replace(NL,' ')))
else:
    res['ssh_exec_rc'] = 'no keys'
    log('ssh_exec skipped: no keys')
json.dump(res, open('ops55_v25s_blackwell_verify.json','w',encoding='utf-8'), indent=1)
log('verify banked')
