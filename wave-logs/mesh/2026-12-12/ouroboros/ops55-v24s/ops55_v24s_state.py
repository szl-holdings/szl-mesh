import os, json, re, subprocess, datetime, secrets, glob, urllib.request
os.chdir('C:/SZL')
NL = chr(10)
JWT = re.compile(r'eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}')
def scrub(s): return JWT.sub('<JWT-REDACTED>', s)
def log(m):
    with open('ops55_v24s_run.log','a',encoding='utf-8') as f:
        f.write(datetime.datetime.now(datetime.timezone.utc).strftime('%H:%M:%S') + ' ' + scrub(m) + NL)
def run(cmd, timeout=120):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return r.returncode, r.stdout, r.stderr
def gh(args, inp=None):
    cmd = ['gh'] + args
    if inp: cmd += ['--input', inp]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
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
log('v24s start (brev: wire up all, make another stack IF needed)')
st = {}
# boolean scan for any BREV key material on Windows side (names/booleans only)
rc, o, e = run(['powershell','-NoProfile','-Command','[bool](([Environment]::GetEnvironmentVariables("User") | Out-String) -match "BREV") + [bool](([Environment]::GetEnvironmentVariables("Machine") | Out-String) -match "BREV")'], timeout=60)
st['win_env_brev_hit'] = o.strip()
log('win_env_brev_hit=' + st['win_env_brev_hit'])
hits = []
for pat in ['C:/SZL/*brev*', 'C:/SZL/.env*', os.path.expanduser('~') + '/.brev*']:
    for p in glob.glob(pat):
        hits.append(os.path.basename(p))
st['brevish_files'] = hits[:10]
log('brevish_files=' + json.dumps(hits[:10]))
# repo secret names (any org) containing BREV
rc, o, e = gh(['api','orgs/szl-holdings/actions/secrets?per_page=100','--jq','[.secrets[].name]'])
names = json.loads(o) if rc == 0 else []
st['gh_secret_names'] = [n for n in names if 'BREV' in n.upper() or 'NVIDIA' in n.upper()]
log('gh brev/nvidia secret names=' + json.dumps(st['gh_secret_names']))
# WSL auth re-check (login shell)
rc, o, e = run(['wsl','-d','Ubuntu','bash','-lc','echo has_key=$([ -n "$BREV_API_KEY" ] && echo yes || echo no); ls $HOME/.brev 2>/dev/null | tr "\n" ","'], timeout=90)
st['wsl_auth'] = scrub(o.strip())
log('wsl_auth=' + st['wsl_auth'].replace(NL,' '))
st['brev_version'] = 'v0.6.337 (wired v23s)'
st['console_url'] = 'https://brev.nvidia.com/org/org-3F4SQqzKA3fTOQwkPVFVRWFig4r/environments'
st['stacks_created'] = 0
st['stack_decision'] = 'NO stack created: (a) no auth on device yet (owner login/API key pending in the open Edge console), (b) need not established for THIS org — estate GPU need (v4 re-baseline 80k MiB preflight) is already covered by sibling-wired Brev server blackwell in org zaguxuqbem; box remains fail-closed (21,304 < 61,440 floor, no fire). Owner named-yes "make another stack if we need it" is conditional; condition not met, so $0 spend.'
json.dump(st, open('ops55_v24s_brev_state.json','w',encoding='utf-8'), indent=1)
log('state banked')
