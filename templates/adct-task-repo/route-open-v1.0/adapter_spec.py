"""Thin first-order route-open v1.0 adapter contract.

The research protocol stays ``adshadow-v0``.  v1.0 changes task maturity,
ownership, provenance, delivery, and acceptance evidence; it does not add a
route router, registry, fallback resolver, or second-order method.
"""

from __future__ import annotations

from typing import Any, Mapping, Protocol, Sequence, runtime_checkable

from snapshot_contract import (
    TaskFrozenOutputPolicy,
    VerifiedSnapshot,
    capture_call_inputs,
    capture_prepared_state,
    validate_numeric_output,
)


ADSHADOW_TASK_INTERFACE_PROFILE = "adshadow-v0"
ROUTE_OPEN_TASK_PROFILE = "route-open-v1.0"


@runtime_checkable
class ShadowEntry(Protocol):
    name: str
    constant_names: Sequence[str]

    def prepare(self, constants: Mapping[str, Any]) -> Any: ...

    def value(self, state: Any, x: Any) -> Any: ...


@runtime_checkable
class DenseBaseDerivativeEntry(Protocol):
    def jacobian(self, state: Any, x: Any) -> Any: ...


@runtime_checkable
class JVPEntry(Protocol):
    def jvp(self, state: Any, x: Any, tangent: Any) -> Any: ...


@runtime_checkable
class VJPEntry(Protocol):
    def vjp(self, state: Any, x: Any, cotangent: Any) -> Any: ...


@runtime_checkable
class ShadowPackage(Protocol):
    name: str
    version: str

    def entries(self) -> Sequence[str]: ...

    def entry(self, name: str) -> ShadowEntry: ...

    def declaration(self) -> Mapping[str, Any]: ...

    def describe(self) -> Mapping[str, Any]: ...


class DefensiveDeclaration:
    """Store canonical declaration truth without exposing a mutable alias."""

    def __init__(self, declaration: Mapping[str, Any]):
        self._snapshot = VerifiedSnapshot.capture(declaration)

    @property
    def sha256(self) -> str:
        return self._snapshot.sha256

    def materialize(self) -> Mapping[str, Any]:
        result = self._snapshot.materialize()
        if not isinstance(result, Mapping):  # pragma: no cover - constructor invariant
            raise TypeError("declaration snapshot is not a mapping")
        return result


__all__ = [
    "ADSHADOW_TASK_INTERFACE_PROFILE",
    "ROUTE_OPEN_TASK_PROFILE",
    "ShadowEntry",
    "DenseBaseDerivativeEntry",
    "JVPEntry",
    "VJPEntry",
    "ShadowPackage",
    "DefensiveDeclaration",
    "TaskFrozenOutputPolicy",
    "VerifiedSnapshot",
    "capture_prepared_state",
    "capture_call_inputs",
    "validate_numeric_output",
]
