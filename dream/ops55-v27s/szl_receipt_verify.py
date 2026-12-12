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
