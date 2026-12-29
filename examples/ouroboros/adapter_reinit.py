"""Adapter re-initialization for the QLoRA ouroboros loop (PR #158).

PROPOSE-ONLY reference implementation. Pure Python standard library.

LoRA factorization convention: delta_W = B @ A, where W is m x n,
A is r x n, and B is m x r. Re-initialization is part of the loop:
fresh_init provides small random factors, while pissa_init derives
principal components from the evolved base matrix.
"""

import math
import random


def _shape(matrix, name):
    """Return (rows, cols) for a rectangular list-of-lists matrix."""
    if not isinstance(matrix, (list, tuple)) or not matrix:
        raise ValueError(f"{name} must be a non-empty matrix")
    if not isinstance(matrix[0], (list, tuple)):
        raise ValueError(f"{name} must be a list of rows")
    cols = len(matrix[0])
    if cols == 0:
        raise ValueError(f"{name} must have non-empty rows")
    for row in matrix:
        if not isinstance(row, (list, tuple)) or len(row) != cols:
            raise ValueError(f"{name} must be rectangular")
    return len(matrix), cols


def _as_float(value, name):
    """Convert a real scalar to float, rejecting booleans and bad values."""
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a real number")
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{name} must be a real number") from exc
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


def _positive_int(value, name):
    """Validate a positive integer argument."""
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return value


def _nonnegative_int(value, name):
    """Validate a non-negative integer argument."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a non-negative integer")
    return value


def _matrix_values(matrix, name):
    """Validate a matrix and return its dimensions and float-valued copy."""
    rows, cols = _shape(matrix, name)
    values = []
    for i, row in enumerate(matrix):
        values.append([
            _as_float(value, f"{name}[{i}][{j}]")
            for j, value in enumerate(row)
        ])
    return rows, cols, values


def _dot(left, right):
    """Return the dot product of two equal-length vectors."""
    if len(left) != len(right):
        raise ValueError("vector length mismatch")
    return math.fsum(x * y for x, y in zip(left, right))


def _norm(vector):
    """Return the Euclidean norm of a vector."""
    return math.sqrt(max(0.0, _dot(vector, vector)))


def _matvec(matrix, vector):
    """Multiply a matrix by a vector after checking dimensions."""
    rows, cols = _shape(matrix, "matrix")
    if cols != len(vector):
        raise ValueError("matrix/vector shape mismatch")
    if rows == 0:
        raise ValueError("matrix must be non-empty")
    return [_dot(row, vector) for row in matrix]


def _gram_matrix(W):
    """Compute W^T W for an m x n matrix, returning an n x n matrix."""
    m, n, values = _matrix_values(W, "W")
    gram = [[0.0 for _ in range(n)] for _ in range(n)]
    for i in range(n):
        for j in range(i, n):
            entry = math.fsum(values[k][i] * values[k][j] for k in range(m))
            gram[i][j] = entry
            gram[j][i] = entry
    return gram


def _orthogonalize(vector, basis):
    """Remove components along an orthonormal basis from a vector."""
    result = list(vector)
    for previous in basis:
        projection = _dot(result, previous)
        for i in range(len(result)):
            result[i] -= projection * previous[i]
    return result


def _normalize(vector):
    """Return a unit vector, or None when the vector is numerically zero."""
    length = _norm(vector)
    scale = max(1.0, max((abs(x) for x in vector), default=0.0))
    if length <= 1e-15 * scale:
        return None
    return [x / length for x in vector]


def _canonical_sign(vector):
    """Choose a deterministic sign for an eigenvector."""
    for value in vector:
        if abs(value) > 1e-15:
            return list(vector) if value > 0.0 else [-x for x in vector]
    return list(vector)


def fresh_init(m, n, r, seed):
    """Return fresh small Gaussian LoRA factors (A, B).

    A has shape r x n and B has shape m x r. Both factors are initialized
    with small Gaussian values so that reinitialization does not preserve
    the previous adapter. The random stream is local to random.Random(seed).
    """
    _positive_int(m, "m")
    _positive_int(n, "n")
    _positive_int(r, "r")
    if isinstance(seed, bool) or not isinstance(seed, (int, float, str, bytes, bytearray)):
        raise ValueError("seed must be supported by random.Random")
    rng = random.Random(seed)
    sigma = 0.01
    A = [[rng.gauss(0.0, sigma) for _ in range(n)] for _ in range(r)]
    B = [[rng.gauss(0.0, sigma) for _ in range(r)] for _ in range(m)]
    return A, B


def power_iteration_top_r(W, r, iters=200, tol=1e-10):
    """Compute top-r eigenpairs of the n x n Gram matrix W^T W.

    Power iteration is run on the Gram matrix with orthogonal deflation:
    each new iterate is projected away from previously accepted vectors.
    Returns (eigvals, eigvecs), where eigenvalues are in descending order
    and each eigenvector is an n-vector with unit Euclidean norm. Zero or
    numerically exhausted eigenspaces yield zero eigenvalues and zero
    vectors, keeping the result total for rank-deficient inputs.
    """
    m, n, values = _matrix_values(W, "W")
    del m, values
    _positive_int(r, "r")
    if r > n:
        raise ValueError("r cannot exceed the number of columns of W")
    _positive_int(iters, "iters")
    tolerance = _as_float(tol, "tol")
    if tolerance < 0.0:
        raise ValueError("tol must be non-negative")

    gram = _gram_matrix(W)
    eigvals = []
    eigvecs = []
    basis = []

    for component in range(r):
        # Deterministic, non-axis-aligned starts avoid pathological zero
        # projections while keeping this routine independent of global RNG.
        vector = [
            math.sin((component + 1) * (i + 1) * 1.618033988749895)
            + math.cos((i + 1) * (component + 2) * 0.7548776662466927)
            for i in range(n)
        ]
        vector = _orthogonalize(vector, basis)
        unit = _normalize(vector)
        if unit is None:
            # Try deterministic coordinate directions if the first start
            # happened to lie entirely in the deflated subspace.
            for pivot in range(n):
                candidate = [0.0] * n
                candidate[pivot] = 1.0
                unit = _normalize(_orthogonalize(candidate, basis))
                if unit is not None:
                    break
        if unit is None:
            eigvals.append(0.0)
            eigvecs.append([0.0] * n)
            continue

        vector = unit
        eigenvalue = 0.0
        for _ in range(iters):
            candidate = _matvec(gram, vector)
            candidate = _orthogonalize(candidate, basis)
            normalized = _normalize(candidate)
            if normalized is None:
                vector = [0.0] * n
                eigenvalue = 0.0
                break
            candidate = _canonical_sign(normalized)
            gram_vector = _matvec(gram, candidate)
            new_eigenvalue = max(0.0, _dot(candidate, gram_vector))
            change = _norm([a - b for a, b in zip(candidate, vector)])
            value_change = abs(new_eigenvalue - eigenvalue)
            vector = candidate
            eigenvalue = new_eigenvalue
            if change <= tolerance and value_change <= tolerance:
                break

        if _norm(vector) == 0.0:
            eigvals.append(0.0)
            eigvecs.append([0.0] * n)
            continue

        vector = _canonical_sign(vector)
        eigenvalue = max(0.0, _dot(vector, _matvec(gram, vector)))
        # Clamp tiny negative/positive numerical residue only through the
        # non-negative Rayleigh quotient; Gram eigenvalues cannot be negative.
        eigvals.append(eigenvalue)
        eigvecs.append(vector)
        basis.append(vector)

    return eigvals, eigvecs


def pissa_init(W, r, seed=0):
    """Return PiSSA-style principal LoRA factors from the evolved base W.

    For W of shape m x n, the top-r right singular vectors V and singular
    values s = sqrt(eigvals(W^T W)) give A = diag(s) @ V^T, of shape r x n.
    B is an m x r zero matrix. seed is accepted for loop API compatibility;
    the deterministic eigensolver does not consume randomness.
    """
    m, n, _ = _matrix_values(W, "W")
    _positive_int(r, "r")
    if r > n:
        raise ValueError("r cannot exceed the number of columns of W")
    if isinstance(seed, bool) or not isinstance(seed, (int, float, str, bytes, bytearray)):
        raise ValueError("seed must be supported by random.Random")

    eigvals, eigvecs = power_iteration_top_r(W, r)
    A = []
    for eigenvalue, eigenvector in zip(eigvals, eigvecs):
        singular_value = math.sqrt(max(0.0, eigenvalue))
        A.append([singular_value * value for value in eigenvector])
    B = zeros(m, r)
    return A, B


def zeros(m, n):
    """Return an m x n matrix of float zeros."""
    _nonnegative_int(m, "m")
    _nonnegative_int(n, "n")
    return [[0.0 for _ in range(n)] for _ in range(m)]


def reset_optimizer():
    """Return a fresh optimizer state with empty moment buffers for A and B."""
    return {
        "A": {"m": [], "v": []},
        "B": {"m": [], "v": []},
    }
