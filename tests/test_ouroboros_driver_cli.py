"""Tests for the Ouroboros driver CLI (hermetic, no real GPU).

SZL-KIMI-OPS33-CODEGEN-R2
"""

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
OUROBOROS_DIR = REPO_ROOT / "examples" / "ouroboros"
assert OUROBOROS_DIR.is_dir(), f"missing ouroboros examples dir: {OUROBOROS_DIR}"
sys.path.insert(0, str(OUROBOROS_DIR))

import driver_cli  # noqa: E402
import gpu_gate  # noqa: E402
import gpu_preflight  # noqa: E402


def _fail_probe():
    return lambda: {
        "ok": False,
        "total_mib": 0.0,
        "used_mib": 0.0,
        "free_mib": 0.0,
        "util_pct": 100.0,
        "reason": "forced",
    }


def _pass_probe():
    return lambda: {
        "ok": True,
        "total_mib": 97887.0,
        "used_mib": 27887.0,
        "free_mib": 70000.0,
        "util_pct": 0.0,
        "reason": "",
    }


def test_red_preflight_exits_1_without_running(tmp_path, monkeypatch):
    monkeypatch.setattr(gpu_gate, "probe_gpu", _fail_probe())
    state = tmp_path / "state"
    state.mkdir()
    out = tmp_path / "out"
    rc = driver_cli.main(["--state-dir", str(state), "--out-dir", str(out)])
    assert rc == 1
    assert (out / "preflight_RED.json").exists()
    assert list(out.rglob("*.receipt.json")) == []


def test_green_preflight_runs_and_passes(tmp_path, monkeypatch):
    monkeypatch.setattr(gpu_gate, "probe_gpu", _pass_probe())
    state = tmp_path / "state"
    state.mkdir()
    (state / gpu_gate.OWNER_ARMED_NAME).write_text("yes", encoding="utf-8")
    out = tmp_path / "out"
    rc = driver_cli.main(["--state-dir", str(state), "--out-dir", str(out)])
    assert rc == 0


def test_no_gpu_flag_still_requires_owner_armed(tmp_path, monkeypatch):
    monkeypatch.setattr(gpu_gate, "probe_gpu", _fail_probe())
    state = tmp_path / "state"
    state.mkdir()
    (state / gpu_gate.OWNER_ARMED_NAME).write_text("yes", encoding="utf-8")
    out = tmp_path / "out"
    rc = driver_cli.main(
        ["--state-dir", str(state), "--out-dir", str(out), "--no-gpu"]
    )
    # seat patch (OPS33): preflight is fail-closed on GPU even with
    # require_gpu=False, so RED preflight still exits 1 without running.
    assert rc == 1
    assert (out / "preflight_RED.json").exists()
    assert list(out.rglob("*.receipt.json")) == []
