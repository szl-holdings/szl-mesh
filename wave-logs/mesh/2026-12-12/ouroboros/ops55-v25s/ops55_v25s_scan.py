import os, json
out = {}
for p in ['C:/SZL/edge_profile_copy', 'C:/SZL/edge-cdp-profile', 'C:/SZL/edge-cdp-auth']:
    out[p] = os.path.isdir(p)
out['msedge_default_profile'] = os.path.expanduser('~/AppData/Local/Microsoft/Edge/User Data')
out['default_profile_exists'] = os.path.isdir(out['msedge_default_profile'])
json.dump(out, open('C:/SZL/ops55_v25s_scan.json','w'), indent=1)
print('ok')
