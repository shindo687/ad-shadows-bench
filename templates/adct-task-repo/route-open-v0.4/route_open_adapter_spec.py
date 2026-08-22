"""Route-open v0.4 explicit-product extension over ``adapter_spec.py``.

This prospective extension preserves the existing packed ``x`` boundary and
adds only explicit JVP and VJP methods. It neither selects nor dispatches an
implementation route, and it defines no HVP or Hessian surface.
"""

from __future__ import annotations

from typing import Any, Protocol

from adapter_spec import BoundaryValue, ShadowEntry


class JVPEntry(ShadowEntry, Protocol):
    """Conditional forward product for an entry whose scope requires JVP."""

    def jvp(
        self,
        state: Any,
        x: BoundaryValue,
        tangent: BoundaryValue,
    ) -> BoundaryValue:
        """Return value-topology output for a packed ``x`` tangent."""


class VJPEntry(ShadowEntry, Protocol):
    """Conditional reverse product for an entry whose scope requires VJP."""

    def vjp(
        self,
        state: Any,
        x: BoundaryValue,
        cotangent: BoundaryValue,
    ) -> BoundaryValue:
        """Return packed-``x`` topology output for a value cotangent."""


class RouteOpenProductEntry(JVPEntry, VJPEntry, Protocol):
    """Compatibility protocol for an entry whose scope requires both products."""
