#!/bin/bash
set -u
W=~/szl_ops55/v27s
mkdir -p "$W"
cd "$W"
{
echo "v27s box lap start $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "host $(hostname) user $(whoami)"
nvidia-smi --query-gpu=name,memory.total,memory.free,utilization.gpu --format=csv,noheader
echo -n "nanolize: "; nanolize --version 2>&1 || echo NANOLIZE_VERSION_FAILED
} > run.log 2>&1
cat run.log
cat > szl_receipt_verify.py <<'PYEOF'
import json, hashlib, sys, urllib.request

def blob_sha(data):
    d = data.replace(b'\r\n', b'\n')
    if not d.endswith(b'\n'):
        d += b'\n'
    return hashlib.sha1(b'blob %d\0' % len(d) + d).hexdigest()

def main():
    manifest_path, out_path = sys.argv[1], sys.argv[2]
    man = json.load(open(manifest_path))
    base = man['base']
    results = {'base': base, 'files': [], 'all_exact': True}
    for name, expected in man['files'].items():
        url = base + name
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                data = r.read()
            got = blob_sha(data)
            ok = (got == expected)
            results['files'].append({'file': name, 'expected': expected, 'computed': got, 'exact': ok})
            if not ok:
                results['all_exact'] = False
        except Exception as e:
            results['files'].append({'file': name, 'expected': expected, 'error': str(e)[:120]})
            results['all_exact'] = False
    results['receipt_sha256'] = hashlib.sha256(json.dumps(results, sort_keys=True).encode()).hexdigest()
    json.dump(results, open(out_path, 'w'), indent=1)
    print('VERIFY all_exact=%s receipt_sha256=%s' % (results['all_exact'], results['receipt_sha256']))
    for f in results['files']:
        print(('PASS' if f.get('exact') else 'FAIL'), f['file'], f.get('computed', f.get('error'))[:16])

if __name__ == '__main__':
    main()
PYEOF
cat > manifest.json <<'MEOF'
{
 "base": "https://raw.githubusercontent.com/szl-holdings/szl-mesh/main/wave-logs/mesh/2026-12-12/ouroboros/ops55-v26s/",
 "files": {
  "ops55_v26s_dream.py": "abfb3247d51bb95aaf8c5c753bdb1c3868a1cf11",
  "ops55_v26s_dream_retry.py": "5b5e57106dc65354074d7c703c369bc3fdebf034",
  "ops55_v26s_dream_retry3.py": "ca7f6cb3e52b2503d5a0e12b949c99b73f8f311c",
  "ops55_v26s_estate.txt": "6358c73a55c78c7b2617064dba52f2d4090747fe",
  "ops55_v26s_nemo_dream.json": "1dd7370046abfa87b43fe12fb359d39666c1dbb2",
  "ops55_v26s_kimi_dream.json": "5bea6a9eecfa02e16483793c93e1033cd0bf4c30",
  "ops55_v26s_dream_brief.md": "f7873fc4353b7dc4259f5bf70fe8bd711197d7ff",
  "ops55_v26s_verify.py": "be0fe395d4c8f74206971cd67ddfaf90bd121dd6",
  "ops55_v26s_pack.py": "b9886da6dd5f908947f2f0e258cca13f31d3dcd9",
  "ops55_v26s_hashes.json": "d22e3c2bc0ca0f3d9dd424095dabff45cbb72ab2",
  "ops55_v26s_run.log": "813a7de8e34090a938ab8af9cd33860c2cd35806"
 }
}
MEOF
echo "manifest written"
python3 szl_receipt_verify.py manifest.json verify_results.json 2>&1 | tee -a run.log
echo "--- nanolize compile attempt (dream #1 native build) ---" >> run.log
nanolize build szl_receipt_verify.py -o szl-receipt-verify-native >> run.log 2>&1 && echo "NANOLIZE_BUILD_OK" >> run.log || echo "NANOLIZE_BUILD_FAILED_DISCLOSED rc=$?" >> run.log
ls -la >> run.log 2>&1
[ -x szl-receipt-verify-native ] && { echo "--- native binary self-test ---" >> run.log; ./szl-receipt-verify-native manifest.json verify_results_native.json 2>&1 | tee -a run.log; } || echo "native binary absent, python verifier is the operational artifact" >> run.log
sha256sum szl_receipt_verify.py verify_results.json manifest.json run.log 2>/dev/null | tee -a run.log
echo "v27s box lap done $(date -u +%Y-%m-%dT%H:%M:%SZ)" | tee -a run.log
