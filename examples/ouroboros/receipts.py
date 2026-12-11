"""Receipts for the QLoRA ouroboros loop (PR #158).

This module is a propose-only reference implementation. It provides
deterministic JSON canonicalisation, SHA-256 helpers, hash-chained receipts,
and an exact readback check (the IRON RULE: a receipt is only valid if the
bytes on disk hash to exactly the expected digest).

Conformance labels follow PR #156:
    L0 - schema/shape only
    L1 - deterministic local execution
    L2 - chained receipt verification
    L3 - full loop conformance (default for new receipts)

Standard library only. No network, no GPU, no import-time side effects.
"""

from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from typing import Any

__all__ = [
    "canonical_json",
    "sha256_bytes",
    "sha256_file",
    "make_receipt",
    "write_receipt",
    "readback_exact",
    "verify_chain",
]

_LEVELS = ("L0", "L1", "L2", "L3")
_HEX64 = frozenset("0123456789abcdef")


def canonical_json(obj: Any) -> str:
    """Return the canonical JSON encoding of *obj*.

    Canonical form is ``json.dumps`` with sorted keys, tight separators,
    and ASCII escaping so that hashing is stable across platforms.
    Raises ValueError on non-serialisable input.
    """
    try:
        return json.dumps(
            obj,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise ValueError(f"canonical_json: not serialisable: {exc}") from exc


def sha256_bytes(b: bytes) -> str:
    """Return the lowercase hex SHA-256 digest of *b*."""
    if not isinstance(b, (bytes, bytearray, memoryview)):
        raise ValueError("sha256_bytes: expected bytes-like input")
    return hashlib.sha256(bytes(b)).hexdigest()


def sha256_file(path: str) -> str:
    """Return the lowercase hex SHA-256 digest of the file at *path*.

    Reads in chunks; raises ValueError if the path is not a readable file.
    """
    if not isinstance(path, (str, os.PathLike)):
        raise ValueError("sha256_file: path must be str or PathLike")
    p = os.fspath(path)
    if not os.path.isfile(p):
        raise ValueError(f"sha256_file: not a file: {p!r}")
    h = hashlib.sha256()
    try:
        with open(p, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
    except OSError as exc:
        raise ValueError(f"sha256_file: unreadable {p!r}: {exc}") from exc
    return h.hexdigest()


def _is_sha(value: Any) -> bool:
    """True if *value* looks like a lowercase hex SHA-256 digest."""
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(c in _HEX64 for c in value)
    )


def _utc_now() -> str:
    """Current UTC time as an ISO-8601 Z string (seconds precision)."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def make_receipt(
    cycle_id: str,
    prev_receipt_sha: str,
    master_sha: str,
    artifact_sha: str,
    adapter_sha: str,
    eval_sha: str,
    verdict: str,
    level: str = "L3",
    utc: str | None = None,
) -> dict:
    """Build a hash-chained ouroboros receipt.

    Fields: cycle_id, prev_receipt_sha, master_sha, artifact_sha,
    adapter_sha, eval_sha, verdict, level, utc, and ``chain`` -- the
    SHA-256 of the canonical JSON of every other field, which is what
    the next cycle's ``prev_receipt_sha`` must equal.

    ``prev_receipt_sha`` may be the empty string for the genesis cycle;
    all other digest fields must be 64-char lowercase hex.
    """
    if not isinstance(cycle_id, str) or not cycle_id.strip():
        raise ValueError("make_receipt: cycle_id must be a non-empty string")
    if any(sep in cycle_id for sep in ("/", "\\", "..")):
        raise ValueError("make_receipt: cycle_id must be a plain identifier")
    if prev_receipt_sha != "" and not _is_sha(prev_receipt_sha):
        raise ValueError("make_receipt: prev_receipt_sha must be '' or sha256 hex")
    for name, digest in (
        ("master_sha", master_sha),
        ("artifact_sha", artifact_sha),
        ("adapter_sha", adapter_sha),
        ("eval_sha", eval_sha),
    ):
        if not _is_sha(digest):
            raise ValueError(f"make_receipt: {name} must be sha256 hex")
    if not isinstance(verdict, str) or not verdict.strip():
        raise ValueError("make_receipt: verdict must be a non-empty string")
    if level not in _LEVELS:
        raise ValueError(f"make_receipt: level must be one of {_LEVELS}")
    if utc is None:
        utc = _utc_now()
    if not isinstance(utc, str) or not utc.strip():
        raise ValueError("make_receipt: utc must be a non-empty string")

    receipt = {
        "cycle_id": cycle_id,
        "prev_receipt_sha": prev_receipt_sha,
        "master_sha": master_sha,
        "artifact_sha": artifact_sha,
        "adapter_sha": adapter_sha,
        "eval_sha": eval_sha,
        "verdict": verdict,
        "level": level,
        "utc": utc,
    }
    receipt["chain"] = sha256_bytes(canonical_json(receipt).encode("utf-8"))
    return receipt


def _receipts_dir(out_dir: str) -> str:
    """Return the receipts/ouroboros directory under *out_dir*."""
    if not isinstance(out_dir, (str, os.PathLike)):
        raise ValueError("out_dir must be str or PathLike")
    return os.path.join(os.fspath(out_dir), "receipts", "ouroboros")


def write_receipt(out_dir: str, receipt: dict) -> str:
    """Write *receipt* to receipts/ouroboros/<cycle_id>.receipt.json.

    The file content is the canonical JSON encoding (UTF-8, no trailing
    newline). After writing, the EXACT readback IRON RULE is enforced:
    the file is re-read and its SHA-256 must equal the digest of the
    canonical encoding, otherwise ValueError is raised.
    Returns the path written.
    """
    if not isinstance(receipt, dict):
        raise ValueError("write_receipt: receipt must be a dict")
    cycle_id = receipt.get("cycle_id")
    if not isinstance(cycle_id, str) or not cycle_id.strip():
        raise ValueError("write_receipt: receipt.cycle_id missing")
    if any(sep in cycle_id for sep in ("/", "\\", "..")):
        raise ValueError("write_receipt: unsafe cycle_id")
    if not _is_sha(receipt.get("chain")):
        raise ValueError("write_receipt: receipt.chain must be sha256 hex")

    payload = canonical_json(receipt).encode("utf-8")
    expected = sha256_bytes(payload)

    directory = _receipts_dir(out_dir)
    try:
        os.makedirs(directory, exist_ok=True)
    except OSError as exc:
        raise ValueError(f"write_receipt: cannot create {directory!r}: {exc}") from exc

    path = os.path.join(directory, f"{cycle_id}.receipt.json")
    try:
        with open(path, "wb") as fh:
            fh.write(payload)
            fh.flush()
            os.fsync(fh.fileno())
    except OSError as exc:
        raise ValueError(f"write_receipt: cannot write {path!r}: {exc}") from exc

    if not readback_exact(path, expected):
        raise ValueError(f"write_receipt: IRON RULE readback failed for {path!r}")
    return path


def readback_exact(path: str, expected_sha: str) -> bool:
    """Re-read *path* from disk and compare its SHA-256 to *expected_sha*.

    EXACT comparison only -- no normalisation, no tolerance. Returns
    False on any mismatch or unreadable/missing file; raises ValueError
    only for malformed arguments.
    """
    if not _is_sha(expected_sha):
        raise ValueError("readback_exact: expected_sha must be sha256 hex")
    if not isinstance(path, (str, os.PathLike)):
        raise ValueError("readback_exact: path must be str or PathLike")
    try:
        actual = sha256_file(path)
    except ValueError:
        return False
    return actual == expected_sha


def _load_receipt(path: str) -> dict:
    """Load and minimally validate one receipt file."""
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
        obj = json.loads(raw.decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"invalid receipt {path!r}: {exc}") from exc
    if not isinstance(obj, dict):
        raise ValueError(f"invalid receipt {path!r}: not an object")
    return obj


def verify_chain(out_dir: str) -> tuple[bool, list]:
    """Walk receipts in sorted cycle order and verify the hash chain.

    Checks, for each receipts/ouroboros/*.receipt.json under *out_dir*:
      1. the file re-hashes EXACTLY to its canonical encoding (IRON RULE);
      2. ``chain`` equals SHA-256 of the canonical receipt minus ``chain``;
      3. ``prev_receipt_sha`` equals the previous receipt's ``chain``
         (empty string required for the first receipt in sorted order).

    Returns ``(ok, details)`` where *details* is a list of per-cycle dicts
    with keys cycle_id, path, ok, and error (None when ok). A missing or
    empty receipts directory yields ``(False, [...])`` -- fail closed.
    """
    directory = _receipts_dir(out_dir)
    details: list[dict] = []

    if not os.path.isdir(directory):
        return False, [{"cycle_id": None, "path": directory, "ok": False,
                        "error": "receipts directory missing"}]

    names = sorted(
        n for n in os.listdir(directory) if n.endswith(".receipt.json")
    )
    if not names:
        return False, [{"cycle_id": None, "path": directory, "ok": False,
                        "error": "no receipts found"}]

    prev_chain = ""
    all_ok = True
    for name in names:
        path = os.path.join(directory, name)
        cycle_id = name[: -len(".receipt.json")]
        entry = {"cycle_id": cycle_id, "path": path, "ok": False, "error": None}
        details.append(entry)
        try:
            receipt = _load_receipt(path)
            if receipt.get("cycle_id") != cycle_id:
                raise ValueError("cycle_id does not match filename")
            if receipt.get("level") not in _LEVELS:
                raise ValueError("unknown conformance level")

            # IRON RULE: bytes on disk must hash exactly to canonical form.
            expected_file_sha = sha256_bytes(
                canonical_json(receipt).encode("utf-8")
            )
            if not readback_exact(path, expected_file_sha):
                raise ValueError("readback not EXACT (non-canonical bytes)")

            chain = receipt.get("chain")
            if not _is_sha(chain):
                raise ValueError("missing/invalid chain field")
            body = {k: v for k, v in receipt.items() if k != "chain"}
            recomputed = sha256_bytes(canonical_json(body).encode("utf-8"))
            if recomputed != chain:
                raise ValueError("chain digest mismatch")

            if receipt.get("prev_receipt_sha") != prev_chain:
                raise ValueError(
                    f"prev_receipt_sha mismatch (expected {prev_chain!r})"
                )
            entry["ok"] = True
            prev_chain = chain
        except ValueError as exc:
            entry["error"] = str(exc)
            all_ok = False
            # Fail closed: subsequent links cannot be trusted.
            prev_chain = "\x00broken"

    return all_ok, details
