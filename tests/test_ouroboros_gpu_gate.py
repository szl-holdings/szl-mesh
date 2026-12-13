"""Tests for the Ouroboros GPU gate (no real GPU required).

Nonce: SZL-KIMI-OPS32-CODEGEN-R2
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parents[1]
OUROBOROS_DIR = REPO_ROOT / "examples" / "ouroboros"
if not OUROBOROS_DIR.is_dir():
    raise RuntimeError(f"Missing required examples directory: {OUROBOROS_DIR}")

sys.path.insert(0, str(OUROBOROS_DIR))
import gpu_gate  # noqa: E402


def _fake_probe(total, used, util):
    return lambda: {
        "ok": True,
        "total_mib": float(total),
        "used_mib": float(used),
        "free_mib": float(total - used),
        "util_pct": float(util),
        "reason": "",
    }


def _arm_owner(state_dir: Path) -> None:
    (state_dir / gpu_gate.OWNER_ARMED_NAME).write_text("yes\n", encoding="utf-8")


def test_probe_parses_csv(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_run(*args, **kwargs):
        return subprocess.CompletedProcess(
            args=None,
            returncode=0,
            stdout="8151, 5108, 5\n",
            stderr="",
        )

    monkeypatch.setattr(gpu_gate.subprocess, "run", fake_run)
    result = gpu_gate.probe_gpu()
    assert result["ok"]
    assert result["free_mib"] == 8151 - 5108
    assert result["util_pct"] == 5


def test_probe_fail_closed_on_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_run(*args, **kwargs):
        raise FileNotFoundError("nvidia-smi not found")

    monkeypatch.setattr(gpu_gate.subprocess, "run", fake_run)
    assert gpu_gate.probe_gpu()["ok"] is False


def test_gate_red_without_owner_marker(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(gpu_gate, "probe_gpu", _fake_probe(97887, 1000, 0))
    result = gpu_gate.check_gpu_gate(str(tmp_path))
    assert not result["ok"]
    assert result["checks"]["owner_armed"] is False


def test_gate_red_lane_lock(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / gpu_gate.LANE_LOCK_NAME).write_text("locked\n", encoding="utf-8")
    _arm_owner(tmp_path)
    monkeypatch.setattr(gpu_gate, "probe_gpu", _fake_probe(97887, 1000, 0))
    result = gpu_gate.check_gpu_gate(str(tmp_path))
    assert not result["ok"]
    assert result["checks"]["lane_lock_free"] is False


def test_gate_green(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _arm_owner(tmp_path)
    monkeypatch.setattr(gpu_gate, "probe_gpu", _fake_probe(97887, 1000, 0))
    result = gpu_gate.check_gpu_gate(str(tmp_path))
    assert result["ok"] is True
    assert all(result["checks"].values())


def test_gate_red_util_high(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _arm_owner(tmp_path)
    monkeypatch.setattr(gpu_gate, "probe_gpu", _fake_probe(97887, 1000, 50))
    result = gpu_gate.check_gpu_gate(str(tmp_path))
    assert not result["ok"]
    assert result["checks"]["util_ok"] is False


def test_gate_red_low_free(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _arm_owner(tmp_path)
    monkeypatch.setattr(gpu_gate, "probe_gpu", _fake_probe(8151, 5000, 0))
    result = gpu_gate.check_gpu_gate(str(tmp_path))
    assert not result["ok"]
    assert result["checks"]["free_mib_ok"] is False


def test_marker_requires_named_yes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / gpu_gate.OWNER_ARMED_NAME).write_text("maybe\n", encoding="utf-8")
    monkeypatch.setattr(gpu_gate, "probe_gpu", _fake_probe(97887, 1000, 0))
    result = gpu_gate.check_gpu_gate(str(tmp_path))
    assert result["checks"]["owner_armed"] is False
    assert not result["ok"]
