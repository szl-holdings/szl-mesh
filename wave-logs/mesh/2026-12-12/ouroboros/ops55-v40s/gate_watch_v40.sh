#!/bin/bash
# gate watch v40s - logs gate state every 60s; fires launcher ONLY when manifest==FIRE_ARMED and gates green
LANE=/home/ubuntu/szl_estate_lane/r30b_run
mkdir -p "$LANE"
LOG="$LANE/gate_watch_v40.log"
i=0
while [ $i -lt 720 ]; do
  FREE=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | head -1)
  UTIL=$(nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits | head -1)
  APPS=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | tr "\n" ",")
  SFT=$(pgrep -fc entrypoints.sft || true)
  ST=$(python3 -c "import json;print(json.load(open('$LANE/run_manifest_v40.json'))['status'])" 2>/dev/null)
  COMPETE=0; for p in $APPS; do case ",$p," in *,987,|*,996,) ;; *) COMPETE=1;; esac; done
  V=RED; if [ "$ST" = "FIRE_ARMED" ] && [ "${FREE:-0}" -ge 45000 ] && [ "${UTIL:-100}" -lt 5 ] && [ "$COMPETE" -eq 0 ] && [ "${SFT:-1}" -eq 0 ] && [ ! -e "$LANE/FIRE_LOCK" ]; then V=READY; fi
  echo "$(date -u +%FT%TZ) status=$ST free=$FREE util=$UTIL compete=$COMPETE sft=$SFT -> $V" >> "$LOG"
  if [ "$V" = "READY" ]; then bash "$LANE/launch_r30b_v40.sh" >> "$LOG" 2>&1; exit 0; fi
  i=$((i+1)); sleep 60
done
echo "$(date -u +%FT%TZ) watch timeout" >> "$LOG"
