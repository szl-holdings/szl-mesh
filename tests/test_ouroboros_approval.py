"""Tests: the GPU gate rejects agent-writable approval and accepts an owner-signed record."""

import datetime
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = REPO_ROOT / "examples" / "ouroboros"
if str(EXAMPLES) not in sys.path:
    sys.path.insert(0, str(EXAMPLES))

import approval_check  # noqa: E402
import gpu_gate  # noqa: E402

NS = approval_check.SIGNATURE_NAMESPACE
NOW = datetime.datetime(2026, 12, 15, 12, 0, 0, tzinfo=datetime.timezone.utc)


def _z(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def _keygen(path):
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(path)], check=True)
    return Path(str(path) + ".pub").read_text().split()[:2]


def _allowed(path, principal, pub):
    path.write_text('%s namespaces="%s" %s %s\n' % (principal, NS, pub[0], pub[1]))
    return str(path)


def _record(**over):
    rec = {
        "schema": approval_check.SCHEMA, "scope": approval_check.SCOPE, "approver": "stephen",
        "issued_at": _z(NOW - datetime.timedelta(minutes=5)),
        "expires_at": _z(NOW + datetime.timedelta(hours=2)),
    }
    rec.update(over)
    return rec


def _write_signed(state, rec, key):
    state.mkdir(exist_ok=True)
    rp = state / approval_check.APPROVAL_NAME
    rp.write_text(json.dumps(rec, sort_keys=True))
    subprocess.run(["ssh-keygen", "-q", "-Y", "sign", "-f", str(key), "-n", NS, str(rp)], check=True)
    assert (state / approval_check.SIGNATURE_NAME).exists()


@pytest.fixture()
def env(tmp_path):
    assert shutil.which("ssh-keygen"), "ssh-keygen is required for these tests"
    owner = tmp_path / "owner"
    agent = tmp_path / "agent"
    opub = _keygen(owner)
    _keygen(agent)
    allowed = _allowed(tmp_path / "allowed_signers", "stephen", opub)
    return {"tmp": tmp_path, "owner": owner, "agent": agent, "allowed": allowed, "state": tmp_path / "state"}


def test_valid_owner_signed_record_passes(env):
    _write_signed(env["state"], _record(), env["owner"])
    ok, why = approval_check.verify_owner_approval(str(env["state"]), env["allowed"], now=NOW)
    assert ok, why


def test_agent_written_yes_file_is_rejected(env):
    env["state"].mkdir()
    (env["state"] / gpu_gate.OWNER_ARMED_NAME).write_text("yes\n# stephen said yes\n")
    ok, _ = approval_check.verify_owner_approval(str(env["state"]), env["allowed"], now=NOW)
    assert not ok


def test_unsigned_agent_record_is_rejected(env):
    env["state"].mkdir()
    (env["state"] / approval_check.APPROVAL_NAME).write_text(json.dumps(_record()))
    (env["state"] / approval_check.SIGNATURE_NAME).write_text("forged")
    ok, _ = approval_check.verify_owner_approval(str(env["state"]), env["allowed"], now=NOW)
    assert not ok


def test_record_signed_by_agent_key_is_rejected(env):
    _write_signed(env["state"], _record(), env["agent"])
    ok, _ = approval_check.verify_owner_approval(str(env["state"]), env["allowed"], now=NOW)
    assert not ok


def test_tampered_record_is_rejected(env):
    _write_signed(env["state"], _record(), env["owner"])
    rp = env["state"] / approval_check.APPROVAL_NAME
    rp.write_text(json.dumps(_record(expires_at=_z(NOW + datetime.timedelta(hours=20)))))
    ok, _ = approval_check.verify_owner_approval(str(env["state"]), env["allowed"], now=NOW)
    assert not ok


@pytest.mark.parametrize("over", [
    {"expires_at": "2026-12-15T11:00:00Z"},
    {"issued_at": "2026-12-15T13:00:00Z", "expires_at": "2026-12-15T14:00:00Z"},
    {"expires_at": "2026-12-17T12:00:00Z"},
    {"scope": "merge"},
    {"schema": "other"},
    {"approver": "-oProxyCommand=x"},
    {"issued_at": "not-a-time"},
])
def test_signed_but_invalid_records_are_rejected(env, over):
    _write_signed(env["state"], _record(**over), env["owner"])
    ok, _ = approval_check.verify_owner_approval(str(env["state"]), env["allowed"], now=NOW)
    assert not ok


def test_shipped_allowed_signers_has_no_keys_so_everything_fails_closed(env):
    _write_signed(env["state"], _record(), env["owner"])
    assert not approval_check._has_trusted_key(approval_check.DEFAULT_ALLOWED_SIGNERS)
    ok, why = approval_check.verify_owner_approval(str(env["state"]), now=NOW)
    assert not ok and "no trusted approver key" in why


def test_missing_ssh_keygen_fails_closed(env, monkeypatch):
    _write_signed(env["state"], _record(), env["owner"])
    monkeypatch.setenv("PATH", str(env["tmp"]))
    ok, _ = approval_check.verify_owner_approval(str(env["state"]), env["allowed"], now=NOW)
    assert not ok


def _green_gpu(monkeypatch):
    monkeypatch.setattr(gpu_gate, "probe_gpu", lambda: {
        "ok": True, "reason": "", "total_mib": 81920.0, "used_mib": 100.0,
        "free_mib": 81820.0, "util_pct": 0.0})


def test_gate_ignores_legacy_yes_marker(env, monkeypatch):
    _green_gpu(monkeypatch)
    env["state"].mkdir()
    (env["state"] / gpu_gate.OWNER_ARMED_NAME).write_text("yes\n")
    report = gpu_gate.check_gpu_gate(str(env["state"]), allowed_signers=env["allowed"], now=NOW)
    assert report["ok"] is False and report["checks"]["owner_armed"] is False
    assert any("Legacy owner_armed.marker ignored" in r for r in report["reasons"])


def test_gate_green_only_with_owner_signed_record(env, monkeypatch):
    _green_gpu(monkeypatch)
    _write_signed(env["state"], _record(), env["owner"])
    report = gpu_gate.check_gpu_gate(str(env["state"]), allowed_signers=env["allowed"], now=NOW)
    assert report["ok"] is True and report["checks"]["owner_armed"] is True


def test_gate_stays_red_with_valid_record_when_lane_locked(env, monkeypatch):
    _green_gpu(monkeypatch)
    _write_signed(env["state"], _record(), env["owner"])
    (env["state"] / gpu_gate.LANE_LOCK_NAME).write_text("")
    report = gpu_gate.check_gpu_gate(str(env["state"]), allowed_signers=env["allowed"], now=NOW)
    assert report["ok"] is False
