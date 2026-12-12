#!/usr/bin/env python3
"""Joule Ledger v1: measured energy per unit of real GPU work.

Runs on a single GPU with nvidia-smi streaming at 100 ms. Every number is
derived from samples taken during this run; nothing is modelled or assumed.

Windows measured: dense matmul at three precisions, memory copy, synthetic
decoder forward pass, and single-token decode. Idle power is sampled first and
subtracted, so net energy is attributable to the work rather than to the card
sitting powered on.

Each window runs until a wall-clock target is met, so integration always sees
tens of samples rather than one or two.
"""
import json
import os
import statistics
import subprocess
import sys
import threading
import time

OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/ubuntu/szl-lane/power/ledger.json"
TARGET_S = float(os.environ.get("JOULE_TARGET_S", "3.0"))
SAMPLE_MS = 100
PRICE_PER_HOUR_USD = 9.14  # node list price observed in the Brev console


def query_power_limit():
    try:
        raw = subprocess.run(
            ["nvidia-smi", "-i", "0", "--query-gpu=power.limit,power.min_limit,power.max_limit",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=20,
        ).stdout.strip()
        cur, lo, hi = [float(x) for x in raw.split(",")]
        return {"current_w": cur, "min_w": lo, "max_w": hi}
    except Exception as exc:
        return {"error": repr(exc)}


class PowerSampler(threading.Thread):
    """Streams nvidia-smi once and keeps (t, watts, util, mem, temp, sm_clock)."""

    def __init__(self):
        super().__init__(daemon=True)
        self.samples = []
        self.stop_flag = False
        self.proc = None
        self.error = None
        self.t0 = None

    def run(self):
        cmd = [
            "nvidia-smi", "-i", "0",
            "--query-gpu=power.draw,utilization.gpu,memory.used,temperature.gpu,clocks.sm",
            "--format=csv,noheader,nounits",
            "-lms", str(SAMPLE_MS),
        ]
        try:
            self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True, bufsize=1)
        except Exception as exc:
            self.error = repr(exc)
            return
        self.t0 = time.perf_counter()
        for line in self.proc.stdout:
            if self.stop_flag:
                break
            parts = [p.strip() for p in line.strip().split(",")]
            if len(parts) != 5:
                continue
            try:
                watts, util, mem, temp, clock = (float(p) for p in parts)
            except ValueError:
                continue
            self.samples.append({
                "t": round(time.perf_counter() - self.t0, 4),
                "w": watts,
                "util": util,
                "mem_mib": mem,
                "temp_c": temp,
                "sm_mhz": clock,
            })

    def now(self):
        return round(time.perf_counter() - self.t0, 4) if self.t0 else 0.0

    def stop(self):
        self.stop_flag = True
        try:
            if self.proc:
                self.proc.terminate()
                self.proc.wait(timeout=5)
        except Exception:
            pass


def window(samples, t_from, t_to):
    return [s for s in samples if t_from <= s["t"] <= t_to]


def integrate_energy(samples, t_from, t_to):
    """Trapezoid integral of power over the window, in joules."""
    pts = [(s["t"], s["w"]) for s in window(samples, t_from, t_to)]
    if len(pts) < 2:
        return 0.0, len(pts)
    energy = 0.0
    for (t0, w0), (t1, w1) in zip(pts, pts[1:]):
        energy += 0.5 * (w0 + w1) * (t1 - t0)
    return energy, len(pts)


def main():
    import torch

    if not torch.cuda.is_available():
        raise SystemExit("CUDA_UNAVAILABLE")
    dev = torch.device("cuda:0")
    gpu = torch.cuda.get_device_properties(0)
    limits = query_power_limit()
    torch.manual_seed(0)
    torch.backends.cudnn.benchmark = False
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)

    sampler = PowerSampler()
    sampler.start()
    time.sleep(2.5)  # let the stream settle

    # idle baseline
    idle_t0 = sampler.now()
    time.sleep(8.0)
    idle_t1 = sampler.now()
    idle_samples = window(sampler.samples, idle_t0, idle_t1)
    idle_w = statistics.median([s["w"] for s in idle_samples]) if idle_samples else 0.0
    idle_spread = (max([s["w"] for s in idle_samples]) - min([s["w"] for s in idle_samples])) if idle_samples else 0.0

    def metered(step, target_s=TARGET_S):
        """Run step() repeatedly for at least target_s while sampling power.

        Returns seconds, gross joules, net joules, sample count, iterations.
        """
        torch.cuda.synchronize()
        time.sleep(0.35)  # let power fall back toward idle between windows
        t_from = sampler.now()
        wall0 = time.perf_counter()
        iters = 0
        while time.perf_counter() - wall0 < target_s:
            step()
            iters += 1
        torch.cuda.synchronize()
        wall1 = time.perf_counter()
        t_to = sampler.now()
        gross, n = integrate_energy(sampler.samples, t_from, t_to)
        span = max(t_to - t_from, 1e-9)
        net = max(0.0, gross - idle_w * span)
        return (wall1 - wall0), gross, net, n, iters

    results_matmul = {}
    for dt, label in ((torch.float16, "fp16"), (torch.bfloat16, "bf16"), (torch.float32, "fp32")):
        n_dim = 4096
        a = torch.randn(n_dim, n_dim, device=dev, dtype=torch.float32).to(dt)
        b = torch.randn(n_dim, n_dim, device=dev, dtype=torch.float32).to(dt)
        torch.matmul(a, b)
        torch.cuda.synchronize()

        def step(a=a, b=b):
            torch.matmul(a, b)

        secs, gross, net, n, iters = metered(step)
        flops = 2.0 * n_dim ** 3 * iters
        tflops = flops / secs / 1e12
        results_matmul[label] = {
            "n": n_dim,
            "iterations": iters,
            "seconds": round(secs, 4),
            "tflops_per_s": round(tflops, 3),
            "gross_j": round(gross, 2),
            "net_j": round(net, 2),
            "samples": n,
            "j_per_tflop_gross": round(gross / tflops, 3),
            "j_per_tflop_net": round(net / tflops, 3),
        }
        del a, b
        torch.cuda.empty_cache()

    # memory-bound copy kernel
    gib = 4.0
    elems = int(gib * 1024 ** 3 / 4)
    src = torch.empty(elems, device=dev, dtype=torch.float32)
    dst = torch.empty_like(src)
    dst.copy_(src)
    torch.cuda.synchronize()

    def copy_step():
        dst.copy_(src)

    csecs, cgross, cnet, cn, citers = metered(copy_step)
    moved = elems * 4 * 2 * citers
    moved_gib = moved / 1024 ** 3
    results_copy = {
        "gib_per_pass": round(elems * 4 * 2 / 1024 ** 3, 3),
        "passes": citers,
        "gib_moved": round(moved_gib, 3),
        "seconds": round(csecs, 4),
        "gib_per_s": round(moved_gib / csecs, 2),
        "gross_j": round(cgross, 2),
        "net_j": round(cnet, 2),
        "j_per_gib_gross": round(cgross / moved_gib, 3),
        "j_per_gib_net": round(cnet / moved_gib, 3),
        "samples": cn,
    }
    del src, dst
    torch.cuda.empty_cache()

    class Block(torch.nn.Module):
        def __init__(self, d=4096, layers=8, heads=32):
            super().__init__()
            self.layers = torch.nn.ModuleList([
                torch.nn.TransformerEncoderLayer(
                    d, heads, 4 * d, batch_first=True, dtype=torch.float16, device=dev
                )
                for _ in range(layers)
            ])

        def forward(self, x):
            for layer in self.layers:
                x = layer(x)
            return x

    block = Block().eval()
    seq = 1024
    big = torch.randn(1, seq, 4096, device=dev, dtype=torch.float16)
    with torch.no_grad():
        block(big)
    torch.cuda.synchronize()

    def fwd_step():
        with torch.no_grad():
            block(big)

    fsecs, fgross, fnet, fn, fiters = metered(fwd_step, target_s=TARGET_S)
    tokens_fwd = fiters * seq
    results_fwd = {
        "layers": 8,
        "d_model": 4096,
        "seq": seq,
        "passes": fiters,
        "tokens_processed": tokens_fwd,
        "tokens_per_s": round(tokens_fwd / fsecs, 1),
        "seconds": round(fsecs, 4),
        "gross_j": round(fgross, 2),
        "net_j": round(fnet, 2),
        "j_per_token_gross": round(fgross / tokens_fwd, 5),
        "j_per_token_net": round(fnet / tokens_fwd, 5),
        "samples": fn,
    }
    del big
    torch.cuda.empty_cache()

    one = torch.randn(1, 1, 4096, device=dev, dtype=torch.float16)
    with torch.no_grad():
        block(one)
    torch.cuda.synchronize()

    def decode_step():
        with torch.no_grad():
            block(one)

    dsecs, dgross, dnet, dn, diters = metered(decode_step)
    results_decode = {
        "layers": 8,
        "d_model": 4096,
        "steps": diters,
        "batch": 1,
        "seconds": round(dsecs, 4),
        "tokens": diters,
        "tokens_per_s": round(diters / dsecs, 2),
        "gross_j": round(dgross, 2),
        "net_j": round(dnet, 2),
        "j_per_token_gross": round(dgross / diters, 5),
        "j_per_token_net": round(dnet / diters, 5),
        "samples": dn,
        "note": (
            "synthetic weights, full sequence re-run per step so there is no kv-cache saving: "
            "this is the cost of the step shape, not a claim about any model's output quality"
        ),
    }

    sampler.stop()
    samples = sampler.samples
    watts = [s["w"] for s in samples]
    busy = [s for s in samples if s["util"] > 50]

    out = {
        "schema": "szl.joule-ledger/1",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "host": os.uname().nodename,
        "gpu": gpu.name,
        "gpu_mem_total_mib": round(gpu.total_memory / 1024 ** 2),
        "torch": torch.__version__,
        "cuda": torch.version.cuda,
        "sampler_ms": SAMPLE_MS,
        "target_window_s": TARGET_S,
        "price_per_hour_usd": PRICE_PER_HOUR_USD,
        "power_limits": limits,
        "idle": {
            "median_w": idle_w,
            "spread_w": round(idle_spread, 3),
            "samples": len(idle_samples),
            "median_util_pct": round(statistics.median([q["util"] for q in idle_samples]), 1) if idle_samples else None,
            "kwh_per_day_at_idle": round(idle_w * 24 / 1000, 4),
            "usd_per_day_at_idle": round(idle_w * 24 / 1000 * PRICE_PER_HOUR_USD, 4),
        },
        "load": {
            "samples_total": len(samples),
            "peak_w": round(max(watts), 2) if watts else None,
            "median_w_when_util_gt_50": round(statistics.median([s["w"] for s in busy]), 2) if busy else None,
            "median_temp_c_when_util_gt_50": round(statistics.median([s["temp_c"] for s in busy]), 1) if busy else None,
            "median_sm_mhz_when_util_gt_50": round(statistics.median([s["sm_mhz"] for s in busy]), 0) if busy else None,
        },
        "matmul": results_matmul,
        "copy": results_copy,
        "decoder_forward": results_fwd,
        "decoder_decode": results_decode,
        "derived": {},
        "method": {
            "energy": "trapezoid integral of nvidia-smi power.draw over each measured window",
            "net": "gross minus the idle median watts over the same window span",
            "caveat": (
                "board-level power as reported by nvidia-smi, not a wall meter; excludes host CPU, "
                "host DRAM and PSU conversion loss, so these are lower bounds on facility energy"
            ),
            "windows": f"each window runs until {TARGET_S}s of wall time has elapsed, so integration sees tens of samples",
        },
        "samples_tail": samples[-5:],
    }

    j_per_token = results_decode["j_per_token_net"] or results_decode["j_per_token_gross"]
    derived = out["derived"]
    if j_per_token:
        derived["energy_1m_tokens_kwh"] = round(j_per_token * 1e6 / 3.6e6, 5)
        derived["usd_1m_tokens_gpu"] = round(j_per_token * 1e6 / 3.6e6 * PRICE_PER_HOUR_USD, 6)
        derived["tokens_per_kwh"] = int(3.6e6 / j_per_token)
    fp16 = results_matmul.get("fp16", {})
    fp32 = results_matmul.get("fp32", {})
    if fp16.get("j_per_tflop_net"):
        derived["fp16_j_per_tflop_net"] = fp16["j_per_tflop_net"]
        derived["fp16_tflops_per_s"] = fp16["tflops_per_s"]
        if fp32.get("j_per_tflop_net"):
            derived["fp32_over_fp16_energy_ratio"] = round(
                fp32["j_per_tflop_net"] / fp16["j_per_tflop_net"], 3
            )
    if results_copy.get("j_per_gib_net"):
        derived["j_per_gib_net"] = results_copy["j_per_gib_net"]

    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)

    print("WROTE", OUT)
    print("IDLE_W", idle_w, "SPREAD_W", round(idle_spread, 3))
    print("PEAK_W", out["load"]["peak_w"], "BUSY_MEDIAN_W", out["load"]["median_w_when_util_gt_50"])
    for label, row in results_matmul.items():
        print("MATMUL", label, row["tflops_per_s"], "TFLOP/s", row["j_per_tflop_net"], "J/TFLOP net", row["samples"], "samples")
    print("COPY", results_copy["gib_per_s"], "GiB/s", results_copy["j_per_gib_net"], "J/GiB net", results_copy["samples"], "samples")
    print("FWD", results_fwd["tokens_per_s"], "tok/s", results_fwd["j_per_token_net"], "J/token net", results_fwd["samples"], "samples")
    print("DECODE", results_decode["tokens_per_s"], "tok/s", results_decode["j_per_token_net"], "J/token net", results_decode["samples"], "samples")
    print("DERIVED", json.dumps(derived))
    if sampler.error:
        print("SAMPLER_ERROR", sampler.error)


if __name__ == "__main__":
    main()
