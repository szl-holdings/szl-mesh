import os, json, hashlib, urllib.request, secrets, datetime
os.chdir('C:/SZL')
NL = chr(10)
CRLF = bytes([13,10]); LF = bytes([10]); NUL = bytes([0])
LOG = 'ops55_v16s_close.log'
def log(m):
    with open(LOG,'a',encoding='utf-8') as f:
        f.write(datetime.datetime.utcnow().strftime('%H:%M:%S') + ' ' + m + NL)
log('v16s close start')
def read_lf(p):
    with open(p,'rb') as f:
        b = f.read()
    return b.replace(CRLF, LF).decode('utf-8','replace')
FILES = ['ops55_v16s_run.log','ops55_kimi_out_v16s.json','ops55_v16s_prs.json','ops55_nemo_out_v16s.json','ops55_v16s_fix4.py','ops55_v16s_close.py']
prs = json.loads(read_lf('ops55_v16s_prs.json'))
nonce = 'SZL-NEMO-OPS55-V16S-20261212-' + secrets.token_hex(3).upper()
log('nonce ' + nonce)
summary = {'gap_audit':{'payloads_receipted':71,'already_landed_on_main':47,'remaining_at_start':24,'open_duplicate_PRs_at_start':0,'bandaids':[]},'fix4_result':{'processed':24,'prs_filed':2,'archived_excluded':22},'prs':prs}
prompt = ('You are a fail-closed verification workhorse. The FIRST character of your response must be { . '
 'Audit this ops55-v16s SECURITY.md rollout result for internal consistency. Rules: all 24 remaining repos accounted exactly once as pr_filed or archived_excluded (2+22=24, no overlap, no gaps); PR numbers/urls well-formed; archived repos must not have PRs forced; zero open duplicate SECURITY.md PRs existed at start (no bandaids). '
 'Echo the nonce verbatim inside the JSON as nonce. Nonce: ' + nonce + NL + 'Data: ' + json.dumps(summary, ensure_ascii=False)[:6000] + NL +
 'Respond ONLY with a JSON object with keys nonce, nonce_echo_ok, verdict, checks.')
body = json.dumps({'model':'nemotron-3-ultra:cloud','prompt':prompt,'stream':False,'think':False,'options':{'num_predict':4096}}).encode('utf-8')
req = urllib.request.Request('http://127.0.0.1:11434/api/generate', data=body, headers={'Content-Type':'application/json'})
nemo_raw = ''; nemo_err = ''
try:
    with urllib.request.urlopen(req, timeout=240) as r:
        nemo_raw = r.read().decode('utf-8','replace')
except Exception as e:
    nemo_err = repr(e)
with open('ops55_nemo_out_v16s.json','w',encoding='utf-8') as f:
    f.write(nemo_raw if nemo_raw else json.dumps({'error': nemo_err}))
log('nemo done len=%d err=%s echo=%s' % (len(nemo_raw), nemo_err[:160], str(nonce in nemo_raw)))
art = {}
for p in FILES:
    lf = read_lf(p)
    data = (lf if lf.endswith(NL) else lf + NL).encode('utf-8')
    h = hashlib.sha1(); h.update(('blob %d' % len(data)).encode('ascii') + NUL); h.update(data)
    art[p] = {'sha256_lf': hashlib.sha256(lf.encode('utf-8')).hexdigest(), 'blob_sha1_pushed': h.hexdigest(), 'pushed_bytes': len(data)}
hashes = {'artifacts': art, 'nemo_nonce': nonce, 'nemo_nonce_echo_ok': nonce in nemo_raw, 'generated_utc': datetime.datetime.utcnow().isoformat() + 'Z'}
with open('ops55_v16s_hashes.json','w',encoding='utf-8') as f:
    json.dump(hashes, f, ensure_ascii=False, indent=1)
receipt = {'op':'OPS55-V16S','date':'2026-12-12','device':'betterwithage 0db48ea2-42bb-4903-be97-0244dd293851','workdir':'C:/SZL','kimi_nonce':'SZL-KIMI-OPS55-V16-20261212-9E51D2','nemo_nonce':nonce,'nemo_nonce_echo_ok':(nonce in nemo_raw),'gap_audit':summary['gap_audit'],'fix4':summary['fix4_result'],'prs_raw':prs,'push_path':'wave-logs/mesh/2026-12-12/ouroboros/ops55-v16s/','files':art,'note':'blob_sha1_pushed computed on LF-normalized content plus one trailing newline (push convention). run.log hashed after fix4 done line; any later drift corrected in receipt v2 with GitHub-observed blob SHA.','owner_gated_untouched':['merges','secret flips','branch protection','nemotron rung-3 eval','spend','a11oy freeze lift','frontier fire or promotion']}
with open('ops55_v16s_receipt.json','w',encoding='utf-8') as f:
    json.dump(receipt, f, ensure_ascii=False, indent=1)
pack = {}
for p in FILES + ['ops55_v16s_hashes.json','ops55_v16s_receipt.json']:
    pack[p] = read_lf(p)
with open('ops55_v16s_pack.json','w',encoding='utf-8') as f:
    json.dump(pack, f, ensure_ascii=False)
log('v16s close done files=%d nemo_echo=%s' % (len(pack), str(nonce in nemo_raw)))
