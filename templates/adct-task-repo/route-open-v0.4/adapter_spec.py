"""Route-open v0.4 base candidate protocol for ``{{TASK_ID}}``.

The task freezes host science in ``TASK.md`` and ``PACKAGE_SCOPE.json`` and
route allowances in ``ROUTE_POLICY.json``. This module fixes only the neutral
NumPy/Python-scalar boundary and value seam. The frozen scope selects a dense
gradient/Jacobian base or a product-first JVP/VJP base. Framework-native
composition is an optional consumer extension controlled by the exact scope;
it neither selects nor proves an implementation route.
"""

from __future__ import annotations

from typing import Any, Callable, Mapping, Protocol, Sequence, TypeAlias

import numpy as np


ADSHADOW_TASK_INTERFACE_PROFILE = "adshadow-v0"

BoundaryValue: TypeAlias = np.ndarray | np.generic | int | float | complex | bool
NativeValue = Any


class ShadowEntry(Protocol):
    """One public scientific quantity with preparation and value paths."""

    name: str
    constant_names: Sequence[str]

    def prepare(self, constants: Mapping[str, BoundaryValue]) -> Any:
        """Build candidate-owned state under the frozen preparation boundary."""

    def value(self, state: Any, x: BoundaryValue) -> BoundaryValue:
        """Return the public quantity in its frozen value topology."""


class DenseBaseDerivativeEntry(ShadowEntry, Protocol):
    """Conditional dense gradient/Jacobian base derivative surface."""

    def jacobian(self, state: Any, x: BoundaryValue) -> BoundaryValue:
        """Return a frozen dense gradient or Jacobian packing."""


class ShadowPackage(Protocol):
    """Required route-neutral package protocol."""

    name: str
    version: str

    def entries(self) -> Sequence[str]:
        """Return all claimed entry IDs in exact frozen order."""

    def entry(self, name: str) -> ShadowEntry:
        """Return the named entry; reject unknown names."""

    def declaration(self) -> Mapping[str, Any]:
        """Return the exact canonical candidate declaration bundle."""

    def describe(self) -> Mapping[str, Any]:
        """Return candidate provenance and environment metadata."""


class NativeShadowPackage(ShadowPackage, Protocol):
    """Conditional extension for a named framework-native task consumer."""

    def framework(self) -> str:
        """Return the framework named by the frozen consumer contract."""

    def native(
        self, name: str
    ) -> Callable[[NativeValue, Mapping[str, NativeValue]], NativeValue]:
        """Return the named framework-composable scientific operation."""


FACTORY_NAME = "{{FACTORY_NAME}}"
