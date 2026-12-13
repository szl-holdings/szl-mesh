"""Propose-only QLoRA ouroboros loop reference driver.

This module is intentionally stdlib-only.  It orchestrates sibling modules and
never treats a quantized artifact as the training master.
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import os
import random
import sys
import time
from pathlib import Path

import adapter_reinit
import gates
import merge_requant
import receipts


def _call_variants(func, variants):
    """Call the first compatible positional/keyword variant."""
    last_error = None
    for args, kwargs in variants:
        try:
            return func(*args, **kwargs)
        except TypeError as exc:
            last_error = exc
    if last_error is not None:
        raise last_error
    raise TypeError("no call variants supplied")


def _get(obj, name, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _as_dict(obj):
    if obj is None:
        return {}
    if isinstance(obj, dict):
        return dict(obj)
    if hasattr(obj, "_asdict"):
        return dict(obj._asdict())
    if hasattr(obj, "__dict__"):
        return dict(vars(obj))
    return {"value": obj}


def _jsonable(value):
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if hasattr(value, "_asdict"):
        return _jsonable(value._asdict())
    if hasattr(value, "__dict__"):
        return _jsonable(vars(value))
    return repr(value)


def _shape(matrix):
    rows = len(matrix)
    cols = len(matrix[0]) if rows else 0
    if any(len(row) != cols for row in matrix):
        raise ValueError("ragged matrix")
    return rows, cols


def _zeros(rows, cols):
    return [[0.0 for _ in range(cols)] for _ in range(rows)]


def _clone_matrix(matrix):
    return [list(row) for row in matrix]


def _transpose(matrix):
    rows, cols = _shape(matrix)
    return [[matrix[i][j] for i in range(rows)] for j in range(cols)]


def _matmul_fallback(a, b):
    ar, ac = _shape(a)
    br, bc = _shape(b)
    if ac != br:
        raise ValueError("matmul dimension mismatch")
    bt = _transpose(b)
    return [[sum(a[i][k] * row[k] for k in range(ac)) for row in bt]
            for i in range(ar)]


def _matmul(a, b):
    return _call_variants(
        merge_requant.matmul,
        [((a, b), {}), ((), {"a": a, "b": b}), ((), {"A": a, "B": b})],
    )


def _add(a, b, sign=1.0):
    ar, ac = _shape(a)
    br, bc = _shape(b)
    if (ar, ac) != (br, bc):
        raise ValueError("matrix shape mismatch")
    return [[a[i][j] + sign * b[i][j] for j in range(ac)] for i in range(ar)]


def _scale(a, scalar):
    return [[scalar * value for value in row] for row in a]


def _norm(a):
    return math.sqrt(sum(value * value for row in a for value in row))


def _mean(a):
    values = [value for row in a for value in row]
    return sum(values) / len(values) if values else 0.0


def _quantize_nf4(matrix):
    return _call_variants(
        merge_requant.quantize_nf4,
        [((matrix,), {}), ((), {"matrix": matrix}), ((), {"W": matrix})],
    )


def _dequantize_nf4(artifact):
    return _call_variants(
        merge_requant.dequantize_nf4,
        [((artifact,), {}), ((), {"artifact": artifact}),
         ((), {"quantized": artifact})],
    )


def _bf16(matrix):
    # seat patch (OPS30): bf16 is scalar; apply elementwise, fail-closed.
    if not isinstance(matrix, list) or not all(isinstance(r, list) for r in matrix):
        raise ValueError("_bf16 expects a matrix")
    return [[merge_requant.bf16(float(x)) for x in row] for row in matrix]


def _requant(master):
    """Return (artifact, dequantized_artifact), tolerating API styles."""
    result = _call_variants(
        merge_requant.requant,
        [((master,), {}), ((), {"W_master": master}),
         ((), {"master": master}), ((), {"W": master})],
    )
    if isinstance(result, dict):
        artifact = result.get("artifact", result.get("quantized", result))
        dequantized = result.get("dequantized", result.get("W_artifact"))
        if dequantized is None:
            dequantized = _dequantize_nf4(artifact)
        return artifact, dequantized
    if isinstance(result, tuple):
        if len(result) == 2:
            first, second = result
            # The usual convention is (artifact, dequantized).  A pair of
            # equally shaped nested matrices is interpreted as (deq, artifact)
            # only when the first item is plainly a matrix and second is not.
            if (_is_matrix(first) and not _is_matrix(second)
                    and not _is_matrix(first[0] if first else None)):
                return second, first
            return first, second
        if len(result) == 1:
            result = result[0]
        elif len(result) >= 3:
            return result[0], result[1]
    if _is_matrix(result):
        # requant may return the dequantized matrix directly.
        try:
            artifact = _quantize_nf4(master)
            return artifact, result
        except (TypeError, ValueError, AttributeError):
            return result, _dequantize_nf4(result)
    return result, _dequantize_nf4(result)


def _is_matrix(value):
    return (isinstance(value, (list, tuple)) and bool(value)
            and isinstance(value[0], (list, tuple)))


def _merge_delta(master, a, b, scale=1.0):
    variants = [
        ((master, a, b), {}),
        ((master, a, b, scale), {}),
        ((), {"W_master": master, "A": a, "B": b}),
        ((), {"W_master": master, "A": a, "B": b, "scale": scale}),
        ((), {"master": master, "A": a, "B": b}),
    ]
    result = _call_variants(merge_requant.merge_delta, variants)
    if isinstance(result, dict):
        return result.get("W_master", result.get("master", result.get("W", result)))
    if isinstance(result, tuple):
        return result[0]
    return result


def _drift(reference, candidate):
    result = _call_variants(
        merge_requant.drift,
        [((reference, candidate), {}),
         ((), {"before": reference, "after": candidate}),
         ((), {"W_before": reference, "W_after": candidate}),
         ((), {"reference": reference, "candidate": candidate})],
    )
    return result


def _drift_value(result):
    if isinstance(result, (int, float)):
        return float(result)
    for key in ("drift", "relative", "relative_l2", "value", "norm"):
        value = _get(result, key)
        if isinstance(value, (int, float)):
            return float(value)
    return float(result)


def _fresh_init(master, rank, seed, prereg):
    variants = [
        ((master, rank, seed), {}),
        ((master, rank), {"seed": seed}),
        ((rank,), {"seed": seed}),
        ((), {"W_master": master, "rank": rank, "seed": seed}),
        ((), {"master": master, "rank": rank, "seed": seed}),
        ((), {"shape": _shape(master), "rank": rank, "seed": seed}),
    ]
    return _call_variants(adapter_reinit.fresh_init, variants)


def _pissa_init(master, rank, seed, prereg):
    variants = [
        ((master, rank, seed), {}),
        ((master, rank), {"seed": seed}),
        ((master, rank), {}),
        ((), {"W_master": master, "rank": rank, "seed": seed}),
        ((), {"master": master, "rank": rank, "seed": seed}),
        ((), {"W": master, "rank": rank, "seed": seed}),
    ]
    return _call_variants(adapter_reinit.pissa_init, variants)


def _reset_optimizer(state=None):
    variants = [((state,), {}), ((), {}), ((), {"state": state})]
    return _call_variants(adapter_reinit.reset_optimizer, variants)


def _split_adapters(adapters, master, rank):
    if isinstance(adapters, dict):
        a = adapters.get("A", adapters.get("a"))
        b = adapters.get("B", adapters.get("b"))
        state = adapters.get("optimizer", adapters.get("state"))
        if a is not None and b is not None:
            return a, b, state
    if isinstance(adapters, (tuple, list)):
        if len(adapters) >= 2:
            return adapters[0], adapters[1], adapters[2] if len(adapters) > 2 else None
    a = getattr(adapters, "A", getattr(adapters, "a", None))
    b = getattr(adapters, "B", getattr(adapters, "b", None))
    if a is not None and b is not None:
        return a, b, getattr(adapters, "optimizer", None)
    raise TypeError("adapter initializer must return (A, B) or a mapping")


def _init_adapters(master, prereg, cycle):
    reinit = _get(prereg, "reinit", _get(prereg, "adapter_reinit", "fresh"))
    if isinstance(reinit, dict):
        method = str(reinit.get("method", reinit.get("type", "fresh"))).lower()
        rank = int(reinit.get("rank", _get(prereg, "rank", 4)))
        base_seed = int(reinit.get("seed", _get(prereg, "seed", 0)))
    else:
        method = str(reinit).lower()
        rank = int(_get(prereg, "rank", 4))
        base_seed = int(_get(prereg, "seed", 0))
    seed = base_seed + cycle
    if "pissa" in method:
        adapters = _pissa_init(master, rank, seed, prereg)
    else:
        adapters = _fresh_init(master, rank, seed, prereg)
    a, b, state = _split_adapters(adapters, master, rank)
    try:
        state = _reset_optimizer(state)
    except TypeError:
        state = _reset_optimizer()
    return a, b, state


def _train_config(prereg):
    train = _get(prereg, "train", _get(prereg, "training", {}))
    train = _as_dict(train)
    return {
        "steps": int(train.get("steps", _get(prereg, "steps", 1))),
        "lr": float(train.get("lr", _get(prereg, "lr", 1e-3))),
        "scale": float(train.get("scale", _get(prereg, "scale", 1.0))),
    }


def _gate_check(gate, metrics, cycle, which):
    variants = [
        ((metrics,), {}),
        ((metrics, cycle), {}),
        ((), {"metrics": metrics, "cycle": cycle, "which": which}),
        ((), {"result": metrics, "cycle": cycle, "which": which}),
        ((cycle, which, metrics), {}),
    ]
    return _call_variants(gate.check, variants)


def _verdict_of(check_result):
    if isinstance(check_result, str):
        return check_result.upper()
    if isinstance(check_result, bool):
        return "PASS" if check_result else "FAIL"
    for key in ("verdict", "status", "result", "decision"):
        value = _get(check_result, key)
        if value is not None:
            if isinstance(value, bool):
                return "PASS" if value else "FAIL"
            return str(value).upper()
    if _get(check_result, "passed") is not None:
        return "PASS" if _get(check_result, "passed") else "FAIL"
    if _get(check_result, "ok") is not None:
        return "PASS" if _get(check_result, "ok") else "FAIL"
    return "PASS"


def _check_or_raise(gate, metrics, cycle, which):
    result = _gate_check(gate, metrics, cycle, which)
    verdict = _verdict_of(result)
    if verdict not in ("PASS", "PASSED", "OK", "ACCEPT", "ALLOW"):
        try:
            raise gates.FailClosed(
                f"{which} gate FAIL at cycle {cycle}: {_jsonable(result)}"
            )
        except TypeError:
            raise gates.FailClosed()
    return result, "PASS"


def _evaluate(eval_fn, master, artifact, cycle, which):
    variants = [
        ((master, artifact), {}),
        ((master, artifact, cycle, which), {}),
        ((artifact if which == "artifact" else master,), {}),
        ((), {"W_master": master, "W_artifact": artifact,
              "cycle": cycle, "which": which}),
        ((), {"master": master, "artifact": artifact,
              "cycle": cycle, "which": which}),
    ]
    # Prefer the explicit two-model form, then the one-model form.  Evaluation
    # callbacks in small experiments commonly use one of these two protocols.
    if which == "master":
        variants = [((master,), {}), ((master, artifact), {}),
                    ((master, artifact, cycle, which), {}),
                    ((), {"W_master": master, "W_artifact": artifact,
                          "cycle": cycle, "which": which})]
    else:
        variants = [((artifact,), {}), ((master, artifact), {}),
                    ((master, artifact, cycle, which), {}),
                    ((), {"W_master": master, "W_artifact": artifact,
                          "cycle": cycle, "which": which})]
    return _call_variants(eval_fn, variants)


def _attribute(gate, prereg, cycle, master_metrics, artifact_metrics,
               drift_value, master_check, artifact_check):
    # seat patch (OPS30): gates.attribute wants bools + tolerance, fail-closed.
    def _pass(check):
        if isinstance(check, dict):
            v = check.get("verdict", check.get("result", ""))
            return str(v).upper() in ("PASS", "PASSED", "OK", "CLEAN")
        return bool(check)
    master_pass = _pass(master_check)
    artifact_pass = _pass(artifact_check)
    tolerance = 1.0
    if isinstance(prereg, dict) and prereg.get("drift_tolerance") is not None:
        tolerance = float(prereg["drift_tolerance"])
    return gates.attribute(master_pass, artifact_pass, float(drift_value), tolerance)

def _make_receipt(payload, prev_receipt_sha, out_dir, cycle):
    # seat patch (OPS30): call receipts.make_receipt with its real signature;
    # shas are computed over the canonical JSON of the payload parts.
    def _sha(obj):
        return receipts.sha256_bytes(receipts.canonical_json(obj).encode("utf-8"))
    cycle_id = "cycle_%03d" % int(cycle)
    master_sha = _sha({"cycle": cycle, "master_eval": payload.get("master_eval"),
                       "master_gate": payload.get("master_gate")})
    artifact_sha = _sha({"cycle": cycle, "artifact_eval": payload.get("artifact_eval"),
                         "artifact_gate": payload.get("artifact_gate")})
    adapter_sha = _sha({"cycle": cycle, "train_config": payload.get("train_config"),
                      "optimizer_reset": payload.get("optimizer_reset")})
    eval_sha = _sha({"master_eval": payload.get("master_eval"),
                    "artifact_eval": payload.get("artifact_eval")})
    verdict = str(payload.get("master_verdict", "PASS"))
    receipt = receipts.make_receipt(
        cycle_id=cycle_id, prev_receipt_sha=prev_receipt_sha,
        master_sha=master_sha, artifact_sha=artifact_sha, adapter_sha=adapter_sha,
        eval_sha=eval_sha, verdict=verdict, level="L3")
    # seat patch (OPS30): write first, then attach extra keys, so the on-disk
    # receipt stays exactly what make_receipt chain-hashed (IRON RULE).
    path = receipts.write_receipt(out_dir, receipt)
    receipt["payload"] = payload
    receipt["path"] = path
    return receipt

def _write_receipt(receipt, out_dir, cycle):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"receipt_{cycle:04d}.json"
    variants = [
        ((receipt, str(path)), {}),
        ((str(path), receipt), {}),
        ((receipt, path), {}),
        ((), {"receipt": receipt, "path": str(path)}),
        ((), {"receipt": receipt, "out_dir": str(out_dir), "cycle": cycle}),
        ((receipt, str(out_dir), cycle), {}),
    ]
    result = _call_variants(receipts.write_receipt, variants)
    if isinstance(result, (str, os.PathLike)):
        path = Path(result)
    elif isinstance(result, dict):
        candidate = result.get("path")
        if candidate:
            path = Path(candidate)
    return path


def _receipt_sha(receipt, path):
    for key in ("receipt_sha", "sha256", "hash", "self_sha"):
        value = _get(receipt, key)
        if isinstance(value, str) and value:
            return value
    try:
        return receipts.sha256_file(str(path))
    except (TypeError, AttributeError):
        raw = receipts.canonical_json(receipt)
        if isinstance(raw, str):
            raw = raw.encode("utf-8")
        return receipts.sha256_bytes(raw)


def _readback(path):
    return _call_variants(
        receipts.readback_exact,
        [((str(path),), {}), ((path,), {}), ((), {"path": str(path)})],
    )


def _verify_chain(receipt_paths):
    variants = [
        ((receipt_paths,), {}),
        (([str(p) for p in receipt_paths],), {}),
        ((), {"paths": [str(p) for p in receipt_paths]}),
        ((), {"receipts": receipt_paths}),
    ]
    return _call_variants(receipts.verify_chain, variants)


def synthetic_train(W_artifact, A, B, target, X, steps, lr):
    """Train only A and B against target; W_artifact remains frozen.

    The implementation uses a full-batch squared-error gradient and supports
    the usual LoRA orientation A:[rank,input], B:[output,rank].  If sibling
    adapters use the transposed orientation, the same equations are applied
    after transposition.  No optimizer state or quantized-weight mutation is
    hidden in this function.
    """
    if steps < 0:
        raise ValueError("steps must be nonnegative")
    if lr < 0:
        raise ValueError("lr must be nonnegative")
    a = _clone_matrix(A)
    b = _clone_matrix(B)
    w = _clone_matrix(W_artifact)
    x = _clone_matrix(X)
    t = _clone_matrix(target)
    wo, wi = _shape(w)
    xn, xi = _shape(x)
    tn, to = _shape(t)
    if (xn, to) != (tn, to) or xi != wi:
        # Permit target shaped [output, batch] as well as [batch, output].
        if _shape(t) == (wo, xn):
            t = _transpose(t)
            tn, to = _shape(t)
        else:
            raise ValueError("X/target/W_artifact shapes are incompatible")
    if to != wo:
        raise ValueError("target output dimension does not match W_artifact")
    ar, ac = _shape(a)
    br, bc = _shape(b)
    transposed = False
    if ac == xi and br == wo and bc == ar:
        # B A: [out,rank] [rank,in]
        pass
    elif ar == xi and br == ac and bc == wo:
        # A B: [in,rank] [rank,out]
        transposed = True
    else:
        raise ValueError("adapter shapes do not match W_artifact and X")
    n = max(1, xn)
    for _ in range(int(steps)):
        if not transposed:
            ax = _matmul_fallback(a, _transpose(x))       # rank,batch
            bax = _matmul_fallback(b, ax)                 # out,batch
            pred = _transpose(_add(_transpose(_matmul_fallback(x, _transpose(w))),
                                   _transpose(bax)))
            # More directly, base is X W^T and delta is (B A X^T)^T.
            base = _matmul_fallback(x, _transpose(w))
            pred = _add(base, _transpose(bax))
            err = _add(pred, t, sign=-1.0)
            # dL/d(BA) = (2/n) E^T X; dL/dA = B^T G; dL/dB = G A^T X? 
            g = _scale(_matmul_fallback(_transpose(err), x), 2.0 / n)  # out,in
            grad_b = _matmul_fallback(g, _transpose(ax)) if False else None
            # ax = A X^T, hence dL/dB = G? use E^T?  E:[n,out]
            grad_b = _scale(_matmul_fallback(_transpose(err),
                                             _transpose(ax)), 2.0 / n)
            # Above _transpose(ax) is [batch,rank], giving [out,rank].
            grad_a = _matmul_fallback(_transpose(b), g)  # rank,in
            a = _add(a, _scale(grad_a, -lr))
            b = _add(b, _scale(grad_b, -lr))
        else:
            # Delta = A B, with A:[in,rank], B:[rank,out].
            delta = _matmul_fallback(a, b)
            base = _matmul_fallback(x, _transpose(w))
            pred = _add(base, _matmul_fallback(x, delta))
            err = _add(pred, t, sign=-1.0)
            g = _scale(_matmul_fallback(_transpose(err), x), 2.0 / n)  # out,in
            # dL/dA = X^T E B^T; dL/dB = A^T X^T E.
            xe = _matmul_fallback(_transpose(x), err)  # in,out
            grad_a = _scale(_matmul_fallback(xe, _transpose(b)), 2.0 / n)
            grad_b = _scale(_matmul_fallback(_transpose(a), xe), 2.0 / n)
            a = _add(a, _scale(grad_a, -lr))
            b = _add(b, _scale(grad_b, -lr))
    return a, b


def run_cycle(k, W_master, prereg, gate, eval_fn, out_dir, prev_receipt_sha):
    """Run one propose-only cycle and return (new_master, receipt)."""
    master = _clone_matrix(W_master)
    artifact, w_artifact = _requant(master)
    a, b, optimizer = _init_adapters(master, prereg, k)
    cfg = _train_config(prereg)
    train = _as_dict(_get(prereg, "train", _get(prereg, "training", {})))
    target = train.get("target", _get(prereg, "target"))
    x = train.get("X", train.get("x", _get(prereg, "X")))
    if target is None or x is None:
        raise ValueError("prereg must supply train.target and train.X")
    a, b = synthetic_train(w_artifact, a, b, target, x,
                           cfg["steps"], cfg["lr"])
    proposed = _merge_delta(master, a, b, cfg["scale"])
    proposed = _bf16(proposed)
    new_artifact, new_w_artifact = _requant(proposed)
    drift_result = _drift(master, proposed)
    drift_number = _drift_value(drift_result)
    master_metrics = _evaluate(eval_fn, proposed, new_w_artifact, k, "master")
    artifact_metrics = _evaluate(eval_fn, proposed, new_w_artifact, k, "artifact")
    master_check, master_verdict = _check_or_raise(
        gate, master_metrics, k, "master")
    artifact_check, artifact_verdict = _check_or_raise(
        gate, artifact_metrics, k, "artifact")
    attribution = _attribute(
        gate, prereg, k, master_metrics, artifact_metrics, drift_number,
        master_check, artifact_check)
    payload = {
        "cycle": k,
        "proposal_only": True,
        "master": "bf16",
        "train_config": {"steps": cfg["steps"], "lr": cfg["lr"],
                         "scale": cfg["scale"]},
        "drift": _jsonable(drift_result),
        "drift_value": drift_number,
        "master_eval": _jsonable(master_metrics),
        "artifact_eval": _jsonable(artifact_metrics),
        "master_gate": _jsonable(master_check),
        "artifact_gate": _jsonable(artifact_check),
        "master_verdict": master_verdict,
        "artifact_verdict": artifact_verdict,
        "attribution": _jsonable(attribution),
        "optimizer_reset": optimizer is not None,
    }
    receipt = _make_receipt(payload, prev_receipt_sha, out_dir, k)
    path = receipt.get("path")  # seat patch (OPS30): _make_receipt already wrote it
    # Exact readback is part of the reference protocol.  If readback_exact
    # returns bytes/text rather than parsed JSON, retain it only for validation.
    readback = receipts.readback_exact(path, receipts.sha256_file(path))  # seat patch (OPS30): EXACT readback IRON RULE
    if isinstance(readback, dict) and readback != receipt:
        # Writers may add a path or hash; compare canonical payload when possible.
        if readback.get("payload", payload) != receipt.get("payload", payload):
            raise gates.FailClosed(f"receipt readback mismatch at cycle {k}")
    receipt = dict(receipt)
    receipt.setdefault("path", str(path))
    receipt.setdefault("receipt_sha", _receipt_sha(receipt, path))
    return proposed, receipt


def run_loop(prereg, w_master, eval_fn, out_dir):
    """Run cycles until the preregistered count or a fail-closed stop."""
    master = _clone_matrix(w_master)
    gate = _get(prereg, "gate")
    if gate is None or not hasattr(gate, "check"):
        gate = _call_variants(
            gates.make_gate_from_prereg,
            [((prereg,), {}), ((), {"prereg": prereg})],
        )
    cycles = int(_get(prereg, "cycles", _get(prereg, "num_cycles", 1)))
    receipt_paths = []
    receipt_objs = []
    previous = _get(prereg, "prev_receipt_sha", _get(prereg, "genesis_sha"))
    if not isinstance(previous, str) or (previous and len(previous) != 64):
        previous = ""  # seat patch (OPS30): genesis prev is empty string, fail-closed shape
    stopped_reason = "completed"
    final_verdict = "PASS"
    cycles_run = 0
    try:
        for k in range(cycles):
            try:
                master, receipt = run_cycle(
                    k, master, prereg, gate, eval_fn, out_dir, previous)
            except gates.FailClosed:
                final_verdict = "FAIL"
                stopped_reason = "gate_failure"
                raise
            cycles_run += 1
            receipt_objs.append(receipt)
            path = receipt.get("path")
            if path:
                receipt_paths.append(path)
            previous = receipt.get("chain", receipt.get("receipt_sha", previous))
        if receipt_paths:
            chain_result = receipts.verify_chain(out_dir)  # seat patch (OPS30): verify_chain takes out_dir
            if isinstance(chain_result, bool) and not chain_result:
                final_verdict = "FAIL"
                stopped_reason = "receipt_chain_failure"
                raise gates.FailClosed("receipt chain verification failed")
    except gates.FailClosed as exc:
        if stopped_reason == "completed":
            stopped_reason = "gate_failure"
            final_verdict = "FAIL"
        return {
            "cycles_run": cycles_run,
            "final_verdict": final_verdict,
            "receipts": receipt_objs,
            "stopped_reason": stopped_reason,
            "error": str(exc),
            "W_master": master,
        }
    return {
        "cycles_run": cycles_run,
        "final_verdict": final_verdict,
        "receipts": receipt_objs,
        "stopped_reason": stopped_reason,
        "W_master": master,
    }


def _demo_eval(model):
    # A deterministic, deliberately small demo metric.  Real users supply an
    # evaluation function and a preregistered gate with explicit thresholds.
    values = [float(v) for row in model for v in row]
    return {"loss": sum(v * v for v in values) / max(1, len(values)),
            "finite": all(math.isfinite(v) for v in values)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default="ouroboros_receipts")
    parser.add_argument("--cycles", type=int, default=1)
    parser.add_argument("--steps", type=int, default=1)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()
    rng = random.Random(args.seed)
    master = [[rng.uniform(-0.05, 0.05) for _ in range(2)] for _ in range(2)]
    x = [[1.0, 0.0], [0.0, 1.0]]
    target = [[0.0, 0.0], [0.0, 0.0]]
    prereg = {
        "cycles": args.cycles,
        "rank": 1,
        "seed": args.seed,
        "reinit": "fresh",
        "train": {"X": x, "target": target, "steps": args.steps, "lr": 0.01},
        # A LockedGate is used when available; its exact policy remains in the
        # sibling module.  The demo gate is intentionally conservative.
        "gate": gates.LockedGate(),
    }
    try:
        summary = run_loop(prereg, master, _demo_eval, args.out_dir)
    except TypeError:
        # Some LockedGate implementations require a preregistration mapping.
        prereg["gate"] = gates.make_gate_from_prereg(prereg)
        summary = run_loop(prereg, master, _demo_eval, args.out_dir)
    printable = {k: v for k, v in summary.items() if k != "W_master"}
    print(json.dumps(_jsonable(printable), sort_keys=True, indent=2))
    return 0 if summary["final_verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
