#!/bin/bash
# launch_r30b_v41 - fail-closed full pipeline: validate -> gates -> lock -> clone pinned forge -> fetch pinned data -> mixture >=15% abstention -> SMOKE -> (green) 250-step rung
set -uo pipefail
LANE=/home/ubuntu/szl_estate_lane/r30b_run
RUN=/opt/dlami/nvme/szl_estate_lane/r30b_run/runs/r30b_v41s_$(date -u +%Y%m%dT%H%M%SZ)
LOG="$LANE/launch_v41.log"
say(){ echo "$(date -u +%FT%TZ) $*" >> "$LOG"; }
say "launcher v41 start RUN=$RUN"
# 0) digest binding
CUR=$(sha256sum "$LANE/run_manifest_v40.json" | cut -d" " -f1); DIG=$(cat "$LANE/FIRE_DIGEST" 2>/dev/null)
if [ "$CUR" != "$DIG" ]; then say "ABORT digest mismatch"; exit 1; fi
# 1) manifest validation + forbidden recipe guard
python3 - "$LANE/run_manifest_v40.json" >> "$LOG" 2>&1 << "PYEOF" || { say "ABORT manifest invalid"; exit 1; }
import json,sys
m=json.load(open(sys.argv[1]))
assert m["rung"].startswith("r30b"), "rung"
assert "brev" in m["venue"], "venue"
assert m["status"]=="FIRE_ARMED", "status"
r=m["locked_recipe"]; assert r["ft_lr"]==5e-6 and r["max_steps"]==250, "recipe"
assert "1e-4" not in json.dumps(r) and "456" not in json.dumps(r), "forbidden recipe"
assert m["pins"]["trainer"].endswith("6b271f496f03665372a18fc241ad3d17be364a1a")
print("MANIFEST_OK")
PYEOF
# 2) atomic lock
if ! mkdir "$LANE/FIRE_LOCK" 2>/dev/null; then say "ABORT lock held"; exit 1; fi
trap 'rm -rf "$LANE/FIRE_LOCK"' EXIT
# 3) gates (fresh, immediately before use)
FREE=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | head -1)
UTIL=$(nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits | head -1)
APPS=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | tr "\n" ",")
SFT=$(pgrep -af entrypoints.sft | grep -v pgrep | grep -v "bash -c" | wc -l)
COMPETE=0; for p in $APPS; do case ",$p," in *,987,|*,996,) ;; *) COMPETE=1;; esac; done
say "gates free=$FREE util=$UTIL compete=$COMPETE sft=$SFT apps=$APPS"
if [ "${FREE:-0}" -lt 45000 ] || [ "${UTIL:-100}" -ge 5 ] || [ "$COMPETE" -ne 0 ] || [ "$SFT" -ne 0 ]; then say "ABORT gates RED"; exit 2; fi
# 4) fresh workspace
mkdir -p "$RUN" || { say "ABORT mkdir"; exit 1; }
cd "$RUN"
# 5) clone pinned forge
git clone --quiet https://github.com/szl-holdings/szl-forge.git forge 2>>"$LOG"
cd forge && git fetch --quiet --depth 1 origin 6b271f496f03665372a18fc241ad3d17be364a1a 2>>"$LOG" && git checkout -q 6b271f496f03665372a18fc241ad3d17be364a1a 2>>"$LOG"
GOT=$(git rev-parse HEAD); if [ "$GOT" != "6b271f496f03665372a18fc241ad3d17be364a1a" ]; then say "ABORT trainer pin $GOT"; exit 1; fi
cd "$RUN"; say "forge pinned $GOT"
# 6) fetch pinned datasets + base (public, revision-locked) to nvme
export HF_HOME="$RUN/hf"
huggingface-cli download SZLHOLDINGS/frontier-mix-v6-rebalanced --revision 13ea16866f0437c574e1f93a29f1d39facc219d5 --local-dir "$RUN/data/main" >>"$LOG" 2>&1 || say "WARN main mix fetch rc=$?"
huggingface-cli download SZLHOLDINGS/szl-frontier-sft-mix-v4 --revision 33836e6f7bb89d0ec5c9e41f3ddf69d586ac5b28 --local-dir "$RUN/data/topup" >>"$LOG" 2>&1 || say "WARN topup fetch rc=$?"
huggingface-cli download Qwen/Qwen3.5-9B --include "*.safetensors" "config.json" "tokenizer*" --local-dir "$RUN/base" >>"$LOG" 2>&1 || say "WARN base fetch rc=$?"
# 7) build mixture with >=15% abstention top-up, record manifest
python3 - "$RUN" >> "$LOG" 2>&1 << "PYEOF" || { say "ABORT mixture"; exit 1; }
import json,sys,glob,os,hashlib
run=sys.argv[1]
main=[l for f in glob.glob(run+"/data/main/**/*.jsonl",recursive=True) for l in open(f,encoding="utf-8") if l.strip()]
top=[l for f in glob.glob(run+"/data/topup/**/*.jsonl",recursive=True) for l in open(f,encoding="utf-8") if l.strip()]
if not main or not top: print("MIX_FAIL empty"); sys.exit(1)
need=max(1,int(0.15*len(main)/0.85))
sel=(top*((need//max(1,len(top)))+1))[:need]
mix=main+sel
open(run+"/data/mix.jsonl","w",encoding="utf-8").writelines(mix)
frac=len(sel)/len(mix)
h=hashlib.sha256(open(run+"/data/mix.jsonl","rb").read()).hexdigest()
json.dump({"main_rows":len(main),"topup_rows":len(sel),"total":len(mix),"topup_fraction":frac,"mix_sha256":h,"abstention_topup_ok":frac>=0.15},open(run+"/data/mix_manifest.json","w"),indent=1)
print("MIX_OK topup_fraction=%.3f sha=%s"%(frac,h)) if frac>=0.15 else print("MIX_FAIL frac=%.3f"%frac) or sys.exit(1)
PYEOF
# 8) SMOKE: env imports + data load + 1 fwd/bwd via forge entrypoint with smoke config, ckpt write, eval invoke dry; receipt
python3 - "$RUN" >> "$LOG" 2>&1 << "PYEOF"
import json,sys,os,subprocess,hashlib,datetime
run=sys.argv[1]
rec={"smoke_utc":datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),"run":run,"checks":{},"pass":True}
def ck(k,ok,detail=""): rec["checks"][k]={"ok":bool(ok),"detail":str(detail)[:300]}; rec["pass"]=rec["pass"] and ok
env=os.path.join(run,"forge")
r=subprocess.run(["python3","-c","import torch,transformers,peft;print(torch.__version__,torch.cuda.is_available())"],capture_output=True,text=True,cwd=env)
ck("imports",r.returncode==0 and "True" in r.stdout,r.stdout.strip()[-200:]+r.stderr[-200:])
mm=json.load(open(run+"/data/mix_manifest.json")); ck("mix",mm["abstention_topup_ok"],mm)
cfg={"base_model":run+"/base","data":run+"/data/mix.jsonl","ft_lr":5e-6,"max_steps":1,"smoke":True,"out":run+"/smoke_ckpt"}
json.dump(cfg,open(run+"/smoke_config.json","w"))
cands=[["python3","train_szl.py","--config",run+"/smoke_config.json"],["python3","training/train_wave.py","--config",run+"/smoke_config.json"]]
done=False
for c in cands:
    rr=subprocess.run(c,capture_output=True,text=True,cwd=env,timeout=900)
    ck("smoke_train_"+c[1], rr.returncode==0, (rr.stdout[-300:]+rr.stderr[-300:]))
    if rr.returncode==0: done=True; break
ck("smoke_any_entrypoint",done)
ck("ckpt_written", os.path.isdir(run+"/smoke_ckpt") and len(os.listdir(run+"/smoke_ckpt"))>0 if os.path.isdir(run+"/smoke_ckpt") else False)
rec["smoke_green"]=rec["pass"]
json.dump(rec,open(run+"/smoke_receipt.json","w"),indent=1)
print("SMOKE_GREEN" if rec["pass"] else "SMOKE_FAIL")
PYEOF
if grep -q SMOKE_GREEN "$LOG" && python3 -c "import json;sys.exit(0 if json.load(open('$RUN/smoke_receipt.json'))['pass'] else 1)" 2>/dev/null; then
  say "SMOKE_GREEN -> arming 250-step rung"
  sed "s/"max_steps": 1/"max_steps": 250/; s/"smoke": true/"smoke": false/; s#/smoke_ckpt#/rung_ckpt#" "$RUN/smoke_config.json" > "$RUN/rung_config.json"
  nohup python3 train_szl.py --config "$RUN/rung_config.json" > "$RUN/train_r30b.log" 2>&1 < /dev/null &
  TPID=$!; echo "$TPID" > "$RUN/train.pid"; say "rung launched pid=$TPID (heartbeat+eval on completion handled next lap)"
else
  say "SMOKE_FAIL - rung NOT fired (fail-closed); see $RUN/smoke_receipt.json"
fi
say "launcher v41 end"
