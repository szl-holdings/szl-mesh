import os, json, re, datetime
os.chdir('C:/SZL')
JWT = re.compile(r'eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}')
def scrub(s): return JWT.sub('<JWT>', s)
out = {}
out['hidden'] = [f for f in os.listdir('.') if re.match(r'^\.(kas|cookies)', f) or 'cdp' in f.lower()]
out['kas_exists'] = os.path.exists('.kas')
out['cookies_exists'] = os.path.exists('.cookies.json')
out['cdp2_exists'] = os.path.exists('cdp2.py')
if os.path.exists('brevapi2.ps1'):
    out['brevapi2'] = scrub(open('brevapi2.ps1', encoding='utf-8', errors='replace').read())[:2000]
if os.path.exists('brevapi1.ps1'):
    out['brevapi1'] = scrub(open('brevapi1.ps1', encoding='utf-8', errors='replace').read())[:1500]
json.dump(out, open('ops55_v24s_scan.json','w',encoding='utf-8'), indent=1)
print('scan done')
