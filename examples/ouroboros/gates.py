"""Fail-closed locked evaluation gates for the QLoRA ouroboros loop.

Reference implementation for PR #158, spec section 3.  Gates are evaluated on
BOTH the master weights and the 4-bit artifact; promotion is always the 4-bit
artifact.  Requant-drift attribution separates a genuine delta regression from
a requantization artifact.

Pure standard library.  No I/O, no prints at import time.  All public
functions are total and fail closed: malformed inputs raise ``ValueError``
(or ``FailClosed`` where a gate decision cannot be safely made).
"""

from __future__ import annotations

__all__ = [
    "FailClosed",
    "LockedGate",
    "drift_check",
    "attribute",
    "make_gate_from_prereg",
]

_PROMOTION_ARTIFACTS = frozenset({"4bit"})
_VERDICT_PASS = "PASS"
_VERDICT_FAIL = "FAIL"


class FailClosed(Exception):
    """Raised when a gate cannot be evaluated safely and must default to FAIL."""


def _is_number(value: object) -> bool:
    """True for real finite-checkable numbers; bools are rejected."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _as_float(value: object, name: str) -> float:
    if not _is_number(value):
        raise ValueError(f"{name} must be a real number, got {value!r}")
    out = float(value)
    if out != out or out in (float("inf"), float("-inf")):
        raise ValueError(f"{name} must be finite, got {value!r}")
    return out


def _validate_thresholds(thresholds: dict) -> dict:
    if not isinstance(thresholds, dict):
        raise ValueError("thresholds must be a dict of metric -> minimum value")
    if not thresholds:
        raise ValueError("thresholds must not be empty (a gate with no thresholds is not a gate)")
    clean: dict[str, float] = {}
    for key, value in thresholds.items():
        if not isinstance(key, str) or not key:
            raise ValueError(f"threshold keys must be non-empty strings, got {key!r}")
        clean[key] = _as_float(value, f"threshold[{key!r}]")
    return clean


class LockedGate:
    """A locked, fail-closed evaluation gate.

    ``thresholds`` maps metric name -> minimum acceptable value (higher or
    equal passes).  The gate is *locked*: the threshold mapping is copied at
    construction and never mutated by ``check``.  ``promotion_artifact`` is
    fixed to ``"4bit"`` per spec section 3 (promotion = 4-bit artifact).

    ``check(metrics)`` returns ``{"verdict": "PASS"|"FAIL", "failed": [...]}``.
    Fail-closed rules:

    * any threshold key missing from ``metrics`` -> FAIL, recorded as
      ``{"metric": key, "reason": "missing_metric"}``;
    * any metric that is not a finite real number -> FAIL, recorded with
      reason ``"invalid_metric"``;
    * any metric strictly below its threshold -> FAIL, recorded with reason
      ``"below_threshold"`` (and the observed/threshold values);
    * a structurally invalid ``metrics`` argument raises ``ValueError``
      rather than silently passing.
    """

    def __init__(self, thresholds: dict, promotion_artifact: str = "4bit") -> None:
        self._thresholds = _validate_thresholds(thresholds)
        if not isinstance(promotion_artifact, str):
            raise ValueError("promotion_artifact must be a string")
        if promotion_artifact not in _PROMOTION_ARTIFACTS:
            raise ValueError(
                f"promotion_artifact must be '4bit' (promotion = 4-bit artifact), "
                f"got {promotion_artifact!r}"
            )
        self._promotion_artifact = promotion_artifact

    @property
    def thresholds(self) -> dict:
        """A defensive copy of the locked thresholds."""
        return dict(self._thresholds)

    @property
    def promotion_artifact(self) -> str:
        return self._promotion_artifact

    def check(self, metrics: dict) -> dict:
        """Evaluate ``metrics`` against the locked thresholds; never passes on doubt."""
        if not isinstance(metrics, dict):
            raise ValueError("metrics must be a dict of metric -> observed value")
        failed: list[dict] = []
        for key in sorted(self._thresholds):
            threshold = self._thresholds[key]
            if key not in metrics:
                failed.append({"metric": key, "reason": "missing_metric"})
                continue
            observed = metrics[key]
            if not _is_number(observed):
                failed.append(
                    {"metric": key, "reason": "invalid_metric", "observed": observed}
                )
                continue
            observed_f = float(observed)
            if observed_f != observed_f or observed_f in (float("inf"), float("-inf")):
                failed.append(
                    {"metric": key, "reason": "invalid_metric", "observed": observed}
                )
                continue
            if observed_f < threshold:
                failed.append(
                    {
                        "metric": key,
                        "reason": "below_threshold",
                        "observed": observed_f,
                        "threshold": threshold,
                    }
                )
        verdict = _VERDICT_FAIL if failed else _VERDICT_PASS
        return {"verdict": verdict, "failed": failed}


def drift_check(drift: float, tolerance: float) -> bool:
    """Return True iff ``drift <= tolerance`` (both must be finite reals).

    Negative drift (artifact better than master) always passes a non-negative
    tolerance.  A negative tolerance is a bad argument and raises ValueError.
    """
    drift_f = _as_float(drift, "drift")
    tolerance_f = _as_float(tolerance, "tolerance")
    if tolerance_f < 0.0:
        raise ValueError(f"tolerance must be >= 0, got {tolerance_f!r}")
    return drift_f <= tolerance_f


def attribute(
    master_pass: bool,
    artifact_pass: bool,
    drift: float,
    tolerance: float,
) -> str:
    """Attribute a gate outcome to delta regression vs requant drift.

    Returns exactly one of:

    * ``"clean"``            -- master and 4-bit artifact both pass;
    * ``"requant_drift"``    -- master passes, artifact fails, and the
                                master->artifact drift exceeds tolerance;
    * ``"delta_regression"`` -- master fails (the delta itself regressed),
                                artifact passes or fails within drift
                                tolerance... see truth table below;
    * ``"both"``             -- master fails AND artifact fails with drift
                                beyond tolerance.

    Truth table (D = drift_check(drift, tolerance)):

    ======  ========  ===  ==================
    master  artifact  D    result
    ======  ========  ===  ==================
    True    True      any  "clean"
    True    False     True "delta_regression"  # artifact fails without drift:
                                               # a real regression on the artifact
    True    False      False "requant_drift"
    False   True      any  "delta_regression"
    False   False     True "delta_regression"
    False   False     False "both"
    ======  ========  ===  ==================

    Both booleans must be actual ``bool``; drift/tolerance follow
    ``drift_check`` validation.  Any doubt raises ValueError (fail closed).
    """
    if not isinstance(master_pass, bool) or not isinstance(artifact_pass, bool):
        raise ValueError("master_pass and artifact_pass must be bool")
    within = drift_check(drift, tolerance)
    if master_pass and artifact_pass:
        return "clean"
    if master_pass and not artifact_pass:
        return "delta_regression" if within else "requant_drift"
    if not master_pass and artifact_pass:
        return "delta_regression"
    # master fails, artifact fails
    return "delta_regression" if within else "both"


def make_gate_from_prereg(prereg: dict) -> LockedGate:
    """Build a :class:`LockedGate` from a pre-registration record.

    Accepted shapes (fail closed on anything else):

    * ``{"thresholds": {...}, "promotion_artifact": "4bit"?}`` -- preferred;
    * ``{"gates": {...}}`` or ``{"metrics": {...}}`` as aliases for
      ``thresholds`` when ``thresholds`` is absent.

    Unknown extra keys are ignored (pre-reg records carry provenance), but a
    ``promotion_artifact`` other than ``"4bit"`` is rejected.  Missing or
    malformed thresholds raise :class:`FailClosed` so a bad pre-reg can never
    silently produce an open gate.
    """
    if not isinstance(prereg, dict):
        raise FailClosed(f"prereg must be a dict, got {type(prereg).__name__}")
    thresholds = None
    for key in ("thresholds", "gates", "metrics"):
        if key in prereg:
            thresholds = prereg[key]
            break
    if thresholds is None:
        raise FailClosed("prereg has no 'thresholds' (or 'gates'/'metrics') mapping")
    promotion = prereg.get("promotion_artifact", "4bit")
    try:
        return LockedGate(thresholds=thresholds, promotion_artifact=promotion)
    except ValueError as exc:
        raise FailClosed(str(exc)) from exc
