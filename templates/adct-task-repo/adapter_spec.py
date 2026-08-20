"""Candidate-neutral public adapter protocol for ``{{TASK_ID}}``.

Instantiation checklist:
* replace the task/factory/boundary tokens in public documentation;
* freeze entry names and ordered constant names in STATEMENT.md and the smoke
  fixture;
* keep the public boundary fixed to NumPy arrays/scalars and the listed Python
  scalar types;
* keep host imports and candidate-framework imports out of this file;
* do not add grading windows, reference values, or private configurations.
"""

from __future__ import annotations

from typing import Any, Callable, Mapping, Protocol, Sequence, TypeAlias

import numpy as np


# This marker freezes the common P0 task seam. It identifies only the public
# task interface defined in this file; it is not evidence of an installed core
# artifact or runtime conformance to one.
ADSHADOW_TASK_INTERFACE_PROFILE = "adshadow-v0"


# This exact union is the repository-wide public boundary. Do not widen it to
# arbitrary array-like or convertible objects during task instantiation.
BoundaryValue: TypeAlias = np.ndarray | np.generic | int | float | complex | bool
NativeValue = Any


class ShadowEntry(Protocol):
    """One public quantity with value and derivative paths."""

    name: str
    constant_names: Sequence[str]

    def prepare(self, constants: Mapping[str, BoundaryValue]) -> Any:
        """Build candidate-owned state outside any measured call.

        The instantiated contract must say which inputs may be captured here.
        Any input declared differentiable on a composed path must not be frozen
        into a disconnected representation.
        """

    def value(self, state: Any, x: BoundaryValue) -> BoundaryValue:
        """Return the public quantity using the frozen boundary convention."""

    def jacobian(self, state: Any, x: BoundaryValue) -> BoundaryValue:
        """Return the Jacobian in the axis order frozen by STATEMENT.md."""


class ShadowPackage(Protocol):
    """Required base package protocol."""

    name: str
    version: str

    def entries(self) -> Sequence[str]:
        """Return all claimed entry IDs in stable order."""

    def entry(self, name: str) -> ShadowEntry:
        """Return the named entry; unknown names must raise an exception."""

    def declaration(self) -> Mapping[str, Any]:
        """Return the shipped machine-readable candidate declaration."""

    def describe(self) -> Mapping[str, Any]:
        """Return candidate provenance and environment metadata."""


class NativeShadowPackage(ShadowPackage, Protocol):
    """Optional extension for entries whose fixture requires a native path.

    The public sanity checker does not accept callability alone: its
    task-instantiated probe must drive the declared framework's differentiation
    transform for every target frozen in ``native_differentiable_inputs``.
    """

    def framework(self) -> str:
        """Return the candidate's declared differentiation framework."""

    def native(self, name: str) -> Callable[[NativeValue, Mapping[str, NativeValue]], NativeValue]:
        """Return ``f(x, constants)`` in that framework's native containers.

        This extension is required only for entries whose public fixture sets
        ``native_path_required`` to true. The instantiated statement determines
        which arguments must remain differentiable. The evaluator does not
        import candidate internals.
        """


# Replace this public token consistently during instantiation. Keeping it a
# string makes the uninstantiated template syntactically valid.
FACTORY_NAME = "{{FACTORY_NAME}}"
