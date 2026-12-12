"""Guarded-run tests for the Ouroboros example.

Nonce: SZL-KIMI-OPS32-CODEGEN-R3

These tests are hermetic: no real GPU is required.  The RED case monkeypatches
the GPU probe to fail so preflight is RED even on GPU-equipped machines, and
the GREEN case monkeypatches the probe to succeed so the loop actually runs.
"""

import random
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
EXAMPLES_DIR = REPO_ROOT / "examples" / "ouroboros"

# Fail loudly if the example tree is missing: silently skipping would let a
# broken checkout masquerade as a passing test run.
assert EXAMPLES_DIR.is_dir(), (
    f"Ouroboros examples directory missing: {EXAMPLES_DIR}. "
    "Run these tests from a full szl-mesh checkout."
)

sys.path.insert(0, str(EXAMPLES_DIR))

import run_guarded  # noqa: E402
import gpu_preflight  # noqa: E402
import test_fixture as fx  # noqa: E402


def _demo():
    """Build a small prereg, a matching w_master, and a perfect eval_fn."""
    prereg = fx.make_prereg()
    m = prereg["matrix"]["m"]
    n = prereg["matrix"]["n"]
    seed = prereg["matrix"]["seed"]
    rng = random.Random(seed)
    w = [[rng.uniform(-1, 1) for _ in range(n)] for _ in range(m)]
    return prereg, w, (lambda *a, **k: {"acc": 1.0})


def _failing_probe(*args, **kwargs):
    # seat patch (OPS32): full fail-closed key set
    return {"ok": False, "total_mib": 0.0, "used_mib": 0.0, "free_mib": 0.0, "util_pct": 100.0, "reason": "monkeypatched failing probe"}


def _passing_probe(*args, **kwargs):
    # seat patch (OPS32): full key set incl. util_pct
    return {"ok": True, "total_mib": 97887.0, "used_mib": 27887.0, "free_mib": 70000.0, "util_pct": 0.0, "reason": ""}


def test_red_preflight_refuses_without_running(tmp_path, monkeypatch):
    state = tmp_path / "state"
    state.mkdir()  # empty state dir => RED on CI runners without GPU

    # Guarantee RED even on GPU machines: fail-closed must not depend on the
    # host actually lacking a GPU.
    monkeypatch.setattr(gpu_preflight.gpu_gate, "probe_gpu", _failing_probe)

    result = run_guarded.run_guarded(
        *_demo(),
        out_dir=str(tmp_path / "out"),
        state_dir=str(state),
        require_gpu=True,
    )

    assert result["fired"] is False
    assert result["verdict"] == "RED_PREFLIGHT"
    assert (tmp_path / "out" / "preflight_RED.json").exists()

    # The loop never ran: no receipts may exist anywhere under out_dir.
    out_dir = tmp_path / "out"
    receipts = list(out_dir.rglob("*.receipt.json")) if out_dir.exists() else []
    assert receipts == [], f"loop must not run on RED preflight, got {receipts}"


def test_green_preflight_runs_loop(tmp_path, monkeypatch):
    monkeypatch.setattr(gpu_preflight.gpu_gate, "probe_gpu", _passing_probe)

    state = tmp_path / "state2"
    state.mkdir()
    (state / gpu_preflight.gpu_gate.OWNER_ARMED_NAME).write_text("yes", encoding="utf-8")

    result = run_guarded.run_guarded(
        *_demo(),
        out_dir=str(tmp_path / "out2"),
        state_dir=str(state),
        require_gpu=True,
    )

    assert result["fired"] is True
    assert result["verdict"] == "PASS"
    assert result["preflight"]["ok"] is True
    assert "summary" in result
    assert result["summary"]["final_verdict"] == "PASS"
