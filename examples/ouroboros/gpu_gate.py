"""SZL-KIMI-OPS31-CODEGEN-R1

Read-only GPU fire gate probe for the ouroboros example; read-only; never kills processes; never fires training.
"""

import argparse
import json
import os
import subprocess
import sys

try:
    from . import approval_check as _approval_check
except ImportError:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import approval_check as _approval_check

MIN_FREE_MIB = 61440
MAX_UTIL_PCT = 5
LANE_LOCK_NAME = 'lane.lock'
OWNER_ARMED_NAME = 'owner_armed.marker'


def probe_gpu() -> dict:
    """Probe the first GPU via nvidia-smi, failing closed on any error."""
    try:
        result = subprocess.run(
            [
                'nvidia-smi',
                '--query-gpu=memory.total,memory.used,utilization.gpu',
                '--format=csv,noheader,nounits',
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        first_line = result.stdout.splitlines()[0]
        total_s, used_s, util_s = [part.strip() for part in first_line.split(',')]
        total_mib = float(total_s)
        used_mib = float(used_s)
        util_pct = float(util_s)
        return {
            'ok': True,
            'reason': '',
            'total_mib': total_mib,
            'used_mib': used_mib,
            'free_mib': total_mib - used_mib,
            'util_pct': util_pct,
        }
    except Exception as e:
        return {
            'ok': False,
            'reason': str(e)[:200],
            'total_mib': 0.0,
            'used_mib': 0.0,
            'free_mib': 0.0,
            'util_pct': 100.0,
        }


def check_gpu_gate(
    state_dir: str,
    min_free_mib: float = MIN_FREE_MIB,
    max_util_pct: float = MAX_UTIL_PCT,
    allowed_signers=None,
    now=None,
) -> dict:
    """Evaluate all fail-closed GPU gate checks without changing any state."""
    gpu = probe_gpu()
    reasons = []

    lane_lock_free = not os.path.exists(os.path.join(state_dir, LANE_LOCK_NAME))

    # The legacy owner_armed.marker "yes" file is agent-writable and is NOT
    # trusted. Arming requires a signed owner approval record (see
    # approval_check.py); any verification problem fails closed.
    try:
        owner_armed, approval_reason = _approval_check.verify_owner_approval(
            state_dir, allowed_signers=allowed_signers, now=now
        )
    except Exception as exc:
        owner_armed, approval_reason = False, 'approval check failed closed: ' + str(exc)[:120]
    legacy_marker_present = os.path.exists(os.path.join(state_dir, OWNER_ARMED_NAME))

    free_mib_ok = gpu['free_mib'] >= min_free_mib
    util_ok = gpu['util_pct'] < max_util_pct

    checks = {
        'lane_lock_free': lane_lock_free,
        'owner_armed': owner_armed,
        'free_mib_ok': free_mib_ok,
        'util_ok': util_ok,
    }

    if not gpu['ok']:
        reasons.append('GPU probe failed: ' + gpu['reason'])
    if not lane_lock_free:
        reasons.append('Lane lock is present: ' + LANE_LOCK_NAME)
    if not owner_armed:
        reasons.append('Owner approval not verified: ' + approval_reason)
        if legacy_marker_present:
            reasons.append(
                'Legacy owner_armed.marker ignored: agent-writable files are not approval'
            )
    if not free_mib_ok:
        reasons.append(
            'Free GPU memory %.1f MiB is below required %.1f MiB'
            % (gpu['free_mib'], min_free_mib)
        )
    if not util_ok:
        reasons.append(
            'GPU utilization %.1f%% is not below %.1f%%'
            % (gpu['util_pct'], max_util_pct)
        )

    ok = gpu['ok'] and all(checks.values())
    return {'ok': ok, 'reasons': reasons, 'gpu': gpu, 'checks': checks}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state-dir', default='mesh')
    args = parser.parse_args()
    report = check_gpu_gate(args.state_dir)
    print(json.dumps(report, indent=1, sort_keys=True))
    return 0 if report['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
