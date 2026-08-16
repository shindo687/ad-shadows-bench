"""Registration entry point for all three pmg-ad capabilities.

THIS FILE HOLDS NO IMPLEMENTATION. Under the integrator's 2026-08-16 convention
each capability lives in its own pair of files, and this batch's three are:

  * `periodic_electrostatic_force`   (ADBC-PMG-01)
        adapters/capabilities_pmg_electrostatics.py
        adapters/candidates/pmg_ad_electrostatics.py
  * `elastic_moduli_jacobian`        (ADBC-PMG-02)
        adapters/capabilities_pmg_elasticity.py
        adapters/candidates/pmg_ad_elasticity.py
  * `interplanar_spacing_jacobian`   (ADBC-PMG-03)
        adapters/capabilities_pmg_diffraction.py
        adapters/candidates/pmg_ad_diffraction.py

with the shared loader and version stamp in `_pmg_ad_common.py`.

WHY THIS AGGREGATOR STILL EXISTS AFTER THE SPLIT

Provenance, not convenience. The three frozen snapshots in `results/verified/`
were graded before the split and record `adapter_registration` naming
`adapters.candidates.pmg_ad.register`. Deleting this module would leave three
append-only snapshots pointing at something the repository no longer contains,
which is a worse outcome than one module that forwards. It forwards and nothing
else, so there is no second copy of anything to drift.

The three drivers call `pmg_ad.register(registry)` once at startup. Registration
goes through `adapters.registry.register`, the public runtime seam the integrator
added in d9bf461 -- idempotent for an identical factory, and refusing to overwrite
a different one. An earlier revision of this batch wrote into `registry._REGISTRY`
directly, which is exactly the silent-overwrite behaviour that function was added
to refuse; it was replaced as soon as the public seam appeared.
"""

from __future__ import annotations

from adapters.candidates import pmg_ad_diffraction, pmg_ad_elasticity, pmg_ad_electrostatics

#: Re-exported so an existing import of this module keeps resolving. The classes
#: themselves live in the topic modules and are not duplicated here.
PmgAdEwaldAdapter = pmg_ad_electrostatics.PmgAdEwaldAdapter
PmgAdElasticAdapter = pmg_ad_elasticity.PmgAdElasticAdapter
PmgAdSpacingAdapter = pmg_ad_diffraction.PmgAdSpacingAdapter

_TOPIC_MODULES = (pmg_ad_electrostatics, pmg_ad_elasticity, pmg_ad_diffraction)


def register(registry_module) -> dict:
    """Install all three capabilities. Safe to call more than once per process.

    The return value goes into the frozen snapshot so a reader can see how the
    wiring happened: it is a runtime registration rather than a committed row in
    `registry.py`, and saying so is the point -- a snapshot that implied committed
    wiring would name something the repository does not contain.
    """
    installed = {}
    for module in _TOPIC_MODULES:
        result = module.register(registry_module)
        installed[result["capability"]] = [result["candidate"]]
    return {
        "mechanism": "adapters.registry.register (public runtime seam, added in d9bf461)",
        "entry_point": "adapters.candidates.pmg_ad.register, forwarding to three topic modules",
        "reason": ("registry.py and interface.py are not edited by this batch; the integrator's "
                   "2026-08-16 convention puts each capability in "
                   "adapters/capabilities_pmg_<topic>.py plus "
                   "adapters/candidates/pmg_ad_<topic>.py, and the public seam is how a driver "
                   "wires them in at startup"),
        "capability_modules": {
            "periodic_electrostatic_force": "adapters/capabilities_pmg_electrostatics.py",
            "elastic_moduli_jacobian": "adapters/capabilities_pmg_elasticity.py",
            "interplanar_spacing_jacobian": "adapters/capabilities_pmg_diffraction.py",
        },
        "capabilities_installed": installed,
    }
