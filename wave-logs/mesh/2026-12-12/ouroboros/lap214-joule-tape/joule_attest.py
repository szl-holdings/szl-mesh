#!/usr/bin/env python3
"""joule_attest: run a command and attest the energy it actually consumed.

Usage:
    joule_attest.py --label r58-eval --out /path/receipt.json -- <command...>

The wrapper samples the GPU meter around the child process and emits a JSON
receipt with gross and baseline-subtracted energy, wall time, cost at the node's
list price, and the sha256 of the captured child output. Exit status is the
child's, so wrapping a gated run cannot turn a failure into a pass; if metering
itself fails the wrapper exits 97 rather than claim a number it did not measure.

No GPU work is issued by the wrapper itself.
"""
import argparse
import hashlib
import json
import os
import statistics
import subprocess
import sys
import threading
import time

SCHEMA = "szl.joule-attest/1"
PRICE_PER_HOUR_USD = 9.14
SAMPLE_MS = 200


class Sampler(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.samples = []
        self.stop_flag = False
        self.proc = None
        self.error = None

    def run(self):
        cmd = ["nvidia-smi", "-i", "0",
               "--query-gpu=power.draw,utilization.gpu,memory.used,temperature.gpu",
               "--format=csv,noheader,nounits", "-lms", str(SAMPLE_MS)]
        try:
            self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True, bufsize=1)
        except Exception as exc:
            self.error = repr(exc)
            return
        t0 = time.perf_counter()
        for line in self.proc.stdout:
            if self.stop_flag:
                break
            parts = [p.strip() for p in line.strip().split(",")]
            if len(parts) != 4:
                continue
            try:
                w, u, m, t = (float(p) for p in parts)
            except ValueError:
                continue
            self.samples.append({"t": round(time.perf_counter() - t0, 4), "w": w,
                                 "util": u, "mem_mib": m, "temp_c": t})

    def now(self):
        return round(time.perf_counter() - (self.samples[0]["t"] if self.samples else 0.0), 4)

    def stop(self):
        self.stop_flag = True
        try:
            if self.proc:
                self.proc.terminate()
                self.proc.wait(timeout=5)
        except Exception:
            pass


def integrate(samples, t_from, t_to):
    pts = [(s["t"], s["w"]) for s in samples if t_from <= s["t"] <= t_to]
    if len(pts) < 2:
        return 0.0, len(pts)
    energy = 0.0
    for (t0, w0), (t1, w1) in zip(pts, pts[1:]):
        energy += 0.5 * (w0 + w1) * (t1 - t0)
    return energy, len(pts)


def gpu_identity():
    try:
        out = subprocess.run(["nvidia-smi", "-i", "0", "--query-gpu=name,memory.total,power.limit",
                              "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=15).stdout.strip()
        name, mem, limit = [x.strip() for x in out.split(",")]
        return {"name": name, "mem_total_mib": float(mem), "power_limit_w": limit}
    except Exception as exc:
        return {"error": repr(exc)}


def attest(label, out_path, command, baseline_s=3.0):
    sampler = Sampler()
    sampler.start()
    time.sleep(1.0)
    base_from = sampler.samples[-1]["t"] if sampler.samples else 0.0
    time.sleep(baseline_s)
    base_to = sampler.samples[-1]["t"] if sampler.samples else base_from + baseline_s
    base_window = [s for s in sampler.samples if base_from <= s["t"] <= base_to]
    baseline_w = statistics.median([s["w"] for s in base_window]) if base_window else 0.0

    log_path = out_path + ".child.log"
    t_from = sampler.samples[-1]["t"] if sampler.samples else 0.0
    wall0 = time.perf_counter()
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    with open(log_path, "wb") as log:
        child = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT)
        rc = child.wait()
    wall1 = time.perf_counter()
    t_to = sampler.samples[-1]["t"] if sampler.samples else t_from + (wall1 - wall0)
    sampler.stop()

    gross, n = integrate(sampler.samples, t_from, t_to)
    span = max(t_to - t_from, 1e-9)
    net = max(0.0, gross - baseline_w * span)
    with open(log_path, "rb") as fh:
        log_sha = "sha256:" + hashlib.sha256(fh.read()).hexdigest()
    window = [s["w"] for s in sampler.samples if t_from <= s["t"] <= t_to]
    utils = [s["util"] for s in sampler.samples if t_from <= s["t"] <= t_to]

    metering_ok = not sampler.error and len(base_window) >= 1 and n >= 2
    receipt = {
        "schema": SCHEMA,
        "metering": "ok" if metering_ok else "incomplete",
        "label": label,
        "host": os.uname().nodename,
        "gpu": gpu_identity(),
        "command": command,
        "exit_code": rc,
        "started_utc": started,
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "wall_s": round(wall1 - wall0, 4),
        "baseline_w": round(baseline_w, 2),
        "baseline_samples": len(base_window),
        "energy": {
            "gross_j": round(gross, 1),
            "net_j": round(net, 1),
            "gross_kwh": round(gross / 3.6e6, 8),
            "net_kwh": round(net / 3.6e6, 8),
            "samples": n,
        },
        "power_w": {
            "mean": round(statistics.mean(window), 2) if window else None,
            "peak": round(max(window), 2) if window else None,
        },
        "util_pct_mean": round(statistics.mean(utils), 1) if utils else None,
        "cost": {
            "price_per_hour_usd": PRICE_PER_HOUR_USD,
            "usd_wall": round((wall1 - wall0) / 3600.0 * PRICE_PER_HOUR_USD, 6),
            "usd_per_measured_kwh": (round(((wall1 - wall0) / 3600.0 * PRICE_PER_HOUR_USD) / (net / 3.6e6), 2)
                                     if net > 0 else None),
        },
        "child_log": {"path": log_path, "sha256": log_sha},
        "meter": {"sampler_ms": SAMPLE_MS, "source": "nvidia-smi power.draw", "error": sampler.error},
        "caveat": ("board-level GPU power only; host CPU, host DRAM and PSU loss excluded. "
                   "cost is node list price times wall time, not a metered electricity bill."),
    }
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(receipt, fh, indent=1)

    if not metering_ok:
        print("ATTEST_INCOMPLETE: metering did not produce a usable window", file=sys.stderr)
    print(f"ATTEST {label} rc={rc} wall={receipt['wall_s']}s gross={receipt['energy']['gross_j']}J "
          f"net={receipt['energy']['net_j']}J peak={receipt['power_w']['peak']}W "
          f"metering={'ok' if metering_ok else 'incomplete'}")
    # Never hide a child failure, and never certify a success we did not measure.
    if rc != 0:
        return rc
    return 0 if metering_ok else 97


def self_test():
    """Prove the plumbing without any GPU work: metering, propagation, sha."""
    import tempfile
    failures = []
    with tempfile.TemporaryDirectory() as tmp:
        ok = attest("selftest-ok", os.path.join(tmp, "a.json"), ["/bin/sleep", "2"], baseline_s=1.0)
        if ok != 0:
            failures.append(f"success child propagated {ok}, expected 0")
        rec = json.load(open(os.path.join(tmp, "a.json"), encoding="utf-8"))
        if rec["schema"] != SCHEMA:
            failures.append("bad schema tag")
        if not rec["energy"]["gross_j"] > 0:
            failures.append("no energy integrated")
        if rec["baseline_samples"] < 1:
            failures.append("no baseline samples")
        if not rec["child_log"]["sha256"].startswith("sha256:"):
            failures.append("child log not hashed")

        bad = attest("selftest-fail", os.path.join(tmp, "b.json"), ["/bin/sh", "-c", "exit 7"], baseline_s=1.0)
        if bad != 7:
            failures.append(f"failing child propagated {bad}, expected 7")
    if failures:
        print("SELF_TEST_FAIL")
        for item in failures:
            print("  -", item)
        return 1
    print("SELF_TEST_PASS: metering integrates, exit codes propagate, child log is hashed")
    return 0


def main(argv):
    if "--self-test" in argv:
        return self_test()
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("--label", required=False, default="unlabelled")
    parser.add_argument("--out", required=False, default="attest.json")
    parser.add_argument("--baseline", type=float, default=3.0)
    args, rest = parser.parse_known_args(argv)
    if rest and rest[0] == "--":
        rest = rest[1:]
    if not rest:
        print("usage: joule_attest.py --label NAME --out RECEIPT.json -- <command...>", file=sys.stderr)
        return 2
    if not os.path.isdir(os.path.dirname(os.path.abspath(args.out))):
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    return attest(args.label, os.path.abspath(args.out), rest, baseline_s=args.baseline)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
