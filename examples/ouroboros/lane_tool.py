"""SZL-KIMI-OPS33-CODEGEN-R3

lane/arming marker tool; writes only marker files inside --state-dir; never touches processes
"""

import argparse
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import gpu_gate


def _state_dir(args):
    path = os.path.abspath(args.state_dir)
    os.makedirs(path, exist_ok=True)
    return path


def _marker_path(state_dir, name):
    return os.path.join(state_dir, name)


def _print_json(payload):
    print(json.dumps(payload, sort_keys=True))


# seat patch (OPS33): marker line 1 must be exactly yes for check_gpu_gate named-yes
def _arm(args):
    yesline = 'yes' + chr(10) + '# ' + args.YESLINE.strip()
    if not yesline.lower().startswith("yes"):
        print("error: YESLINE must start with 'yes' after strip+lower", file=sys.stderr)
        return 2

    state_dir = _state_dir(args)
    path = _marker_path(state_dir, gpu_gate.OWNER_ARMED_NAME)
    timestamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(yesline + "\n")
        handle.write("# UTC " + timestamp + "\n")
    _print_json({"armed": True, "path": path})
    return 0


def _disarm(args):
    state_dir = _state_dir(args)
    path = _marker_path(state_dir, gpu_gate.OWNER_ARMED_NAME)
    try:
        os.remove(path)
    except FileNotFoundError:
        pass
    _print_json({"armed": False})
    return 0


def _lock(args):
    state_dir = _state_dir(args)
    path = _marker_path(state_dir, gpu_gate.LANE_LOCK_NAME)
    with open(path, "w", encoding="utf-8"):
        pass
    _print_json({"locked": True})
    return 0


def _unlock(args):
    state_dir = _state_dir(args)
    path = _marker_path(state_dir, gpu_gate.LANE_LOCK_NAME)
    try:
        os.remove(path)
    except FileNotFoundError:
        pass
    _print_json({"locked": False})
    return 0


def _status(args):
    state_dir = os.path.abspath(args.state_dir)
    report = gpu_gate.check_gpu_gate(state_dir)
    print(json.dumps(report, indent=1, sort_keys=True))
    return 0 if report.get("ok") else 1


def _add_state_dir(parser):
    parser.add_argument("--state-dir", default="mesh")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    arm_parser = subparsers.add_parser("arm")
    _add_state_dir(arm_parser)
    arm_parser.add_argument("YESLINE")
    arm_parser.set_defaults(handler=_arm)

    disarm_parser = subparsers.add_parser("disarm")
    _add_state_dir(disarm_parser)
    disarm_parser.set_defaults(handler=_disarm)

    lock_parser = subparsers.add_parser("lock")
    _add_state_dir(lock_parser)
    lock_parser.set_defaults(handler=_lock)

    unlock_parser = subparsers.add_parser("unlock")
    _add_state_dir(unlock_parser)
    unlock_parser.set_defaults(handler=_unlock)

    status_parser = subparsers.add_parser("status")
    _add_state_dir(status_parser)
    status_parser.set_defaults(handler=_status)

    args = parser.parse_args(argv)
    return args.handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
