#!/bin/bash
# gate.sh - fail-closed launcher for the r62 rung lane on forever-home (LAP254)
set -uo pipefail
ROOT="$HOME/szl_prod"
LANE="$ROOT/lane"
ST="$ROOT/state"
LOG="$ROOT/logs/gate.log"
mkdir -p "$ST" "$ROOT/logs" "$ROOT/receipts"
say() { echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] $*" >> "$LOG"; }

exec 9>"$ST/gate.lock"
flock -n 9 || { say "REFUSE lock: another gate run holds the lock"; exit 0; }
[ -f "$ST/rung_done" ] && { say "idle: rung_done marker present"; exit 0; }

MIX="$ROOT/data/r62_paired_factual_trap_v3.jsonl"
MIX_SHA=9c7786f4cd0899b448247035ab16481aa17d614c58e84c183855fa3f15f87e0d
BASE="$ROOT/models/Qwen3.5-9B"
PY="$ROOT/venv/bin/python"
CHASSIS="$LANE/phase_learn.py"
GO="$LANE/R62_OWNER_GO"

[ -f "$CHASSIS" ] || { say "REFUSE artifact: chassis missing"; exit 3; }
[ -f "$BASE/config.json" ] || { say "REFUSE artifact: base weights missing"; exit 3; }
have=$(sha256sum "$MIX" | awk '{print $1}')
[ "$have" = "$MIX_SHA" ] || { say "REFUSE mix_sha: $have != $MIX_SHA"; exit 3; }
[ -f "$GO" ] || { say "REFUSE owner_named_yes: no owner-go file at $GO"; exit 3; }

memline=$(nvidia-smi --query-gpu=memory.total,memory.used --format=csv,noheader,nounits | head -1)
total=$(echo "$memline" | cut -d, -f1 | tr -dc '0-9')
used=$(echo "$memline" | cut -d, -f2 | tr -dc '0-9')
free=$(( total - used ))
util=$(nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits | head -1 | tr -dc '0-9')
[ "$free" -ge 61440 ] || { say "REFUSE floor: free $free MiB vs floor 61440 (used $used/$total)"; exit 3; }
[ "$util" -lt 5 ] || { say "REFUSE quiet: util $util pct vs under 5"; exit 3; }

sib=$(pgrep -af 'phase_learn|train_r|train_wave|eval_gate|entrypoints.sft' | grep -v gate.sh | grep -v pgrep | wc -l)
[ "$sib" -eq 0 ] || { say "REFUSE no_sibling_trainer: $sib sibling process(es)"; exit 3; }

dfree=$(df -BG --output=avail / | tail -1 | tr -dc '0-9')
[ "$dfree" -ge 20 ] || { say "REFUSE disk: $dfree G free vs floor 20 G"; exit 3; }

TS=$(date -u +%Y%m%dT%H%M%SZ)
OUT="$ROOT/runs/rungF_$TS"
say "FIRE rung F: mix v3 pinned, out $OUT, free $free MiB, util $util pct, disk $dfree G"
"$PY" "$CHASSIS" --mix "$MIX" --mix-sha "$MIX_SHA" --base "$BASE" --out "$OUT" --owner-go "$GO" --named-yes "LAP254-forever-home-rungF-mixv3" --reps 2 --seed 6201 >> "$ROOT/logs/rungF_$TS.log" 2>&1
rc=$?
say "phase_learn rc=$rc out=$OUT"
if [ "$rc" -eq 0 ]; then
  echo "$TS rc=$rc out=$OUT" > "$ST/rung_done"
  say "rung F training complete; grading is a separate stage and is not automatic"
else
  say "rung F FAILED rc=$rc (no marker written, next tick retries)"
fi
exit 0
