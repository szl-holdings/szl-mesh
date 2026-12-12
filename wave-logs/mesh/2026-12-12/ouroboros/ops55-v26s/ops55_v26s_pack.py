import json, hashlib, base64, subprocess, os, time
BASE = 'C:/SZL/'
LOGP = BASE + 'ops55_v26s_push.log'
LOG = open(LOGP, 'a', buffering=1)
def log(s): LOG.write(s + '\n')
def blob_sha(path):
    data = open(path, 'rb').read().replace(b'\r\n', b'\n')
    if not data.endswith(b'\n'): data += b'\n'
    h = hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest()
    return h, base64.b64encode(data).decode()
def gh(method, path, payload=None):
    cmd = ['gh', 'api', '--method', method, path]
    if payload is not None:
        cmd += ['--input', '-']
    p = subprocess.run(cmd, input=json.dumps(payload) if payload is not None else None, capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr
ARTS = ['ops55_v26s_dream.py','ops55_v26s_dream_retry.py','ops55_v26s_dream_retry3.py','ops55_v26s_estate.txt','ops55_v26s_nemo_dream.json','ops55_v26s_kimi_dream.json','ops55_v26s_dream_brief.md','ops55_v26s_verify.py','ops55_v26s_pack.py','ops55_v26s_hashes.json']
DEST = 'wave-logs/mesh/2026-12-12/ouroboros/ops55-v26s/'
rc, out, err = gh('GET', 'repos/szl-holdings/szl-mesh/git/ref/heads/main')
head = json.loads(out)['object']['sha']
log('head ' + head)
rc, out, err = gh('GET', 'repos/szl-holdings/szl-mesh/git/commits/' + head)
base_tree = json.loads(out)['tree']['sha']
log('base_tree ' + base_tree)
entries = []
hashes = {}
for a in ARTS:
    p = BASE + a
    if not os.path.exists(p):
        log('SKIP missing ' + a); continue
    sha, b64 = blob_sha(p)
    rc, out, err = gh('POST', 'repos/szl-holdings/szl-mesh/git/blobs', {'content': b64, 'encoding': 'base64'})
    if rc != 0:
        log('BLOB FAIL ' + a + ' ' + err[:150]); continue
    got = json.loads(out)['sha']
    hashes[a] = {'expected': sha, 'github': got, 'exact': sha == got}
    entries.append({'path': DEST + a, 'mode': '100644', 'type': 'blob', 'sha': got})
    log('blob ' + a + ' exact=' + str(sha == got) + ' ' + got[:12])
sha, b64 = blob_sha(BASE + 'ops55_v26s_run.log')
rc, out, err = gh('POST', 'repos/szl-holdings/szl-mesh/git/blobs', {'content': b64, 'encoding': 'base64'})
got = json.loads(out)['sha']
hashes['ops55_v26s_run.log'] = {'expected': sha, 'github': got, 'exact': sha == got}
entries.append({'path': DEST + 'ops55_v26s_run.log', 'mode': '100644', 'type': 'blob', 'sha': got})
log('blob run.log LAST exact=' + str(sha == got) + ' ' + got[:12])

rc, out, err = gh('POST', 'repos/szl-holdings/szl-mesh/git/trees', {'base_tree': base_tree, 'tree': entries})
if rc != 0:
    log('TREE FAIL ' + err[:200]); raise SystemExit(4)
tree = json.loads(out)['sha']
log('tree ' + tree)
rc, out, err = gh('POST', 'repos/szl-holdings/szl-mesh/git/commits', {'message': 'ops55-v26s dream-together lap receipts (2026-12-12)', 'tree': tree, 'parents': [head]})
if rc != 0:
    log('COMMIT FAIL ' + err[:200]); raise SystemExit(5)
commit = json.loads(out)['sha']
log('commit ' + commit)
rc, out, err = gh('PATCH', 'repos/szl-holdings/szl-mesh/git/refs/heads/main', {'sha': commit, 'force': False})
if rc != 0:
    log('PATCH FAIL ' + err[:200]); raise SystemExit(6)
log('patched main -> ' + commit)
json.dump({'commit': commit, 'head': head, 'files': hashes, 'all_exact': all(v['exact'] for v in hashes.values())}, open(BASE + 'ops55_v26s_receipt.json', 'w'), indent=1)
log('receipt written all_exact=' + str(all(v['exact'] for v in hashes.values())))
log('v26s pack done')
