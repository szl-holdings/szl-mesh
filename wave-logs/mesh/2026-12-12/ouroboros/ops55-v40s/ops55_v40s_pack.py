import json, hashlib, base64, subprocess, os
BASE = 'C:/SZL/ops55_v40s/'
LOG = open(BASE + 'ops55_v40s_push.log', 'a', buffering=1)
def log(s): LOG.write(s + '\n')
def blob_sha(path):
    data = open(path, 'rb').read().replace(b'\r\n', b'\n')
    if not data.endswith(b'\n'): data += b'\n'
    return hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest(), base64.b64encode(data).decode()
def gh(method, path, payload=None):
    cmd = ['gh', 'api', '--method', method, path]
    if payload is not None: cmd += ['--input', '-']
    p = subprocess.run(cmd, input=json.dumps(payload) if payload is not None else None, capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr
ARTS = ['ops55_v40s_addendum.md','kimi_v40.json','boxenv_v40.txt','recon_v40.txt','recon3_brev.txt','recon4_brev.txt','recon5_foreverhome.txt','run_manifest_v40.json','launch_r30b_v40.sh','gate_watch_v40.sh','ops55_v40s_pack.py']
DEST = 'wave-logs/mesh/2026-12-12/ouroboros/ops55-v40s/'
rc, out, err = gh('GET', 'repos/szl-holdings/szl-mesh/git/ref/heads/main')
head = json.loads(out)['object']['sha']; log('head ' + head)
rc, out, err = gh('GET', 'repos/szl-holdings/szl-mesh/git/commits/' + head)
base_tree = json.loads(out)['tree']['sha']; log('base_tree ' + base_tree)
entries = []; hashes = {}
for a in ARTS:
    p = BASE + a
    if not os.path.exists(p): log('SKIP missing ' + a); continue
    sha, b64 = blob_sha(p)
    rc, out, err = gh('POST', 'repos/szl-holdings/szl-mesh/git/blobs', {'content': b64, 'encoding': 'base64'})
    if rc != 0: log('BLOB FAIL ' + a + ' ' + err[:150]); continue
    got = json.loads(out)['sha']
    hashes[a] = {'expected': sha, 'github': got, 'exact': sha == got}
    entries.append({'path': DEST + a, 'mode': '100644', 'type': 'blob', 'sha': got})
    log('blob ' + a + ' exact=' + str(sha == got) + ' ' + got[:12])
sha, b64 = blob_sha(BASE + 'ops55_v40s_push.log')
rc, out, err = gh('POST', 'repos/szl-holdings/szl-mesh/git/blobs', {'content': b64, 'encoding': 'base64'})
got = json.loads(out)['sha']
hashes['ops55_v40s_push.log'] = {'expected': sha, 'github': got, 'exact': sha == got}
entries.append({'path': DEST + 'ops55_v40s_push.log', 'mode': '100644', 'type': 'blob', 'sha': got})
log('blob push.log LAST exact=' + str(sha == got) + ' ' + got[:12])
rc, out, err = gh('POST', 'repos/szl-holdings/szl-mesh/git/trees', {'base_tree': base_tree, 'tree': entries})
if rc != 0: log('TREE FAIL ' + err[:200]); raise SystemExit(4)
tree = json.loads(out)['sha']; log('tree ' + tree)
rc, out, err = gh('POST', 'repos/szl-holdings/szl-mesh/git/commits', {'message': 'ops55-v40s: owner names fire r30b on brev; Kimi V40S HOLD, pins resolved+staged STAGED_NOT_FIRED, watcher armed log-only, gate RED (sibling eval 239294), spend $0 (2026-12-13)', 'tree': tree, 'parents': [head]})
if rc != 0: log('COMMIT FAIL ' + err[:200]); raise SystemExit(5)
commit = json.loads(out)['sha']; log('commit ' + commit)
rc, out, err = gh('PATCH', 'repos/szl-holdings/szl-mesh/git/refs/heads/main', {'sha': commit, 'force': False})
if rc != 0: log('PATCH FAIL ' + err[:200]); raise SystemExit(6)
log('patched main -> ' + commit)
json.dump({'commit': commit, 'head': head, 'files': hashes, 'all_exact': all(v['exact'] for v in hashes.values())}, open(BASE + 'ops55_v40s_receipt.json', 'w'), indent=1)
log('receipt all_exact=' + str(all(v['exact'] for v in hashes.values())))
log('v40s pack done')
