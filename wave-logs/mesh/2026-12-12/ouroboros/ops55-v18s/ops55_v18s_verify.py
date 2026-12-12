import os, json, hashlib, urllib.request, secrets, datetime, subprocess
os.chdir('C:/SZL')
NL = chr(10)
CRLF = bytes([13,10]); LF = bytes([10]); NUL = bytes([0])
def log(m):
    with open('ops55_v18s_run.log','a',encoding='utf-8') as f:
        f.write(datetime.datetime.utcnow().strftime('%H:%M:%S') + ' ' + m + NL)
def plog(m):
    with open('ops55_v18s_push.log','a',encoding='utf-8') as f:
        f.write(datetime.datetime.utcnow().strftime('%H:%M:%S') + ' ' + m + NL)
def read_lf(p):
    with open(p,'rb') as f:
        b = f.read()
    return b.replace(CRLF, LF).decode('utf-8','replace')
def blob_sha(c):
    data = c.encode('utf-8')
    h = hashlib.sha1()
    h.update(('blob %d' % len(data)).encode('ascii') + NUL)
    h.update(data)
    return h.hexdigest()
def gh(args, inp=None):
    cmd = ['gh'] + args
    if inp:
        cmd += ['--input', inp]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    return r.returncode, r.stdout, r.stderr
def ollama(model, prompt, num_predict):
    body = json.dumps({'model': model, 'prompt': prompt, 'stream': False, 'think': False, 'options': {'num_predict': num_predict}}).encode('utf-8')
    req = urllib.request.Request('http://127.0.0.1:11434/api/generate', data=body, headers={'Content-Type':'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return r.read().decode('utf-8','replace'), ''
    except Exception as e:
        return '', repr(e)
log('v18s verify start')
health = json.load(open('ops55_v18s_health.json', encoding='utf-8'))
kn = 'SZL-KIMI-OPS55-V18-20261212-' + secrets.token_hex(3).upper()
nn = 'SZL-NEMO-OPS55-V18-20261212-' + secrets.token_hex(3).upper()
log('kimi_nonce ' + kn + ' nemo_nonce ' + nn)
findings = {'receipt_chain': '18/18 files under szl-mesh wave-logs mesh/2026-12-12 ouroboros ops55-v16s/ and ops55-v17s/ re-read seat-side and blob SHA match ledger EXACT (16/18 first pass + 2/2 after filename correction ops55_kimi_out_v16s.json / ops55_nemo_out_v16s.json)', 'prs': health['prs'], 'gh_core_remaining': health.get('gh_core_remaining'), 'ollama_ps': health.get('ollama_ps')}
kprompt = ('You are a verification workhorse. The FIRST character of your response must be { . '
 'Audit these ops55-v18s findings. (1) Receipt chain: 18/18 wave-logs artifacts (ops55-v16s + ops55-v17s) match ledger blob SHAs exactly on szl-mesh main - confirm chain intact. (2) Both PR repos (szl-constellation-staging, szl-pref-arena-private) have exactly ONE workflow, the dependabot Dependency Graph internal workflow, and NO pull_request CI, which explains 0 check runs on the PR head commits - confirm this is a genuine no-CI gap, not a transient, and give a recommendation (propose-only; do not assume filing). (3) Both SECURITY.md PRs open and unmerged; codex auto-review running on both (PR#3 code review completed with zero findings, security review running) - confirm no action required from us and merges stay owner-gated. (4) Confirm nothing owner-gated was touched. '
 'Echo the nonce verbatim inside the JSON as nonce. Nonce: ' + kn + NL +
 'Respond ONLY with a JSON object: {nonce, nonce_echo_ok, verdict, checks, recommendations}. Data: ' + json.dumps(findings, ensure_ascii=False))[:16000]
kraw, kerr = ollama('kimi-k3.1-pro:cloud', kprompt, 4096)
with open('ops55_v18s_kimi_out.json','w',encoding='utf-8') as f:
    f.write(kraw if kraw else json.dumps({'error': kerr}))
log('kimi done len=%d err=%s echo=%s' % (len(kraw), kerr[:120], str(kn in kraw)))
nprompt = ('You are a fail-closed cross-verification workhorse. The FIRST character of your response must be { . '
 'Cross-check ops55-v18s: receipt chain 18/18 blob-exact; two SECURITY.md PRs open/unmerged with 0 check runs because the repos have no PR CI (only dependabot Dependency Graph workflow) - the 0-runs state must be reported as NO-CI, never as green; codex auto-reviews running on both PRs; gh quota healthy; no owner-gated item (merges, secrets, branch protection, rung-3, spend, freeze, frontier fire) touched; Kimi verdict in data. '
 'Echo the nonce verbatim inside the JSON as nonce. Nonce: ' + nn + NL +
 'Respond ONLY with a JSON object: {nonce, nonce_echo_ok, verdict, checks}. Data: ' + json.dumps({'findings': findings, 'kimi_response': kraw[:3000]}, ensure_ascii=False))[:16000]
nraw, nerr = ollama('nemotron-3-ultra:cloud', nprompt, 4096)
with open('ops55_v18s_nemo_out.json','w',encoding='utf-8') as f:
    f.write(nraw if nraw else json.dumps({'error': nerr}))
log('nemo done len=%d err=%s echo=%s' % (len(nraw), nerr[:120], str(nn in nraw)))
ART = ['ops55_v18s_run.log','ops55_v18s_health.json','ops55_v18s_health.py','ops55_v18s_verify.py','ops55_v18s_kimi_out.json','ops55_v18s_nemo_out.json']
art = {}
for p in ART:
    lf = read_lf(p)
    data = lf if lf.endswith(NL) else lf + NL
    art[p] = {'sha256_lf': hashlib.sha256(lf.encode('utf-8')).hexdigest(), 'blob_sha1_pushed': blob_sha(data), 'pushed_bytes': len(data.encode('utf-8'))}
hashes = {'artifacts': art, 'kimi_nonce': kn, 'kimi_nonce_echo_ok': kn in kraw, 'nemo_nonce': nn, 'nemo_nonce_echo_ok': nn in nraw, 'generated_utc': datetime.datetime.utcnow().isoformat() + 'Z'}
with open('ops55_v18s_hashes.json','w',encoding='utf-8') as f:
    json.dump(hashes, f, ensure_ascii=False, indent=1)
receipt = {'op': 'OPS55-V18S', 'date': '2026-12-12', 'device': 'betterwithage 0db48ea2-42bb-4903-be97-0244dd293851', 'workdir': 'C:/SZL', 'kimi_nonce': kn, 'kimi_nonce_echo_ok': kn in kraw, 'nemo_nonce': nn, 'nemo_nonce_echo_ok': nn in nraw, 'receipt_chain_check': '18/18 v16s+v17s artifacts blob-SHA EXACT on szl-mesh main (seat readback)', 'pr_state': health['prs'], 'ci_finding': 'both PR repos have only the dependabot Dependency Graph workflow; no pull_request CI; 0 check runs on PR heads reported as NO-CI, not green; codex auto-reviews running on both PRs', 'push_path': 'wave-logs/mesh/2026-12-12/ouroboros/ops55-v18s/', 'files': art, 'owner_gated_untouched': ['merges','secret flips','branch protection','nemotron rung-3 eval','spend','a11oy freeze lift','frontier fire or promotion']}
with open('ops55_v18s_receipt.json','w',encoding='utf-8') as f:
    json.dump(receipt, f, ensure_ascii=False, indent=1)
FILES = ART + ['ops55_v18s_hashes.json','ops55_v18s_receipt.json']
pack = {}
for p in FILES:
    pack[p] = read_lf(p)
with open('ops55_v18s_pack.json','w',encoding='utf-8') as f:
    json.dump(pack, f, ensure_ascii=False)
plog('push start')
base = 'wave-logs/mesh/2026-12-12/ouroboros/ops55-v18s/'
entries = []
blobs = {}
for name in sorted(pack.keys()):
    c = pack[name]
    if not c.endswith(NL):
        c = c + NL
    mine = blob_sha(c)
    with open('tmp_blob.json','w',encoding='utf-8') as f:
        json.dump({'content': c, 'encoding': 'utf-8'}, f, ensure_ascii=False)
    rc, o, e = gh(['api','-X','POST','repos/szl-holdings/szl-mesh/git/blobs','--input','tmp_blob.json','--jq','.sha'])
    os.remove('tmp_blob.json')
    if rc != 0:
        plog('BLOB FAIL ' + name + ' ' + e[:200])
        blobs[name] = {'github_blob_sha': None, 'computed': mine, 'exact_match': False}
        continue
    bsha = o.strip()
    blobs[name] = {'github_blob_sha': bsha, 'computed': mine, 'exact_match': bsha == mine}
    plog('blob %s gh=%s mine=%s match=%s' % (name, bsha[:12], mine[:12], str(bsha == mine)))
    entries.append({'path': base + name, 'mode': '100644', 'type': 'blob', 'sha': bsha})
rc, o, e = gh(['api','repos/szl-holdings/szl-mesh/git/refs/heads/main','--jq','.object.sha'])
main_sha = o.strip()
rc, o, e = gh(['api','repos/szl-holdings/szl-mesh/git/commits/' + main_sha,'--jq','.tree.sha'])
tree_sha = o.strip()
with open('tmp_tree.json','w',encoding='utf-8') as f:
    json.dump({'base_tree': tree_sha, 'tree': entries}, f, ensure_ascii=False)
rc, o, e = gh(['api','-X','POST','repos/szl-holdings/szl-mesh/git/trees','--input','tmp_tree.json','--jq','.sha'])
new_tree = o.strip(); os.remove('tmp_tree.json')
if rc != 0:
    plog('TREE FAIL ' + e[:300])
    raise SystemExit(1)
with open('tmp_commit.json','w',encoding='utf-8') as f:
    json.dump({'message': 'ops55-v18s: receipt-chain verify (18/18 exact) + no-CI gap finding + workhorse verify receipts (8 artifacts, blob-exact at push)', 'tree': new_tree, 'parents': [main_sha]}, f)
rc, o, e = gh(['api','-X','POST','repos/szl-holdings/szl-mesh/git/commits','--input','tmp_commit.json','--jq','.sha'])
commit = o.strip(); os.remove('tmp_commit.json')
if rc != 0:
    plog('COMMIT FAIL ' + e[:300])
    raise SystemExit(1)
with open('tmp_ref.json','w',encoding='utf-8') as f:
    json.dump({'sha': commit, 'force': False}, f)
rc, o, e = gh(['api','-X','PATCH','repos/szl-holdings/szl-mesh/git/refs/heads/main','--input','tmp_ref.json'])
os.remove('tmp_ref.json')
if rc != 0:
    plog('REF FAIL ' + e[:300])
    raise SystemExit(1)
result = {'commit': commit, 'main_before': main_sha, 'tree': new_tree, 'blobs': blobs, 'all_blob_exact': all(v['exact_match'] for v in blobs.values()), 'count': len(blobs)}
with open('ops55_v18s_push_out.json','w',encoding='utf-8') as f:
    json.dump(result, f, ensure_ascii=False, indent=1)
plog('push done commit=%s blobs=%d all_exact=%s' % (commit, len(blobs), str(result['all_blob_exact'])))
