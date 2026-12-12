#!/bin/bash
set -u
export PATH="$HOME/.local/bin:$PATH"
W=~/szl_ops55/v27s
cd "$W"
{
echo "v28s chain-verify start $(date -u +%Y-%m-%dT%H:%M:%SZ)"
nvidia-smi --query-gpu=memory.free,utilization.gpu --format=csv,noheader
} >> run.log 2>&1
cat > manifest_v28s.json <<'MEOF'
{
 "base": "https://raw.githubusercontent.com/szl-holdings/szl-mesh/main/wave-logs/mesh/2026-12-12/ouroboros/ops55-v27s/",
 "files": {
  "ops55_v27s_addendum.md": "14c86a26841e45c82cecc0da4afe8da044c55b99",
  "ops55_v27s_receipt_verify.py": "3d88e9470b73febe05cdad5e8c73b06dadb02f60",
  "ops55_v27s_manifest.json": "e055565e15833d15a34ef8dda9c1e248bfff2027",
  "ops55_v27s_verify_results.json": "964709164630465f893e69eadd5e831109926a23",
  "ops55_v27s_box_run.log": "4e4cc6d7fba08d8612ee13e855aa65f7f7805485",
  "ops55_v27s_box_main.sh": "0509fb4a77ea6957dd4915d78285ffba786fa00b",
  "ops55_v27s_box_retry_run.sh": "3a9fd713b9d3b2cea03218af309173a7c2b930fc",
  "ops55_v27s_pack.py": "7813e0ad70adf98a9113818ab12a5989ec468374",
  "ops55_v27s_hashes.json": "a38faeef6d99d76693d1911fd53e37919628b657",
  "ops55_v27s_push.log": "5d823b0b9a9abba6e49e0e23d7b5a2a2b96caca0"
 }
}
MEOF
python3 szl_receipt_verify.py manifest_v28s.json verify_results_v28s.json 2>&1 | tee -a run.log
sha256sum manifest_v28s.json verify_results_v28s.json 2>/dev/null | tee -a run.log
echo "v28s chain-verify done $(date -u +%Y-%m-%dT%H:%M:%SZ)" | tee -a run.log
tail -20 run.log
