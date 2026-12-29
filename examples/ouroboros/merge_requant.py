"""Reference implementation of the QLoRA ouroboros merge/re-quantization loop.

This module is a PROPOSE-ONLY, pure-Python reference for the algorithm described
in PR #158 (docs/nemotron/ouroboros-loop-qlora-spec.md). It is intentionally
slow, explicit, and dependency-free so that the numerics can be reviewed and
tested without numpy/torch, a GPU, or any network access.

Conventions:
    * Matrices are row-major list-of-lists of floats.
    * All public functions are total and fail-closed: any shape mismatch,
      ragged matrix, or non-finite input raises ValueError.
    * The merged master weights are rounded to bfloat16 precision ("BF16
      master"), and the re-quantized artifact is also bf16-rounded.
"""

from __future__ import annotations

import math
import struct

__all__ = [
    "matmul",
    "add_scaled",
    "bf16",
    "merge_delta",
    "NF4_CODEBOOK",
    "quantize_nf4",
    "dequantize_nf4",
    "requant",
    "drift",
]

# The 16 normalized NF4 (NormalFloat4) codebook values, in increasing order.
# These are the standard QLoRA NF4 quantiles of N(0, 1), normalized so that the
# largest magnitude is exactly 1.0 (i.e. divided by the absmax quantile).
NF4_CODEBOOK: list[float] = [
    -1.0000000000,
    -0.6961928009986877,
    -0.5250730514526367,
    -0.39491748809814453,
    -0.28444138169288635,
    -0.18477343022823334,
    -0.09105003625154495,
    0.0,
    0.07958029955625534,
    0.16093020141124725,
    0.24611230194568634,
    0.33791524171829224,
    0.44070982933044434,
    0.5626170039176941,
    0.7229568362236023,
    1.0000000000,
]

# NF4 is symmetric in use here: the normalized grid spans [-1, 1] and the
# per-row scale is row_max_abs / 7.5, so the dequantization multiplier that
# maps a normalized codebook value back to the original magnitude is 7.5.
_NF4_ABSMAX = 7.5


def _is_matrix(M: object) -> bool:
    """Return True if M is a (possibly empty) list-of-lists matrix container."""
    return isinstance(M, list) and all(isinstance(row, list) for row in M)


def _check_matrix(M: list[list[float]], name: str) -> tuple[int, int]:
    """Validate that M is a rectangular, finite matrix; return (rows, cols).

    Raises ValueError on ragged rows, non-numeric entries, or non-finite
    values. An empty outer list is a valid 0x0 matrix; rows must all have the
    same length.
    """
    if not _is_matrix(M):
        raise ValueError(f"{name} must be a list of lists of floats")
    rows = len(M)
    if rows == 0:
        return 0, 0
    cols = len(M[0])
    for i, row in enumerate(M):
        if len(row) != cols:
            raise ValueError(
                f"{name} is ragged: row 0 has {cols} cols but row {i} has {len(row)}"
            )
        for j, v in enumerate(row):
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                raise ValueError(f"{name}[{i}][{j}] is not a real number: {v!r}")
            if not math.isfinite(float(v)):
                raise ValueError(f"{name}[{i}][{j}] is not finite: {v!r}")
    return rows, cols


def _check_same_shape(
    A: list[list[float]], B: list[list[float]], name_a: str, name_b: str
) -> tuple[int, int]:
    """Validate A and B are matrices of identical shape; return (rows, cols)."""
    ra, ca = _check_matrix(A, name_a)
    rb, cb = _check_matrix(B, name_b)
    if (ra, ca) != (rb, cb):
        raise ValueError(
            f"shape mismatch: {name_a} is {ra}x{ca} but {name_b} is {rb}x{cb}"
        )
    return ra, ca


def matmul(A: list[list[float]], B: list[list[float]]) -> list[list[float]]:
    """Return the matrix product A @ B for row-major list-of-lists matrices.

    A must be (m x k) and B must be (k x n); the result is (m x n). Raises
    ValueError if the inner dimensions do not match or either input is ragged.
    The product of two empty-compatible dimensions yields an empty result.
    """
    m, k = _check_matrix(A, "A")
    k2, n = _check_matrix(B, "B")
    if m == 0:
        # A is 0x0; only a 0-row B can conform, and the product is empty.
        if k2 != 0:
            raise ValueError(
                f"shape mismatch: A is 0x0 but B has {k2} rows"
            )
        return []
    if k != k2:
        raise ValueError(
            f"shape mismatch: A is {m}x{k} but B is {k2}x{n} (inner dims differ)"
        )
    if k == 0:
        # (m x 0) @ (0 x n): with no B rows we cannot infer n, so n must be 0.
        if n != 0:
            raise ValueError("shape mismatch: cannot infer columns of empty B")
        return [[0.0 for _ in range(0)] for _ in range(m)]
    # Pre-transpose B for cache-friendly access and to keep the inner loop simple.
    Bt = [[float(B[i][j]) for i in range(k)] for j in range(n)]
    out: list[list[float]] = []
    for i in range(m):
        Ai = [float(v) for v in A[i]]
        row: list[float] = []
        for j in range(n):
            Bj = Bt[j]
            acc = 0.0
            for p in range(k):
                acc += Ai[p] * Bj[p]
            row.append(acc)
        out.append(row)
    return out


def add_scaled(
    W: list[list[float]], delta: list[list[float]], scale: float
) -> list[list[float]]:
    """Return a NEW matrix equal to W + scale * delta, elementwise.

    W and delta must have identical shapes. The inputs are not mutated. Raises
    ValueError on shape mismatch or if scale is not a finite real number.
    """
    rows, cols = _check_same_shape(W, delta, "W", "delta")
    if isinstance(scale, bool) or not isinstance(scale, (int, float)):
        raise ValueError(f"scale must be a real number, got {scale!r}")
    scale = float(scale)
    if not math.isfinite(scale):
        raise ValueError(f"scale must be finite, got {scale!r}")
    return [
        [float(W[i][j]) + scale * float(delta[i][j]) for j in range(cols)]
        for i in range(rows)
    ]


def bf16(x: float) -> float:
    """Round x to bfloat16 precision and return it as a Python float.

    Implemented by packing to IEEE-754 binary32, truncating the low 16 bits of
    the mantissa (round-toward-zero in the bfloat16 sense), and unpacking. The
    truncation is exactly the "struct pack/unpack of float32 with truncated
    mantissa" recipe; no numpy/torch dtype is involved. Non-finite input raises
    ValueError so downstream numerics stay fail-closed.
    """
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        raise ValueError(f"bf16 expects a real number, got {x!r}")
    x = float(x)
    if not math.isfinite(x):
        raise ValueError(f"bf16 expects a finite value, got {x!r}")
    try:
        bits = struct.unpack("<I", struct.pack("<f", x))[0]
    except (OverflowError, struct.error) as exc:
        raise ValueError(f"value {x!r} is not representable as float32") from exc
    # Truncate the lower 16 mantissa bits: bfloat16 keeps sign(1) + exp(8) +
    # the top 7 mantissa bits of the binary32 representation.
    truncated = bits & 0xFFFF0000
    return struct.unpack("<f", struct.pack("<I", truncated))[0]


def merge_delta(
    W: list[list[float]],
    A: list[list[float]],
    B: list[list[float]],
    alpha: float,
) -> list[list[float]]:
    """Merge a LoRA delta into W and return the bf16-rounded master weights.

    Computes W_merged = W + (alpha / r) * (B @ A), where r = len(A) is the LoRA
    rank (A is r x k, B is n x r, W is n x k). Every element of the result is
    passed through bf16() so the master weights are BF16 masters. Raises
    ValueError on any shape mismatch, r == 0, or non-finite alpha.
    """
    n, k = _check_matrix(W, "W")
    r, k2 = _check_matrix(A, "A")
    n2, r2 = _check_matrix(B, "B")
    if r == 0:
        raise ValueError("LoRA rank r = len(A) must be >= 1")
    if k2 != k:
        raise ValueError(
            f"shape mismatch: W is {n}x{k} but A is {r}x{k2} (input dims differ)"
        )
    if n2 != n or r2 != r:
        raise ValueError(
            f"shape mismatch: B must be {n}x{r} to match W and A, got {n2}x{r2}"
        )
    if isinstance(alpha, bool) or not isinstance(alpha, (int, float)):
        raise ValueError(f"alpha must be a real number, got {alpha!r}")
    alpha = float(alpha)
    if not math.isfinite(alpha):
        raise ValueError(f"alpha must be finite, got {alpha!r}")
    scale = alpha / float(r)
    delta = matmul(B, A)  # (n x r) @ (r x k) -> (n x k)
    merged = add_scaled(W, delta, scale)
    return [[bf16(v) for v in row] for row in merged]


def _nearest_nf4_code(normalized: float) -> int:
    """Return the index of the NF4 codebook value nearest to `normalized`.

    Ties are broken toward the lower index (deterministic). `normalized` is
    expected to lie in [-1, 1]; values outside are clamped to the nearest
    endpoint code, which keeps quantization total for any finite input.
    """
    best_idx = 0
    best_dist = abs(normalized - NF4_CODEBOOK[0])
    for idx in range(1, len(NF4_CODEBOOK)):
        dist = abs(normalized - NF4_CODEBOOK[idx])
        if dist < best_dist:
            best_dist = dist
            best_idx = idx
    return best_idx


def quantize_nf4(
    W: list[list[float]],
) -> tuple[
    list[list[int]],
    list[float],
    list[float],
    float,
    float,
]:
    """Quantize W to 4-bit NF4 codes with per-row scales and double quantization.

    Returns (codes, row_scales, row_zp, double_quant_scale, double_quant_zp):

      * codes: list[list[int]] of NF4 codebook indices in [0, 15], same shape
        as W.
      * row_scales: the *double-quantized* (integer-valued, as floats) per-row
        scale codes. The true per-row scale before double quantization is
        row_max_abs / 7.5.
      * row_zp: per-row zero points. NF4 here is symmetric, so every row zero
        point is 0.0; it is retained in the signature for spec compatibility.
      * double_quant_scale / double_quant_zp: the affine parameters of the
        second-level quantization applied to the row scales themselves. The
        stored row_scales satisfy
            stored = round((true_scale - double_quant_zp) / double_quant_scale)
        and dequantize_nf4 inverts this mapping.

    A row that is entirely zero has true scale 0.0; it is encoded with the
    neutral stored scale and decodes to exact zeros. Empty matrices yield empty
    codes/scales and a neutral (1.0, 0.0) double-quantization pair.
    """
    rows, cols = _check_matrix(W, "W")
    if rows == 0 or cols == 0:
        return [], [], [], 1.0, 0.0

    # First-level per-row absmax scales (normalized grid spans [-1, 1]).
    true_scales: list[float] = []
    for i in range(rows):
        row_max_abs = max(abs(float(v)) for v in W[i])
        true_scales.append(row_max_abs / _NF4_ABSMAX)

    # Second-level ("double") quantization of the row scales themselves: an
    # affine 8-bit-style grid over [min_scale, max_scale]. Using 256 levels
    # keeps the reference simple and deterministic; degenerate ranges collapse
    # to a unit scale so the mapping stays invertible.
    min_scale = min(true_scales)
    max_scale = max(true_scales)
    dq_zp = float(min_scale)
    span = max_scale - min_scale
    dq_scale = span / 255.0 if span > 0.0 else 1.0
    if not math.isfinite(dq_scale) or dq_scale <= 0.0:
        dq_scale = 1.0

    stored_scales: list[float] = []
    for s in true_scales:
        q = round((s - dq_zp) / dq_scale)
        stored_scales.append(float(q))

    # Encode weights against the *dequantized* row scale so that encode and
    # decode see exactly the same effective scale (fail-closed round trip).
    codes: list[list[int]] = []
    for i in range(rows):
        eff_scale = dq_zp + stored_scales[i] * dq_scale
        row_codes: list[int] = []
        for j in range(cols):
            w = float(W[i][j])
            if eff_scale <= 0.0:
                # Zero row (or collapsed scale): every value is exactly zero,
                # which is codebook index 7 (the 0.0 entry).
                row_codes.append(7)
                continue
            normalized = w / (_NF4_ABSMAX * eff_scale)
            # Clamp into the normalized grid's domain for totality.
            if normalized > 1.0:
                normalized = 1.0
            elif normalized < -1.0:
                normalized = -1.0
            row_codes.append(_nearest_nf4_code(normalized))
        codes.append(row_codes)

    row_zp = [0.0 for _ in range(rows)]
    return codes, stored_scales, row_zp, float(dq_scale), float(dq_zp)


def dequantize_nf4(
    codes: list[list[int]],
    row_scales: list[float],
    row_zp: list[float],
    dq_scale: float,
    dq_zp: float,
) -> list[list[float]]:
    """Invert quantize_nf4 and return a matrix of bf16-rounded floats.

    Reconstructs each row's effective scale from the double-quantization
    parameters, maps every code through NF4_CODEBOOK, multiplies by
    7.5 * effective_scale, applies the (symmetric) row zero point, and rounds
    the result with bf16(). Raises ValueError on any shape mismatch, code
    outside [0, 15], or inconsistent scale/zero-point lengths.
    """
    rows, cols = _check_matrix(codes, "codes")
    if not isinstance(row_scales, list) or not isinstance(row_zp, list):
        raise ValueError("row_scales and row_zp must be lists")
    if len(row_scales) != rows or len(row_zp) != rows:
        raise ValueError(
            f"shape mismatch: codes has {rows} rows but row_scales has "
            f"{len(row_scales)} and row_zp has {len(row_zp)} entries"
        )
    for name, val in (("dq_scale", dq_scale), ("dq_zp", dq_zp)):
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            raise ValueError(f"{name} must be a real number, got {val!r}")
        if not math.isfinite(float(val)):
            raise ValueError(f"{name} must be finite, got {val!r}")
    dq_scale = float(dq_scale)
    dq_zp = float(dq_zp)
    if dq_scale <= 0.0:
        raise ValueError(f"dq_scale must be positive, got {dq_scale!r}")

    out: list[list[float]] = []
    for i in range(rows):
        stored = row_scales[i]
        zp = row_zp[i]
        for name, val in (("row_scales", stored), ("row_zp", zp)):
            if isinstance(val, bool) or not isinstance(val, (int, float)):
                raise ValueError(f"{name}[{i}] must be a real number, got {val!r}")
            if not math.isfinite(float(val)):
                raise ValueError(f"{name}[{i}] must be finite, got {val!r}")
        eff_scale = dq_zp + float(stored) * dq_scale
        zp = float(zp)
        row_out: list[float] = []
        for j in range(cols):
            c = codes[i][j]
            if isinstance(c, bool) or not isinstance(c, int):
                raise ValueError(f"codes[{i}][{j}] must be an int, got {c!r}")
            if c < 0 or c >= len(NF4_CODEBOOK):
                raise ValueError(f"codes[{i}][{j}] = {c} is outside [0, 15]")
            value = NF4_CODEBOOK[c] * (_NF4_ABSMAX * eff_scale) + zp
            row_out.append(bf16(value))
        out.append(row_out)
    return out


def requant(W: list[list[float]]) -> list[list[float]]:
    """Return Q(W): quantize W to NF4 and immediately dequantize it.

    This is the 4-bit artifact of the ouroboros loop — the lossy re-quantized
    view of the (bf16) master weights. The result is bf16-rounded and has the
    same shape as W. Raises ValueError on invalid input shapes.
    """
    codes, row_scales, row_zp, dq_scale, dq_zp = quantize_nf4(W)
    return dequantize_nf4(codes, row_scales, row_zp, dq_scale, dq_zp)


def drift(W_master: list[list[float]], W_artifact: list[list[float]]) -> float:
    """Return the max absolute elementwise difference between two matrices.

    This is the ouroboros drift metric ||W_master - Q(W_master)||_inf. Both
    matrices must have identical shapes. An empty (0-row) pair has drift 0.0.
    Raises ValueError on shape mismatch.
    """
    rows, cols = _check_same_shape(W_master, W_artifact, "W_master", "W_artifact")
    max_abs = 0.0
    for i in range(rows):
        for j in range(cols):
            d = abs(float(W_master[i][j]) - float(W_artifact[i][j]))
            if d > max_abs:
                max_abs = d
    return max_abs
