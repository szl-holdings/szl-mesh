import json, hashlib, os, datetime
LANE = "/home/ubuntu/szl_estate_lane/r30b_run"
MP = LANE + "/run_manifest_v40.json"
raw = open(MP, "rb").read()
digest_before = hashlib.sha256(raw).hexdigest()
m = json.loads(raw.decode())
st = m["status"]
assert st.startswith("STAGED_NOT_FIRED"), "unexpected status: " + st
assert m["rung"].startswith("r30b") and "brev" in m["venue"]
assert m["locked_recipe"]["ft_lr"] == 5e-6 and m["locked_recipe"]["max_steps"] == 250
assert "1e-4" not in json.dumps(m["locked_recipe"]) and "456" not in json.dumps(m["locked_recipe"])
m["status"] = "FIRE_ARMED"
m["armed"] = {"utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "actor_seat": "0db48ea2-42bb-4903-be97-0244dd293851", "kimi_nonce": "SZL-KIMI-V41S-ARM-R30B", "owner_order": "fire r30b on the brev blackwell + do what you recommend i support you", "prev_status": st, "digest_before": digest_before}
tmp = MP + ".tmp"
open(tmp, "w", encoding="utf-8").write(json.dumps(m, indent=1) + "\n")
os.replace(tmp, MP)
digest_after = hashlib.sha256(open(MP, "rb").read()).hexdigest()
open(LANE + "/FIRE_DIGEST", "w").write(digest_after + "\n")
audit = {"utc": m["armed"]["utc"], "seat": m["armed"]["actor_seat"], "nonce": "SZL-KIMI-V41S-ARM-R30B", "old_status": st, "new_status": "FIRE_ARMED", "digest_before": digest_before, "digest_after": digest_after}
open(LANE + "/arm_audit_v41.json", "w").write(json.dumps(audit, indent=1) + "\n")
print("ARMED digest_after=" + digest_after)
