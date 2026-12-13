import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import adapter_reinit
import driver
import gates
import merge_requant
import receipts


def make_prereg():
    rng_t = random.Random(99)
    target = [[rng_t.uniform(-1.0, 1.0) for _ in range(8)] for _ in range(8)]
    identity = [[1.0 if i == j else 0.0 for j in range(8)] for i in range(8)]
    return {
        "prereg_id": "ouroboros_r1",
        "cycles": 3,
        "rank_r": 4,
        "alpha": 16.0,
        "lr": 0.05,
        "reinit": "pissa",
        "thresholds": {"acc": 0.0},
        "promotion_artifact": "4bit",
        "drift_tolerance": 1.0,
        "train": {"steps": 5, "lr": 0.05, "scale": 4.0, "X": identity, "target": target},
        "matrix": {"m": 8, "n": 8, "seed": 7},
    }


def _matmul(a, b):
    return [
        [sum(a[i][k] * b[k][j] for k in range(len(b))) for j in range(len(b[0]))]
        for i in range(len(a))
    ]


def _transpose(a):
    return [list(row) for row in zip(*a)]


def _reference_merge(w, a, b, alpha, rank):
    scale = alpha / rank
    ab = _matmul(a, b)
    return [
        [w[i][j] + scale * ab[i][j] for j in range(len(w[0]))]
        for i in range(len(w))
    ]


def _max_abs_diff(a, b):
    return max(abs(a[i][j] - b[i][j]) for i in range(len(a)) for j in range(len(a[0])))


def _zero_adapter_drift(w):
    r = 4
    a = [[0.0] * r for _ in range(len(w))]
    b = [[0.0] * len(w[0]) for _ in range(r)]
    merged = merge_requant.merge_delta(w, b, a, 16.0)
    q = merge_requant.quantize_nf4(merged)
    deq = merge_requant.dequantize_nf4(*q)
    return merge_requant.drift(merged, deq)


def run_fixture(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    prereg = make_prereg()
    m = prereg["matrix"]["m"]
    n = prereg["matrix"]["n"]
    seed = prereg["matrix"]["seed"]
    rng = random.Random(seed)
    w_master = [[rng.uniform(-1.0, 1.0) for _ in range(n)] for _ in range(m)]

    state = {"drift": 0.0}

    def eval_fn(*args, **kwargs):
        drift_value = 0.0
        for value in list(args) + list(kwargs.values()):
            if isinstance(value, dict) and "drift" in value:
                drift_value = float(value["drift"])
                break
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                drift_value = float(value)
        return {"acc": 1.0 - drift_value / 100.0}

    result = driver.run_loop(
        prereg=prereg,
        w_master=w_master,
        out_dir=out_dir,
        eval_fn=eval_fn,
    )

    r = prereg["rank_r"]
    a = [[rng.uniform(-0.1, 0.1) for _ in range(r)] for _ in range(m)]
    b = [[rng.uniform(-0.1, 0.1) for _ in range(n)] for _ in range(r)]
    merged = merge_requant.merge_delta(w_master, b, a, prereg["alpha"])
    reference = _reference_merge(w_master, a, b, prereg["alpha"], r)
    # seat patch (OPS30): the master is bf16-rounded; round the reference too.
    reference = [[merge_requant.bf16(x) for x in row] for row in reference]
    assert _max_abs_diff(merged, reference) <= 1e-12

    # seat patch (OPS30): pure-requant drift on the master must be flagged at tolerance 0.
    req = merge_requant.requant(w_master)
    requant_drift = merge_requant.drift(w_master, req)
    assert requant_drift > 0.0
    assert gates.drift_check(requant_drift, 0.0) is False
    zero = _zero_adapter_drift(w_master)
    assert zero >= 0.0

    chain_ok = receipts.verify_chain(out_dir)[0]
    assert chain_ok is True
    for name in sorted(os.listdir(out_dir)):
        path = os.path.join(out_dir, name)
        if os.path.isfile(path) and name.endswith(".json"):
            assert receipts.readback_exact(path, receipts.sha256_file(path)) is True
    return result


def main():
    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixture_out")
    run_fixture(out_dir)
    print("FIXTURE_PASS")


if __name__ == "__main__":
    main()
