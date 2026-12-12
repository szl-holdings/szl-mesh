"""SZL-KIMI-OPS32-CODEGEN-R1

propose-only guarded loop; RED preflight refuses to run; never fires; never kills
"""

import argparse
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import driver
import gpu_preflight


def run_guarded(prereg, w_master, eval_fn, out_dir, state_dir, require_gpu=True):
    p = gpu_preflight.preflight(state_dir, require_gpu)
    if not p['ok']:
        os.makedirs(out_dir, exist_ok=True)
        result = {'verdict': 'RED_PREFLIGHT', 'fired': False, 'preflight': p}
        with open(os.path.join(out_dir, 'preflight_RED.json'), 'w') as f:
            json.dump(result, f, indent=1, sort_keys=True, default=str)
        return result
    summary = driver.run_loop(prereg, w_master, eval_fn, out_dir)
    return {
        'verdict': summary.get('final_verdict'),
        'fired': True,
        'preflight': p,
        'summary': {k: v for k, v in summary.items() if k != 'W_master'},
    }


def _build_demo():
    import test_fixture as fx
    prereg = fx.make_prereg()
    m, n, seed = prereg['matrix']['m'], prereg['matrix']['n'], prereg['matrix']['seed']
    rng = random.Random(seed)
    w_master = [[rng.uniform(-1, 1) for _ in range(n)] for _ in range(m)]
    eval_fn = lambda *a, **k: {'acc': 1.0}
    return prereg, w_master, eval_fn


def main():
    parser = argparse.ArgumentParser(description='Propose-only guarded loop wrapper.')
    parser.add_argument('--state-dir', default='mesh')
    parser.add_argument('--out-dir', default='ouroboros_guarded_out')
    parser.add_argument('--no-gpu', action='store_true')
    args = parser.parse_args()
    prereg, w, ev = _build_demo()
    result = run_guarded(prereg, w, ev, args.out_dir, args.state_dir,
                         require_gpu=not args.no_gpu)
    print(json.dumps(result, indent=1, sort_keys=True, default=str))
    return 0 if (result['fired'] and result['verdict'] == 'PASS') else 1


if __name__ == '__main__':
    raise SystemExit(main())
