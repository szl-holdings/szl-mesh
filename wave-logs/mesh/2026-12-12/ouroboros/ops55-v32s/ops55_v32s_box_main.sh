#!/bin/bash
set -u
export PATH="$HOME/.local/bin:$PATH"
cd ~/szl_ops55/v27s
{
echo "v32s chain-verify start $(date -u +%Y-%m-%dT%H:%M:%SZ)"
nvidia-smi --query-gpu=memory.free,utilization.gpu --format=csv,noheader
} >> run.log 2>&1
cat > manifest_v32s.json <<'MEOF'
{
 "base": "https://raw.githubusercontent.com/szl-holdings/szl-mesh/main/wave-logs/mesh/2026-12-12/ouroboros/ops55-v31s/",
 "files": {
  "ops55_v31s_addendum.md": "af7d0330c093d1adf59f19d81eec5828441f4be3",
  "ops55_v31s_probe.log": "06b68fa498108cd9915551ce50eebb104ceead6f",
  "ops55_v31s_box_run.log": "417781a926891ea5dd9a8a2908c5069820a0cf2d",
  "ops55_v31s_verify_results.json": "7b1062e6f510cb8b63aabe23c09ea38868394a0e",
  "ops55_v31s_manifest.json": "4eac78b037d4251880b55de91c449961656b665b",
  "ops55_v31s_box_main.sh": "c1bf9631da4680c1cfca62d12bcbfcd76a94eb12",
  "ops55_v31s_pack.py": "b2af3b2b566c6b7751fc5923767e69c7d6286593",
  "ops55_v31s_hashes.json": "0d8df476e507d1b213199dbb6b68a02e7199df64",
  "ops55_v31s_push.log": "4fc88a5bbe8087ce251cbffa363cc9b6a2346c9d"
 }
}
MEOF
python3 szl_receipt_verify.py manifest_v32s.json verify_results_v32s.json 2>&1 | tee -a run.log
sha256sum manifest_v32s.json verify_results_v32s.json 2>/dev/null | tee -a run.log
echo "v32s chain-verify done $(date -u +%Y-%m-%dT%H:%M:%SZ)" | tee -a run.log
tail -15 run.log
