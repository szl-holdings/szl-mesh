"""SZL-KIMI-OPS31-CODEGEN-R1

Read-only GPU fire gate probe for the ouroboros example; read-only; never kills processes; never fires training.
"""

import argparse
import json
import os
import subprocess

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
) -> dict:
    """Evaluate all fail-closed GPU gate checks without changing any state."""
    gpu = probe_gpu()
    reasons = []

    lane_lock_free = not os.path.exists(os.path.join(state_dir, LANE_LOCK_NAME))

    owner_armed = False
    marker_path = os.path.join(state_dir, OWNER_ARMED_NAME)
    try:
        if os.path.exists(marker_path):
            with open(marker_path, 'r', encoding='utf-8') as marker_file:
                owner_armed = any(
                    line.strip().lower() == 'yes' for line in marker_file
                )
    except Exception:
        owner_armed = False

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
        reasons.append('Owner armed marker is missing or not named-yes')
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
