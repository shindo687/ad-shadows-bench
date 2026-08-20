"""Minimal SciPy-only optimizer interoperability on the consumer side.

This module knows how to call ``scipy.optimize.minimize`` with a value callback
and a gradient callback. It deliberately knows nothing about QuSpin, FiPy,
scientific parameter packing, host constraints, or host tolerances. Those are
fixed by consumer case builders and passed in as ordinary data and closures.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Callable, Mapping, Sequence

import numpy as np


SECOND_ORDER_NOT_USED = "not_used"


def _vector(value: Any, label: str) -> np.ndarray:
    out = np.asarray(value, dtype=np.float64)
    if out.ndim != 1:
        raise ValueError("%s must be a one-dimensional float64 vector" % label)
    if not np.all(np.isfinite(out)):
        raise ValueError("%s must contain only finite values" % label)
    return np.array(out, dtype=np.float64, copy=True)


def _optional_int(value: Any) -> int | None:
    return None if value is None else int(value)


def _jsonable(value: Any) -> Any:
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, Mapping):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(item) for item in value]
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return repr(value)


@dataclass(frozen=True)
class ObjectiveOracle:
    """A scalar value and its first derivative in one frozen coordinate."""

    objective_id: str
    value_callback: Callable[[np.ndarray], float]
    gradient_callback: Callable[[np.ndarray], np.ndarray]
    second_order: str = SECOND_ORDER_NOT_USED

    def __post_init__(self) -> None:
        if not self.objective_id:
            raise ValueError("objective_id must be non-empty")
        if self.second_order != SECOND_ORDER_NOT_USED:
            raise ValueError("the SciPy pilot requires second_order='not_used'")
        if not callable(self.value_callback) or not callable(self.gradient_callback):
            raise TypeError("value_callback and gradient_callback must be callable")

    def value(self, x: np.ndarray) -> float:
        point = _vector(x, "objective point")
        value = np.asarray(self.value_callback(point))
        if value.ndim != 0:
            raise ValueError("objective value callback must return a scalar")
        out = float(value)
        if not np.isfinite(out):
            raise ValueError("objective value callback returned a non-finite value")
        return out

    def gradient(self, x: np.ndarray) -> np.ndarray:
        point = _vector(x, "gradient point")
        out = _vector(self.gradient_callback(point), "objective gradient")
        if out.shape != point.shape:
            raise ValueError(
                "objective gradient shape %r does not match point shape %r"
                % (out.shape, point.shape)
            )
        return out


@dataclass(frozen=True)
class ParameterSpace:
    """Optimizer-coordinate start point plus host-selected constraints."""

    x0: np.ndarray
    bounds: Sequence[tuple[float | None, float | None]] | None = None
    constraints: Sequence[Any] = ()
    parameterization: str = "identity"

    def __post_init__(self) -> None:
        point = _vector(self.x0, "x0")
        point.setflags(write=False)
        object.__setattr__(self, "x0", point)
        object.__setattr__(self, "constraints", tuple(self.constraints))

        if not self.parameterization:
            raise ValueError("parameterization must be non-empty")
        if self.bounds is None:
            return
        if len(self.bounds) != point.size:
            raise ValueError("bounds length must match x0")

        normalized = []
        for index, pair in enumerate(self.bounds):
            if len(pair) != 2:
                raise ValueError("each bound must be a (lower, upper) pair")
            lower = None if pair[0] is None else float(pair[0])
            upper = None if pair[1] is None else float(pair[1])
            if lower is not None and upper is not None and lower > upper:
                raise ValueError("bound %d has lower > upper" % index)
            if lower is not None and point[index] < lower:
                raise ValueError("x0 lies below bound %d" % index)
            if upper is not None and point[index] > upper:
                raise ValueError("x0 lies above bound %d" % index)
            normalized.append((lower, upper))
        object.__setattr__(self, "bounds", tuple(normalized))


@dataclass(frozen=True)
class OptimizationResult:
    """Normalized fields while retaining the original SciPy result object."""

    x: np.ndarray
    objective: float
    status: Mapping[str, Any]
    iterations: int | None
    evaluations: Mapping[str, int | None]
    raw_result: Any
    method: str
    backend: str = "scipy.optimize.minimize"
    second_order: str = SECOND_ORDER_NOT_USED

    def __post_init__(self) -> None:
        point = _vector(self.x, "result x")
        point.setflags(write=False)
        object.__setattr__(self, "x", point)
        object.__setattr__(self, "objective", float(self.objective))
        object.__setattr__(self, "status", MappingProxyType(dict(self.status)))
        object.__setattr__(
            self, "evaluations", MappingProxyType(dict(self.evaluations))
        )
        if self.second_order != SECOND_ORDER_NOT_USED:
            raise ValueError("the SciPy pilot records second_order='not_used'")

    def to_record(self) -> dict[str, Any]:
        """Return a JSON-compatible non-authoritative pilot record."""

        return {
            "x": self.x.tolist(),
            "objective": self.objective,
            "status": dict(self.status),
            "iterations": self.iterations,
            "evaluations": dict(self.evaluations),
            "backend": self.backend,
            "method": self.method,
            "second_order": self.second_order,
            "raw_scipy_result": _jsonable(dict(self.raw_result)),
        }


@dataclass(frozen=True)
class OptimizerAdapter:
    """Concrete first-backend adapter for ``scipy.optimize.minimize``."""

    method: str
    options: Mapping[str, Any] = field(default_factory=dict)
    tol: float | None = None

    def __post_init__(self) -> None:
        if not self.method:
            raise ValueError("SciPy method must be non-empty")
        object.__setattr__(self, "options", MappingProxyType(dict(self.options)))

    def optimize(
        self, objective: ObjectiveOracle, space: ParameterSpace
    ) -> OptimizationResult:
        """Run SciPy with separate value and gradient callbacks only."""

        from scipy.optimize import minimize

        if objective.second_order != SECOND_ORDER_NOT_USED:
            raise ValueError("second-order routing is outside this pilot")

        calls = {"value_callbacks": 0, "gradient_callbacks": 0}

        def value(x: np.ndarray) -> float:
            calls["value_callbacks"] += 1
            return objective.value(x)

        def gradient(x: np.ndarray) -> np.ndarray:
            calls["gradient_callbacks"] += 1
            return objective.gradient(x)

        raw = minimize(
            fun=value,
            x0=np.array(space.x0, copy=True),
            jac=gradient,
            method=self.method,
            bounds=space.bounds,
            constraints=space.constraints,
            tol=self.tol,
            options=dict(self.options),
        )
        evaluations = {
            "objective": _optional_int(getattr(raw, "nfev", None)),
            "gradient": _optional_int(getattr(raw, "njev", None)),
            "value_callbacks": calls["value_callbacks"],
            "gradient_callbacks": calls["gradient_callbacks"],
        }
        status = {
            "success": bool(raw.success),
            "code": int(raw.status),
            "message": str(raw.message),
        }
        return OptimizationResult(
            x=np.asarray(raw.x, dtype=np.float64),
            objective=float(raw.fun),
            status=status,
            iterations=_optional_int(getattr(raw, "nit", None)),
            evaluations=evaluations,
            raw_result=raw,
            method=self.method,
        )
