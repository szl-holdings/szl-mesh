"""SZL-KIMI-OPS33-CODEGEN-R1

guarded CLI entrypoint; RED preflight exits 1 without running the loop.
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from run_guarded import _build_demo, run_guarded


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Run the ouroboros loop through the guarded entrypoint."
    )
    parser.add_argument("--state-dir", default="mesh")
    parser.add_argument("--out-dir", default="ouroboros_out")
    parser.add_argument("--no-gpu", action="store_true")
    args = parser.parse_args(argv)

    prereg, w, ev = _build_demo()
    result = run_guarded(
        prereg,
        w,
        ev,
        args.out_dir,
        args.state_dir,
        require_gpu=not args.no_gpu,
    )
    print(json.dumps(result, indent=1, sort_keys=True, default=str))
    return 0 if (result.get("fired") and result.get("verdict") == "PASS") else 1


if __name__ == "__main__":
    raise SystemExit(main())
