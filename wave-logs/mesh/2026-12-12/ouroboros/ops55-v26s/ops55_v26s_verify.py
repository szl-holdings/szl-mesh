import json, hashlib
BASE='C:/SZL/'
files=['ops55_v26s_run.log','ops55_v26s_dream.py','ops55_v26s_dream_retry.py','ops55_v26s_dream_retry3.py','ops55_v26s_estate.txt','ops55_v26s_nemo_dream.json','ops55_v26s_kimi_dream.json','ops55_v26s_dream_brief.md','ops55_v26s_verify.py','ops55_v26s_pack.py']
out={}
for f in files:
    d=open(BASE+f,'rb').read().replace(b'\r\n',b'\n')
    if not d.endswith(b'\n'): d+=b'\n'
    out[f]={'sha256':hashlib.sha256(d).hexdigest(),'blob_sha1':hashlib.sha1(b'blob %d\0'%len(d)+d).hexdigest(),'bytes':len(d)}
json.dump(out, open(BASE+'ops55_v26s_hashes.json','w'), indent=1)
print('hashes written', len(out))
