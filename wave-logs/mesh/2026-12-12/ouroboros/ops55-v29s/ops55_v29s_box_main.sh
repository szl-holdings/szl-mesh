#!/bin/bash
set -u
export PATH="$HOME/.local/bin:$PATH"
cd ~/szl_ops55/v27s
{
echo "v29s chain-verify start $(date -u +%Y-%m-%dT%H:%M:%SZ)"
nvidia-smi --query-gpu=memory.free,utilization.gpu --format=csv,noheader
} >> run.log 2>&1
cat > manifest_v29s.json <<'MEOF'
{
 "base": "https://raw.githubusercontent.com/szl-holdings/szl-mesh/main/wave-logs/mesh/2026-12-12/ouroboros/ops55-v28s/",
 "files": {
  "ops55_v28s_addendum.md": "9b7921170ab8a5905963a31155cc024070365e2d",
  "ops55_v28s_probe_prs.log": "e11b35616e6a29fd7aef1b31689f894019502efd",
  "ops55_v28s_probe_wf.log": "722acc2b56fa9f1c0f25712abb971c46c336dc97",
  "ops55_v28s_probe1.log": "43307d977e368578438521477bbf19d1268b0fff",
  "ops55_v28s_box_health.log": "aaa3eaa35d26ce2760acf0d734076c868184178d",
  "ops55_v28s_box_run.log": "49ed0c322a2493453cc6c8dced08faa742d9e330",
  "ops55_v28s_verify_results.json": "445a805221208058f3ca3d639811e56bc67f9fe0",
  "ops55_v28s_manifest.json": "fea50cd11440c249f46181dc4f3197357745d044",
  "ops55_v28s_box_main.sh": "726a549b8a846b7e6af29e5f27e849b88da4e7c5",
  "ops55_v28s_pack.py": "6bb0e51c9833bca991e0e58732f87680de0b6693",
  "ops55_v28s_hashes.json": "e9f95ff63b7269dbf35afa95d2d38cec8522ffed",
  "ops55_v28s_push.log": "a675228e5f85dc3b035aa8fdabba44e35a4db1a7"
 }
}
MEOF
python3 szl_receipt_verify.py manifest_v29s.json verify_results_v29s.json 2>&1 | tee -a run.log
sha256sum manifest_v29s.json verify_results_v29s.json 2>/dev/null | tee -a run.log
echo "v29s chain-verify done $(date -u +%Y-%m-%dT%H:%M:%SZ)" | tee -a run.log
tail -18 run.log
