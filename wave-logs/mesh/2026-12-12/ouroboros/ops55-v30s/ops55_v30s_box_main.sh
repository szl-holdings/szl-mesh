#!/bin/bash
set -u
export PATH="$HOME/.local/bin:$PATH"
cd ~/szl_ops55/v27s
{
echo "v30s chain-verify start $(date -u +%Y-%m-%dT%H:%M:%SZ)"
nvidia-smi --query-gpu=memory.free,utilization.gpu --format=csv,noheader
} >> run.log 2>&1
cat > manifest_v30s.json <<'MEOF'
{
 "base": "https://raw.githubusercontent.com/szl-holdings/szl-mesh/main/wave-logs/mesh/2026-12-12/ouroboros/ops55-v29s/",
 "files": {
  "ops55_v29s_addendum.md": "ffac561bd812dfb640c5aa86f4859c91fc5c16b2",
  "ops55_v29s_probe.log": "e4b4723f2cb6ac14236787f32cd8c45c454acde5",
  "ops55_v29s_box_run.log": "e69a877f81be7a6f8a60757f513af20ec37ef718",
  "ops55_v29s_verify_results.json": "d765d9e8aa9b7d9111c84f6b721fe04ebfd8b648",
  "ops55_v29s_manifest.json": "c78af44d1755ad20c2014d06894d5c0481909301",
  "ops55_v29s_box_main.sh": "a6378abebe779064bc7a37852e36deb65eea9fe1",
  "ops55_v29s_pack.py": "ae53272a674449b4d84bd44f6ca851f47a7272cb",
  "ops55_v29s_hashes.json": "0f88fa4a12a181a92101f080ddc488735e562364",
  "ops55_v29s_push.log": "ab9c0cb65fb8a90f512e31254ae800f167a35e2d"
 }
}
MEOF
python3 szl_receipt_verify.py manifest_v30s.json verify_results_v30s.json 2>&1 | tee -a run.log
sha256sum manifest_v30s.json verify_results_v30s.json 2>/dev/null | tee -a run.log
echo "v30s chain-verify done $(date -u +%Y-%m-%dT%H:%M:%SZ)" | tee -a run.log
tail -16 run.log
