"""Thin public adapter for the exact ``vina-ad`` v1 Candidate.

The adapter accepts an independently prepared flat XS-typed interaction graph,
constructs the Candidate's public ``PairSystem``, and invokes root-package
entries. It does not parse or type PDBQT, choose edges, sample maps, reconstruct
Host score components, or alter Candidate output.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import numpy as np
import vina_ad


PUBLIC_CALLS = (
    "PairSystem",
    "score_and_grad",
    "score_pair_system",
)


def _require_mapping(payload: Mapping[str, Any]) -> Mapping[str, Any]:
    if not isinstance(payload, Mapping):
        raise TypeError("typed fixture must be a mapping")
    required = {"schema_version", "xyz", "xs_types", "pairs", "torsions"}
    missing = sorted(required - set(payload))
    if missing:
        raise ValueError(f"typed fixture is missing keys: {missing}")
    if payload["schema_version"] != "vina-v1-public-explicit-graph-v1":
        raise ValueError("unsupported typed fixture schema_version")
    return payload


def prepare_explicit_graph(payload: Mapping[str, Any]):
    """Deserialize an already typed public graph into ``vina_ad.PairSystem``."""

    fixture = _require_mapping(payload)
    return vina_ad.PairSystem(
        xyz=np.asarray(fixture["xyz"], dtype=np.float64),
        atom_types=np.asarray(fixture["xs_types"]),
        pairs=np.asarray(fixture["pairs"]),
        torsions=int(fixture["torsions"]),
    )


def score_explicit_graph(
    payload: Mapping[str, Any],
    scoring: str,
    *,
    weights: Any | None = None,
    rot_weight: float = vina_ad.DEFAULT_ROT_WEIGHT,
) -> float:
    """Return the Candidate scalar without adding benchmark-side numerics."""

    system = prepare_explicit_graph(payload)
    value = vina_ad.score_pair_system(
        scoring,
        system,
        weights=weights,
        rot_weight=rot_weight,
    )
    return float(value)


def score_and_coordinate_gradient(
    payload: Mapping[str, Any],
    scoring: str,
    *,
    weights: Any | None = None,
    rot_weight: float = vina_ad.DEFAULT_ROT_WEIGHT,
) -> tuple[float, np.ndarray]:
    """Invoke the documented reverse gradient with respect to graph coordinates."""

    system = prepare_explicit_graph(payload)

    def objective(xyz):
        return vina_ad.score_pair_system(
            scoring,
            system,
            weights=weights,
            xyz=xyz,
            rot_weight=rot_weight,
        )

    value, gradient = vina_ad.score_and_grad(objective, system.xyz)
    return float(value), np.asarray(gradient, dtype=np.float64)


def score_and_weight_gradient(
    payload: Mapping[str, Any],
    scoring: str,
    weights: Any,
    *,
    rot_weight: float = vina_ad.DEFAULT_ROT_WEIGHT,
) -> tuple[float, np.ndarray]:
    """Invoke the documented reverse gradient with respect to six pair weights."""

    system = prepare_explicit_graph(payload)
    initial = np.asarray(weights, dtype=np.float64)

    def objective(active_weights):
        return vina_ad.score_pair_system(
            scoring,
            system,
            weights=active_weights,
            rot_weight=rot_weight,
        )

    value, gradient = vina_ad.score_and_grad(objective, initial)
    return float(value), np.asarray(gradient, dtype=np.float64)
