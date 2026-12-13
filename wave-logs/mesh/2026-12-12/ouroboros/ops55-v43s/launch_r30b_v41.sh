#!/bin/bash
# launch_r30b_v41c - venv python, --repo-type dataset, frac+1, gate re-check before smoke AND before rung
set -uo pipefail
LANE=/home/ubuntu/szl_estate_lane/r30b_run
RUN=/opt/dlami/nvme/szl_estate_lane/r30b_run/runs/r30b_v41s_$(date -u +%Y%m%dT%H%M%SZ)
LOG="$LANE/launch_v41.log"
say(){ echo "$(date -u +%FT%TZ) $*" >> "$LOG"; }
gates_ok(){
  local FREE UTIL COMPETE SFT p A
  FREE=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | head -1)
  UTIL=$(nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits | head -1)
  COMPETE=0
  while read -r p; do case "$p" in 987|996) ;; *) COMPETE=1;; esac; done < <(nvidia-smi --query-compute-apps=pid --format=csv,noheader 2>/dev/null)
  while read -r p; do A=$(ps -o args= -p "$p" 2>/dev/null); case "$A" in *train_szl*|*train_wave*|*phase_learn*|*eval_gate*) COMPETE=1;; esac; done < <(nvidia-smi --query-compute-apps=pid --format=csv,noheader 2>/dev/null)
  SFT=$(pgrep -af entrypoints.sft | grep -v pgrep | grep -v "bash -c" | wc -l)
  say "gates free=$FREE util=$UTIL compete=$COMPETE sft=$SFT"
  [ "${FREE:-0}" -ge 45000 ] && [ "${UTIL:-100}" -lt 5 ] && [ "$COMPETE" -eq 0 ] && [ "$SFT" -eq 0 ]
}
say "launcher v41c start RUN=$RUN"
CUR=$(sha256sum "$LANE/run_manifest_v40.json" | cut -d" " -f1); DIG=$(cat "$LANE/FIRE_DIGEST" 2>/dev/null)
if [ "$CUR" != "$DIG" ]; then say "ABORT digest mismatch"; exit 1; fi
python3 - "$LANE/run_manifest_v40.json" >> "$LOG" 2>&1 << "PYEOF" || { say "ABORT manifest invalid"; exit 1; }
import json,sys
m=json.load(open(sys.argv[1]))
assert m["rung"].startswith("r30b") and "brev" in m["venue"] and m["status"]=="FIRE_ARMED"
r=m["locked_recipe"]; assert r["ft_lr"]==5e-6 and r["max_steps"]==250
assert "1e-4" not in json.dumps(r) and "456" not in json.dumps(r)
assert "6b271f496f03665372a18fc241ad3d17be364a1a" in m["pins"]["trainer"]
print("MANIFEST_OK")
PYEOF
if ! mkdir "$LANE/FIRE_LOCK" 2>/dev/null; then say "ABORT lock held"; exit 1; fi
trap 'rm -rf "$LANE/FIRE_LOCK"' EXIT
gates_ok || { say "ABORT gates RED at entry"; exit 2; }
mkdir -p "$RUN" && cd "$RUN"
git clone --quiet https://github.com/szl-holdings/szl-forge.git forge 2>>"$LOG"
(cd forge && git fetch --quiet --depth 1 origin 6b271f496f03665372a18fc241ad3d17be364a1a 2>>"$LOG" && git checkout -q 6b271f496f03665372a18fc241ad3d17be364a1a 2>>"$LOG")
GOT=$(cd forge && git rev-parse HEAD); if [ "$GOT" != "6b271f496f03665372a18fc241ad3d17be364a1a" ]; then say "ABORT trainer pin $GOT"; exit 1; fi
say "forge pinned $GOT"
export HF_HOME="$RUN/hf"
huggingface-cli download SZLHOLDINGS/frontier-mix-v6-rebalanced --repo-type dataset --revision 13ea16866f0437c574e1f93a29f1d39facc219d5 --local-dir "$RUN/data/main" >>"$LOG" 2>&1 || say "WARN main mix rc=$?"
huggingface-cli download SZLHOLDINGS/szl-frontier-sft-mix-v4 --repo-type dataset --revision 33836e6f7bb89d0ec5c9e41f3ddf69d586ac5b28 --local-dir "$RUN/data/topup" >>"$LOG" 2>&1 || say "WARN topup rc=$?"
huggingface-cli download Qwen/Qwen3.5-9B --include "*.safetensors" "config.json" "tokenizer*" --local-dir "$RUN/base" >>"$LOG" 2>&1 || say "WARN base rc=$?"
python3 - "$RUN" >> "$LOG" 2>&1 << "PYEOF" || { say "ABORT mixture"; exit 1; }
import json,sys,glob,hashlib
run=sys.argv[1]
main=[l for f in glob.glob(run+"/data/main/**/*.jsonl",recursive=True)+glob.glob(run+"/data/main/**/*.json",recursive=True) for l in open(f,encoding="utf-8") if l.strip()]
top=[l for f in glob.glob(run+"/data/topup/**/*.jsonl",recursive=True)+glob.glob(run+"/data/topup/**/*.json",recursive=True) for l in open(f,encoding="utf-8") if l.strip()]
if not main or not top: print("MIX_FAIL empty"); sys.exit(1)
need=int(0.15*len(main)/0.85)+1
sel=(top*((need//max(1,len(top)))+1))[:need]
mix=main+sel
open(run+"/data/mix.jsonl","w",encoding="utf-8").writelines(mix)
frac=len(sel)/len(mix)
h=hashlib.sha256(open(run+"/data/mix.jsonl","rb").read()).hexdigest()
ok=frac>=0.15
json.dump({"main_rows":len(main),"topup_rows":len(sel),"total":len(mix),"topup_fraction":frac,"mix_sha256":h,"abstention_topup_ok":ok},open(run+"/data/mix_manifest.json","w"),indent=1)
print("MIX_OK frac=%.4f"%frac if ok else "MIX_FAIL frac=%.4f"%frac)
sys.exit(0 if ok else 1)
PYEOF
gates_ok || { say "ABORT gates RED pre-smoke"; exit 2; }
PY=/home/ubuntu/.venv/bin/python; [ -x "$PY" ] || PY=python3
say "using python $PY"; $PY -c "import torch;print('torch',torch.__version__,torch.cuda.is_available())" >> "$LOG" 2>&1
$PY - "$RUN" "$PY" >> "$LOG" 2>&1 << "PYEOF"
import json,sys,os,subprocess,datetime
run=sys.argv[1]; py=sys.argv[2]
rec={"smoke_utc":datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),"run":run,"py":py,"checks":{},"pass":True}
def ck(k,ok,detail=""): rec["checks"][k]={"ok":bool(ok),"detail":str(detail)[:400]}; rec["pass"]=rec["pass"] and bool(ok)
env=os.path.join(run,"forge")
r=subprocess.run([py,"-c","import torch;print(torch.__version__,torch.cuda.is_available())"],capture_output=True,text=True,cwd=env)
ck("imports",r.returncode==0 and "True" in r.stdout,r.stdout.strip()[-150:]+r.stderr[-150:])
mm=json.load(open(run+"/data/mix_manifest.json")); ck("mix",mm["abstention_topup_ok"],mm)
cfg={"base_model":run+"/base","data":run+"/data/mix.jsonl","ft_lr":5e-6,"max_steps":1,"smoke":True,"out":run+"/smoke_ckpt"}
json.dump(cfg,open(run+"/smoke_config.json","w"))
cands=[[py,"train_szl.py","--config",run+"/smoke_config.json"],[py,"training/train_wave.py","--config",run+"/smoke_config.json"]]
done=False
for c in cands:
    try: rr=subprocess.run(c,capture_output=True,text=True,cwd=env,timeout=900)
    except Exception as e: rr=type("R",(),{"returncode":9,"stdout":"","stderr":repr(e)})()
    ck("smoke_train_"+c[1], rr.returncode==0, (rr.stdout[-250:]+rr.stderr[-250:]))
    if rr.returncode==0: done=True; break
ck("smoke_any_entrypoint",done)
ck("ckpt_written", os.path.isdir(run+"/smoke_ckpt") and len(os.listdir(run+"/smoke_ckpt"))>0)
rec["smoke_green"]=rec["pass"]
json.dump(rec,open(run+"/smoke_receipt.json","w"),indent=1)
print("SMOKE_GREEN" if rec["pass"] else "SMOKE_FAIL")
PYEOF
gates_ok || { say "ABORT gates RED post-smoke"; exit 2; }
if $PY -c "import json,sys;sys.exit(0 if json.load(open('$RUN/smoke_receipt.json'))['pass'] else 1)" 2>/dev/null; then
  say "SMOKE_GREEN -> 250-step rung"
  python3 - "$RUN" << "PYEOF"
import json,sys
run=sys.argv[1]
c=json.load(open(run+"/smoke_config.json"))
c["max_steps"]=250; c["smoke"]=False; c["out"]=run+"/rung_ckpt"
json.dump(c,open(run+"/rung_config.json","w"),indent=1)
PYEOF
  gates_ok || { say "ABORT gates RED pre-rung"; exit 2; }
  nohup $PY train_szl.py --config "$RUN/rung_config.json" > "$RUN/train_r30b.log" 2>&1 < /dev/null &
  TPID=$!; echo "$TPID" > "$RUN/train.pid"; say "rung launched pid=$TPID"
else
  say "SMOKE_FAIL - rung NOT fired; see $RUN/smoke_receipt.json"
fi
say "launcher v41c end"
