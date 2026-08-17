"""Capability -> candidate lookup. The single seam a new candidate is added at.

A problem asks for a CAPABILITY and gets back whatever candidate is registered for
it. Adding a second candidate for the same capability means adding one row here and
one file under `candidates/`; no problem file changes. That is the operational test
of charter section 3's interface-neutrality clause: if a problem had to change to
accept a different package, the neutrality would be a claim rather than a property.

Candidates are constructed lazily. Importing this module must not import jax, must
not touch a host, and must not fail because some other candidate's package root is
missing -- otherwise a benchmark run for one host would depend on the other host's
environment being present, and the two problems here deliberately run in two
different environments.
"""

from __future__ import annotations

from typing import Callable, Dict

_REGISTRY: Dict[str, Dict[str, Callable[[], object]]] = {}


def _blt2_ad():
    from adapters.candidates.blt2_ad import Blt2AdAdapter
    return Blt2AdAdapter()


def _quspin_ad():
    from adapters.candidates.quspin_ad import QuspinAdAdapter
    return QuspinAdAdapter()


def _fipy_ad_minmod_face_map():
    from adapters.candidates.fipy_ad_face_maps import FipyAdMinmodFaceMapAdapter
    return FipyAdMinmodFaceMapAdapter()


def _fipy_ad_arithmetic_face_flux():
    from adapters.candidates.fipy_ad_face_maps import FipyAdArithmeticFaceFluxAdapter
    return FipyAdArithmeticFaceFluxAdapter()


def _blt2_ad_heat_capacity_dos():
    from adapters.candidates.blt2_ad_heat_capacity import Blt2AdHeatCapacityDosAdapter
    return Blt2AdHeatCapacityDosAdapter()


def _blt2_ad_dos_histogram_weights():
    from adapters.candidates.blt2_ad_heat_capacity import (
        Blt2AdDosHistogramSampleWeightsAdapter)
    return Blt2AdDosHistogramSampleWeightsAdapter()


def _blt2_ad_heat_capacity_weights():
    from adapters.candidates.blt2_ad_heat_capacity import (
        Blt2AdHeatCapacitySampleWeightsAdapter)
    return Blt2AdHeatCapacitySampleWeightsAdapter()


_REGISTRY["band_derivative"] = {"blt2-ad": _blt2_ad}
_REGISTRY["scalar_coupling_spectrum"] = {"quspin-ad": _quspin_ad}
_REGISTRY["fipy.minmod_face_map_and_flux_objective_wrt_cell_field"] = {
    "fipy-ad": _fipy_ad_minmod_face_map,
}
_REGISTRY["fipy.arithmetic_face_map_and_linear_flux_wrt_cell_field"] = {
    "fipy-ad": _fipy_ad_arithmetic_face_flux,
}
_REGISTRY["blt2.heat_capacity_wrt_density_of_states"] = {
    "blt2-ad": _blt2_ad_heat_capacity_dos,
}
_REGISTRY["blt2.dos_histogram_wrt_sample_weights"] = {
    "blt2-ad": _blt2_ad_dos_histogram_weights,
}
_REGISTRY["blt2.heat_capacity_wrt_dos_sample_weights"] = {
    "blt2-ad": _blt2_ad_heat_capacity_weights,
}


def register(capability: str, candidate: str, factory: Callable[[], object]) -> None:
    """Public runtime registration (integrator-added 2026-08-16).

    Added so parallel problem agents can contribute new capabilities from their
    own package-scoped files without editing this shared module: a driver calls
    register() at startup, then get() as usual. Idempotent for an identical
    factory; refuses to overwrite a different one -- silently replacing an
    adapter would put the wrong provenance on a frozen snapshot (same
    non-clobbering rule as ad-oracle-core's CONTROL_KINDS precedent).
    """
    row = _REGISTRY.setdefault(capability, {})
    if candidate in row and row[candidate] is not factory:
        raise ValueError(
            "refusing to overwrite existing adapter %r/%r" % (capability, candidate)
        )
    row[candidate] = factory


def available(capability: str):
    """Candidate names registered for a capability."""
    return sorted(_REGISTRY.get(capability, {}))


def get(capability: str, candidate: str):
    """Construct the adapter for `candidate` under `capability`.

    Raises rather than falling back to a default: a benchmark that silently
    measured a different package than the one asked for would put the wrong name
    on a frozen snapshot.
    """
    try:
        factory = _REGISTRY[capability][candidate]
    except KeyError:
        raise KeyError(
            "no adapter for capability %r candidate %r; registered: %r"
            % (capability, candidate, {k: sorted(v) for k, v in _REGISTRY.items()})
        ) from None
    return factory()
