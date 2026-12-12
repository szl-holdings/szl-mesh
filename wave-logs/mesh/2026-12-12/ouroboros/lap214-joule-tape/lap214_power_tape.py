#!/usr/bin/env python3
"""Passive joule tape: samples the GPU meter only. Adds no GPU work.

Writes one JSON object per sampling interval so an in-flight workload can be
metred without touching it.
"""
import json
import os
import statistics
import subprocess
import time

OUT_DIR = "/home/ubuntu/szl-lane/power"
TAPE = os.path.join(OUT_DIR, "tape.jsonl")
SUMMARY = os.path.join(OUT_DIR, "tape_summary.json")
DURATION = float(os.environ.get("TAPE_SECONDS", "300"))
INTERVAL = float(os.environ.get("TAPE_INTERVAL", "2"))

os.makedirs(OUT_DIR, exist_ok=True)
QUERY = [
    "nvidia-smi", "-i", "0",
    "--query-gpu=power.draw,utilization.gpu,memory.used,memory.free,temperature.gpu,clocks.sm,clocks.mem",
    "--format=csv,noheader,nounits",
]


def sample():
    try:
        out = subprocess.run(QUERY, capture_output=True, text=True, timeout=10).stdout.strip()
        parts = [x.strip() for x in out.split(",")]
        if len(parts) != 7:
            return None
        return {
            "w": float(parts[0]),
            "util": float(parts[1]),
            "mem_used_mib": float(parts[2]),
            "mem_free_mib": float(parts[3]),
            "temp_c": float(parts[4]),
            "sm_mhz": float(parts[5]),
            "mem_mhz": float(parts[6]),
        }
    except Exception:
        return None


rows = []
start = time.time()
with open(TAPE, "w", encoding="utf-8") as fh:
    while time.time() - start < DURATION:
        snap = sample()
        if snap:
            snap["t"] = round(time.time() - start, 3)
            snap["utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            rows.append(snap)
            fh.write(json.dumps(snap) + "\n")
            fh.flush()
        time.sleep(INTERVAL)

energy_j = 0.0
for a, b in zip(rows, rows[1:]):
    energy_j += 0.5 * (a["w"] + b["w"]) * (b["t"] - a["t"])

watts = [r["w"] for r in rows]
utils = [r["util"] for r in rows]
floor_w = statistics.median(sorted(watts)[: max(1, len(watts) // 10)]) if watts else 0.0
span = rows[-1]["t"] - rows[0]["t"] if len(rows) > 1 else 0.0
PRICE = 9.14

summary = {
    "schema": "szl.joule-tape/1",
    "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    "host": os.uname().nodename,
    "duration_s": round(span, 2),
    "samples": len(rows),
    "interval_s": INTERVAL,
    "watts": {
        "mean": round(statistics.mean(watts), 2) if watts else None,
        "median": round(statistics.median(watts), 2) if watts else None,
        "peak": round(max(watts), 2) if watts else None,
        "min": round(min(watts), 2) if watts else None,
        "floor_decile_median": round(floor_w, 2),
    },
    "util_pct": {
        "mean": round(statistics.mean(utils), 1) if utils else None,
        "median": round(statistics.median(utils), 1) if utils else None,
        "peak": round(max(utils), 1) if utils else None,
        "share_above_50": round(100.0 * sum(1 for u in utils if u > 50) / len(utils), 1) if utils else None,
    },
    "energy": {
        "gross_j": round(energy_j, 1),
        "gross_kwh": round(energy_j / 3.6e6, 6),
        "above_floor_j": round(max(0.0, energy_j - floor_w * span), 1),
    },
    "cost": {
        "price_per_hour_usd": PRICE,
        "usd_this_window": round(span / 3600.0 * PRICE, 5),
    },
    "temp_c_peak": round(max([r["temp_c"] for r in rows]), 1) if rows else None,
    "mem_used_mib_peak": round(max([r["mem_used_mib"] for r in rows]), 0) if rows else None,
    "method": "passive: nvidia-smi queries only, no GPU work issued by this process",
}
with open(SUMMARY, "w", encoding="utf-8") as fh:
    json.dump(summary, fh, indent=1)

print("TAPE_DONE", json.dumps({
    "duration_s": summary["duration_s"],
    "samples": summary["samples"],
    "watts": summary["watts"],
    "util_pct": summary["util_pct"],
    "energy": summary["energy"],
}))
