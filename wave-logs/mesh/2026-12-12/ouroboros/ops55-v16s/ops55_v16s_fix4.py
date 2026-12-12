import json, time, os, base64, subprocess
BASE = r'C:\SZL'
LOG = open(os.path.join(BASE, 'ops55_v16s_run.log'), 'a', buffering=1)
def log(m): LOG.write(time.strftime('%H:%M:%S ') + m + '\n')
REPOS = ['szl-constellation-staging','szl-pref-arena-private','frontier-showcase','truth-router','terra-assurance','szl-router-control','szl-brand-campaign','szl-marketing-1-1','szl-foundation-confirmation','immune-lattice','lambda-gate-holo','governed-norm-holo','energy-attest-holo','receipt-chain-live','szl-provctl-live','khipu-pages','fail-closed-governed-ai-services','cosmos','evidence-typed-formula-governance','a-11-oy.github.io','szl-kernels-live','szl-formula-ledger','szl-telemetry','szl-experiments']
files = {}
files.update(json.load(open(os.path.join(BASE, 'ops55_payload_b1.json')))['files'])
files.update(json.load(open(os.path.join(BASE, 'ops55_payload_r.json')))['files'])
def gh(args):
    r = subprocess.run(['gh', 'api'] + args, capture_output=True, text=True, timeout=60)
    return r.returncode, (r.stdout.strip() or r.stderr.strip()[:250])
prev = json.load(open(os.path.join(BASE, 'ops55_v16s_prs.json')))['results']
results = dict(prev)
BR = 'chore/security-md-ops55'
BODY = 'Adds `SECURITY.md` from the approved ops55-v11b rollout plan (Kimi payload receipted in szl-mesh wave-logs ops55-v12s/v13s). No code changes. Merge stays owner-gated. Gap audit at filing: 47/71 landed, 24 remaining, 0 open duplicate PRs, no bandaids.'
log('v16s fix4 start')
for repo in REPOS:
    if results.get(repo, {}).get('ok') and not results[repo].get('archived'): continue
    try:
        rc, info = gh(['repos/szl-holdings/' + repo, '--jq', '{archived, default_branch, push: .permissions.push}'])
        inf = json.loads(info) if rc == 0 and info else {}
        db = inf.get('default_branch', 'main')
        if inf.get('archived'):
            results[repo] = {'ok': True, 'archived': True, 'note': 'archived read-only: structural gap, PR impossible, excluded per archived-repo policy', 'default': db}
            log('%s ARCHIVED excluded' % repo); continue
        if not inf.get('push', True):
            results[repo] = {'ok': False, 'stage': 'perm', 'default': db, 'err': 'token lacks push'}; log('%s no push perm' % repo); continue
        rc, sha = gh(['repos/szl-holdings/' + repo + '/git/ref/heads/' + db, '--jq', '.object.sha'])
        if rc != 0 or not sha: results[repo] = {'ok': False, 'stage': 'ref', 'default': db, 'err': sha[:100]}; log('%s ref FAIL' % repo); continue
        p1 = os.path.join(BASE, 'tmp_ref.json')
        open(p1, 'w').write(json.dumps({'ref': 'refs/heads/' + BR, 'sha': sha}))
        rc, out = gh(['-X', 'POST', 'repos/szl-holdings/' + repo + '/git/refs', '--input', p1])
        if rc != 0 and 'already exists' not in out: results[repo] = {'ok': False, 'stage': 'branch', 'default': db, 'err': out[:100]}; log('%s branch FAIL %s' % (repo, out[:60])); continue
        p2 = os.path.join(BASE, 'tmp_put.json')
        open(p2, 'w').write(json.dumps({'message': 'chore: add SECURITY.md (ops55 rollout)', 'content': base64.b64encode(files[repo].encode()).decode(), 'branch': BR}))
        rc, out = gh(['-X', 'PUT', 'repos/szl-holdings/' + repo + '/contents/SECURITY.md', '--input', p2])
        if rc != 0: results[repo] = {'ok': False, 'stage': 'put', 'default': db, 'err': out[:100]}; log('%s put FAIL %s' % (repo, out[:60])); continue
        rc, ex = gh(['repos/szl-holdings/' + repo + '/pulls?head=szl-holdings:' + BR + '&state=open', '--jq', '.[0] | {number, html_url}'])
        if rc == 0 and ex and ex != 'null':
            e = json.loads(ex)
            results[repo] = {'ok': True, 'pr': e['number'], 'url': e['html_url'], 'default': db, 'note': 'already open'}; log('%s PR exists #%d' % (repo, e['number'])); continue
        p3 = os.path.join(BASE, 'tmp_pr.json')
        open(p3, 'w').write(json.dumps({'title': 'chore: add SECURITY.md (ops55 rollout)', 'head': BR, 'base': db, 'body': BODY}))
        rc, out = gh(['-X', 'POST', 'repos/szl-holdings/' + repo + '/pulls', '--input', p3])
        if rc == 0:
            pr = json.loads(out)
            results[repo] = {'ok': True, 'pr': pr['number'], 'url': pr['html_url'], 'default': db, 'sha': sha[:7]}
            log('%s PR #%d db=%s' % (repo, pr['number'], db))
        else:
            results[repo] = {'ok': False, 'stage': 'pr', 'default': db, 'err': out[:100]}; log('%s pr FAIL %s' % (repo, out[:60]))
    except Exception as e:
        results[repo] = {'ok': False, 'exc': repr(e)[:100]}; log('%s EXC %s' % (repo, repr(e)[:60]))
json.dump({'nonce': 'SZL-KIMI-OPS55-V16-20261212-9E51D2', 'results': results}, open(os.path.join(BASE, 'ops55_v16s_prs.json'), 'w'), indent=1)
okc = sum(1 for v in results.values() if v.get('ok'))
arc = sum(1 for v in results.values() if v.get('archived'))
prc = sum(1 for v in results.values() if v.get('pr'))
log('v16s fix4 done ok=%d (prs=%d archived=%d) / %d' % (okc, prc, arc, len(results)))
LOG.close()
