#!/usr/bin/env python3
"""Validate the artifact store in this repository.

Hard failures (non-zero exit):
  - a .json file that cannot be parsed
  - a .sh file that fails `bash -n`
  - a .py file that fails to compile

Warnings only (reported, never fail):
  - UTF-8 BOM at the start of a .json file
  - two or more .json files with identical content

The BOM and duplicate checks are warnings on purpose. Six files arrived with a BOM,
written by Windows PowerShell, and they are valid JSON; three census files are
byte-identical. Both are pre-existing conditions recorded here rather than silently
tolerated, and neither should turn a log archive red. Anything that actually breaks
parsing does fail.
"""

from __future__ import annotations

import collections
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP = {".git"}


def _walk(suffix: str):
    for path in ROOT.rglob(f"*{suffix}"):
        if any(part in SKIP for part in path.parts):
            continue
        if path.is_file():
            yield path


def check_json() -> list[str]:
    errors: list[str] = []
    bom: list[str] = []
    by_hash: dict[str, list[str]] = collections.defaultdict(list)

    for path in _walk(".json"):
        raw = path.read_bytes()
        rel = path.relative_to(ROOT)
        if raw.startswith(b"\xef\xbb\xbf"):
            bom.append(str(rel))
        try:
            json.loads(raw.decode("utf-8-sig"))
        except Exception as exc:  # noqa: BLE001 - report every failure verbatim
            errors.append(f"{rel}: {exc}")
        by_hash[hashlib.sha256(raw).hexdigest()].append(str(rel))

    if bom:
        print(f"warning: {len(bom)} JSON file(s) carry a UTF-8 BOM (valid, PowerShell artifact)")
        for rel in sorted(bom):
            print(f"  bom: {rel}")

    duplicates = {h: v for h, v in by_hash.items() if len(v) > 1}
    if duplicates:
        print(f"warning: {len(duplicates)} group(s) of JSON files with identical content")
        for digest, paths in sorted(duplicates.items()):
            print(f"  duplicate {digest[:12]}: {', '.join(sorted(paths))}")

    return errors


def check_shell() -> list[str]:
    errors: list[str] = []
    for path in _walk(".sh"):
        result = subprocess.run(
            ["bash", "-n", str(path)], capture_output=True, text=True
        )
        if result.returncode != 0:
            errors.append(f"{path.relative_to(ROOT)}: {result.stderr.strip()}")
    return errors


def check_python() -> list[str]:
    errors: list[str] = []
    for path in _walk(".py"):
        try:
            compile(path.read_text(encoding="utf-8", errors="replace"), str(path), "exec")
        except SyntaxError as exc:
            errors.append(f"{path.relative_to(ROOT)}: {exc}")
    return errors


def main() -> int:
    errors = check_json() + check_shell() + check_python()
    if errors:
        print(f"\n{len(errors)} error(s):", file=sys.stderr)
        for line in errors:
            print(f"  {line}", file=sys.stderr)
        return 1
    print("\nall artifacts valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
