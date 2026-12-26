#!/usr/bin/env python3
"""Rebuild phase_learn/1.0.1 from archived 1.0.0 with exactly the two LAP247-recorded fixes.
D1: SIBLING_PATTERN gains train_wave. D2: LEAKY_MIX_SHAS denylist + mix_not_leaky refusal gate."""
import hashlib, pathlib

src = pathlib.Path.home() / "szl_prod/r62src/phase_learn_1.0.0.py"
dst = pathlib.Path.home() / "szl_prod/lane/phase_learn.py"
dst.parent.mkdir(parents=True, exist_ok=True)
t = src.read_text()

def sub(old, new, label):
    global t
    assert t.count(old) == 1, f"{label}: expected 1 occurrence, found {t.count(old)}"
    t = t.replace(old, new)
    print(f"PATCH {label}: applied")

sub('SIBLING_PATTERN = "phase_learn|train_r|eval_gate|entrypoints.sft"',
    'SIBLING_PATTERN = "phase_learn|train_r|train_wave|eval_gate|entrypoints.sft"', "D1 sibling pattern")
sub('PREREG_MIX_SHA = "4ad7ac918d49d1c94a7ebebc459bb38e93de242bb7caa348541ab8cf3df67fca"',
    'PREREG_MIX_SHA = "4ad7ac918d49d1c94a7ebebc459bb38e93de242bb7caa348541ab8cf3df67fca"\n'
    '# v1 mix: every ABSTAIN row carries a literal ABSTAIN: prefix. That is a label channel.\n'
    'LEAKY_MIX_SHAS = {"4ad7ac918d49d1c94a7ebebc459bb38e93de242bb7caa348541ab8cf3df67fca"}',
    "D2 leaky denylist")
sub('VERSION = "phase_learn/1.0.0"', 'VERSION = "phase_learn/1.0.1"', "version bump")
sub("def main(argv=None):\n    args = build_parser().parse_args(argv)",
    "def mix_not_leaky(mix_sha):\n"
    "    if not mix_sha or mix_sha == PREREG_MIX_SHA or mix_sha in LEAKY_MIX_SHAS:\n"
    "        return (False, \"pin is a known leaky mix or the default pin: v1 ABSTAIN:/ANSWER: prefix is a label channel, not a corpus cosmetic\")\n"
    "    return (True, \"pin is not on the leaky denylist\")\n"
    "\n\n"
    "def main(argv=None):\n"
    "    args = build_parser().parse_args(argv)\n"
    "    ok_leak, why_leak = mix_not_leaky(args.mix_sha)\n"
    "    if not ok_leak and not (args.check or args.smoke or args.self_test):\n"
    "        print(\"REFUSED mix_not_leaky false: \" + why_leak)\n"
    "        return 9",
    "D2 mix_not_leaky gate")

dst.write_text(t)
print("WROTE", dst, len(t), "bytes")
print("SHA256", hashlib.sha256(t.encode()).hexdigest())
print("TARGET b4d5b498670bdec42351335a155e3b0e8dfac180ac09c3a28cb0b24d640315ca (recorded 1.0.1)")
