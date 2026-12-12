#!/bin/bash
set -u
export PATH="$HOME/.local/bin:$PATH"
cd ~/szl_ops55/v27s
{
echo "v31s chain-verify start $(date -u +%Y-%m-%dT%H:%M:%SZ)"
nvidia-smi --query-gpu=memory.free,utilization.gpu --format=csv,noheader
} >> run.log 2>&1
cat > manifest_v31s.json <<'MEOF'
{
 "base": "https://raw.githubusercontent.com/szl-holdings/szl-mesh/main/wave-logs/mesh/2026-12-12/ouroboros/ops55-v30s/",
 "files": {
  "ops55_v30s_addendum.md": "c1c5971a86115779f914f784602ba121109a3015",
  "ops55_v30s_probe.log": "6c1881f9e9159473798a12c8e6f6199812d85bbd",
  "ops55_v30s_box_run.log": "fc77fde9e433a617696e0c470d096f73a95271ba",
  "ops55_v30s_verify_results.json": "3d681ed491b221b1d00c38f72465f9fb97e0d25b",
  "ops55_v30s_manifest.json": "4401e0141f2bfd3d8b1650361845ad6f0fd91648",
  "ops55_v30s_box_main.sh": "049b6048caf21b1a4f9d38232378311d9ce9ec3d",
  "ops55_v30s_pack.py": "6977c3a3634f5192a3841db0c74a5a9cd20c420f",
  "ops55_v30s_hashes.json": "a4c3ba4b0c9c5462d9c42584872c659a181f875d",
  "ops55_v30s_push.log": "94e6e4fcde5c3f61317f85c34102aa1a6345a118"
 }
}
MEOF
python3 szl_receipt_verify.py manifest_v31s.json verify_results_v31s.json 2>&1 | tee -a run.log
sha256sum manifest_v31s.json verify_results_v31s.json 2>/dev/null | tee -a run.log
echo "v31s chain-verify done $(date -u +%Y-%m-%dT%H:%M:%SZ)" | tee -a run.log
tail -15 run.log
