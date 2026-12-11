"""GPU preflight wiring for the Ouroboros loop.

Nonce: SZL-KIMI-OPS31-CODEGEN-R3

This module is propose-only preflight; never fires; never kills. It is a
read-only wiring layer around ``gpu_gate``: it evaluates the GPU gate and the
owner-armed state, records a fail-closed verdict, and stops. It never starts a
training run and never terminates processes.
"""

import argparse
import json
import os
import sys

try:
    from . import gpu_gate
except ImportError:
    sys.path.insert(0, os.path.dirname(__file__))
    import gpu_gate


def preflight(state_dir: str, require_gpu: bool = True) -> dict:
    """Evaluate the fail-closed GPU gate without firing or killing anything."""
    gate = gpu_gate.check_gpu_gate(state_dir)
    return {
        'ok': gate['ok'],
        'reasons': gate['reasons'],
        'gpu': gate.get('gpu'),
        'checks': gate.get('checks'),
        'require_gpu': require_gpu,
        'verdict': 'GREEN' if gate['ok'] else 'RED',
    }


def enforce_preflight(state_dir: str, require_gpu: bool = True) -> None:
    """Fail closed unless the GPU gate is green and the owner has armed it."""
    p = preflight(state_dir, require_gpu=require_gpu)
    if not p['ok']:
        reasons = p['reasons']
        if isinstance(reasons, (list, tuple)):
            detail = '; '.join(str(reason) for reason in reasons)
        else:
            detail = str(reasons)
        raise SystemExit(
            'Preflight RED (fail-closed; training not armed): ' + detail
        )


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Propose-only Ouroboros GPU preflight; never fires or kills.'
    )
    parser.add_argument('--state-dir', default='mesh')
    parser.add_argument(
        '--no-gpu',
        action='store_true',
        help='Set require_gpu=False for CPU-only documentation runs.',
    )
    args = parser.parse_args()

    result = preflight(args.state_dir, require_gpu=not args.no_gpu)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
