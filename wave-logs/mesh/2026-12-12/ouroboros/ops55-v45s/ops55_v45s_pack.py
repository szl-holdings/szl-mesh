import json, hashlib, base64, subprocess, os
BASE = 'C:/SZL/ops55_v45s/'
LOG = open(BASE + 'ops55_v45s_push.log', 'a', buffering=1)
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
ARTS = ['ops55_v45s_addendum.md','brev_v45.txt','ops55_v45s_pack.py']
DEST = 'wave-logs/mesh/2026-12-12/ouroboros/ops55-v45s/'
rc, out, err = gh('GET', 'repos/szl-holdings/szl-mesh/git/ref/heads/main')
head = json.loads(out)['object']['sha']; log('head ' + head)
rc, out, err = gh('GET', 'repos/szl-holdings/szl-mesh/git/commits/' + head)
base_tree = json.loads(out)['tree']['sha']
entries = []; hashes = {}
for a in ARTS:
    p = BASE + a
    if not os.path.exists(p): log('SKIP ' + a); continue
    sha, b64 = blob_sha(p)
    rc, out, err = gh('POST', 'repos/szl-holdings/szl-mesh/git/blobs', {'content': b64, 'encoding': 'base64'})
    got = json.loads(out)['sha']
    hashes[a] = {'expected': sha, 'github': got, 'exact': sha == got}
    entries.append({'path': DEST + a, 'mode': '100644', 'type': 'blob', 'sha': got})
sha, b64 = blob_sha(BASE + 'ops55_v45s_push.log')
rc, out, err = gh('POST', 'repos/szl-holdings/szl-mesh/git/blobs', {'content': b64, 'encoding': 'base64'})
got = json.loads(out)['sha']
hashes['ops55_v45s_push.log'] = {'expected': sha, 'github': got, 'exact': sha == got}
entries.append({'path': DEST + 'ops55_v45s_push.log', 'mode': '100644', 'type': 'blob', 'sha': got})
rc, out, err = gh('POST', 'repos/szl-holdings/szl-mesh/git/trees', {'base_tree': base_tree, 'tree': entries})
tree = json.loads(out)['sha']
rc, out, err = gh('POST', 'repos/szl-holdings/szl-mesh/git/commits', {'message': 'ops55-v45s: watcher restarted pid 428140 after silent death, gate RED sibling r62 eval 413406, r30b ARMED, spend $0 (2026-12-13)', 'tree': tree, 'parents': [head]})
commit = json.loads(out)['sha']; log('commit ' + commit)
rc, out, err = gh('PATCH', 'repos/szl-holdings/szl-mesh/git/refs/heads/main', {'sha': commit, 'force': False})
log('patched rc=' + str(rc))
json.dump({'commit': commit, 'all_exact': all(v['exact'] for v in hashes.values())}, open(BASE + 'ops55_v45s_receipt.json', 'w'), indent=1)
print('commit=' + commit + ' all_exact=' + str(all(v['exact'] for v in hashes.values())))
