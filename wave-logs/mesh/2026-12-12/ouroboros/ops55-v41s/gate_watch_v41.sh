#!/bin/bash
# gate_watch_v41 - digest-bound: fires ONLY if manifest sha256 == FIRE_DIGEST && status==FIRE_ARMED && gates green && no lock
LANE=/home/ubuntu/szl_estate_lane/r30b_run
LOG="$LANE/gate_watch_v41.log"
i=0
while [ $i -lt 1440 ]; do
  TS=$(date -u +%FT%TZ)
  CUR=$(sha256sum "$LANE/run_manifest_v40.json" 2>/dev/null | cut -d" " -f1)
  DIG=$(cat "$LANE/FIRE_DIGEST" 2>/dev/null)
  ST=$(python3 -c "import json;print(json.load(open('$LANE/run_manifest_v40.json'))['status'])" 2>/dev/null)
  FREE=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | head -1)
  UTIL=$(nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits | head -1)
  APPS=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | tr "\n" ",")
  SFT=$(pgrep -af entrypoints.sft | grep -v pgrep | grep -v "bash -c" | wc -l)
  COMPETE=0; for p in $APPS; do case ",$p," in *,987,|*,996,) ;; *) COMPETE=1;; esac; done
  V=RED; RE=""
  if [ "$CUR" != "$DIG" ]; then RE="digest_mismatch_disarmed";
  elif [ "$ST" != "FIRE_ARMED" ]; then RE="status_$ST";
  elif [ "${FREE:-0}" -lt 45000 ]; then RE="free_$FREE";
  elif [ "${UTIL:-100}" -ge 5 ]; then RE="util_$UTIL";
  elif [ "$COMPETE" -ne 0 ]; then RE="compete_apps_$APPS";
  elif [ "$SFT" -ne 0 ]; then RE="sft_$SFT";
  elif [ -e "$LANE/FIRE_LOCK" ]; then RE="lock_held";
  else V=READY; fi
  echo "$TS sha_ok=$([ "$CUR" = "$DIG" ] && echo 1 || echo 0) status=$ST free=$FREE util=$UTIL compete=$COMPETE sft=$SFT -> $V $RE" >> "$LOG"
  if [ "$V" = "READY" ]; then echo "$TS FIRING launcher" >> "$LOG"; bash "$LANE/launch_r30b_v41.sh" >> "$LOG" 2>&1; exit 0; fi
  i=$((i+1)); sleep 60
done
echo "$(date -u +%FT%TZ) watch_v41 timeout" >> "$LOG"
