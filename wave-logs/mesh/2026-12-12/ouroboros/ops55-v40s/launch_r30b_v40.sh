#!/bin/bash
# r30b_v40s launcher - FAILS CLOSED unless manifest status == FIRE_ARMED
set -uo pipefail
LANE=/home/ubuntu/szl_estate_lane/r30b_run
OUT=/opt/dlami/nvme/szl_estate_lane/r30b_run
mkdir -p "$LANE" "$OUT"
LOG="$LANE/launcher_v40.log"; echo "$(date -u +%FT%TZ) launcher start" >> "$LOG"
ST=$(python3 -c "import json;print(json.load(open('$LANE/run_manifest_v40.json'))['status'])" 2>/dev/null)
echo "$(date -u +%FT%TZ) manifest status=$ST" >> "$LOG"
if [[ "$ST" != "FIRE_ARMED" ]]; then echo "$(date -u +%FT%TZ) NOT_FIRE_ARMED - holding" >> "$LOG"; exit 0; fi
# single-writer lock
if [ -e "$LANE/FIRE_LOCK" ]; then echo "$(date -u +%FT%TZ) FIRE_LOCK present - exit" >> "$LOG"; exit 1; fi
touch "$LANE/FIRE_LOCK"
# gates
FREE=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | head -1)
UTIL=$(nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits | head -1)
APPS=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | tr "\n" ",")
SFT=$(pgrep -fc entrypoints.sft || true)
COMPETE=0; for p in $APPS; do case ",$p," in *,987,|*,996,) ;; *) COMPETE=1;; esac; done
echo "$(date -u +%FT%TZ) free=$FREE util=$UTIL apps=$APPS compete=$COMPETE sft=$SFT" >> "$LOG"
if [ "$FREE" -lt 45000 ] || [ "$UTIL" -ge 5 ] || [ "$COMPETE" -ne 0 ] || [ "$SFT" -ne 0 ]; then echo "$(date -u +%FT%TZ) GATE_RED - abort, lock released" >> "$LOG"; rm -f "$LANE/FIRE_LOCK"; exit 2; fi
# recipe guard: reject forbidden recipe
if grep -q "1e-4" "$LANE/run_manifest_v40.json" 2>/dev/null && grep -q "456" "$LANE/run_manifest_v40.json"; then echo FORBIDDEN_RECIPE >> "$LOG"; rm -f "$LANE/FIRE_LOCK"; exit 3; fi
echo "$(date -u +%FT%TZ) GATES_GREEN - staging trainer+data (smoke-first)" >> "$LOG"
cd "$OUT"
git clone --depth 1 https://github.com/szl-holdings/szl-forge.git forge 2>>"$LOG" && cd forge && git fetch --depth 1 origin 6b271f496f03665372a18fc241ad3d17be364a1a 2>>"$LOG" && git checkout 6b271f496f03665372a18fc241ad3d17be364a1a 2>>"$LOG"
echo "$(date -u +%FT%TZ) trainer pinned; next: base+dataset fetch + SMOKE per manifest sequence" >> "$LOG"
echo "$(date -u +%FT%TZ) launcher staged-phase complete (full fetch/smoke/train in next lap)" >> "$LOG"
rm -f "$LANE/FIRE_LOCK"
