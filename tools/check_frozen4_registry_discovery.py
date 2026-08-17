"""Fresh-process discovery check for the five Wave-2A capability routes.

This script deliberately imports only the public registry.  Availability must
therefore be populated without a test-local registration hook and without
eagerly importing JAX, host libraries, or candidate implementations.
"""

from __future__ import annotations

import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adapters import registry  # noqa: E402


EXPECTED = {
    "fipy.minmod_face_map_and_flux_objective_wrt_cell_field": ["fipy-ad"],
    "fipy.arithmetic_face_map_and_linear_flux_wrt_cell_field": ["fipy-ad"],
    "blt2.heat_capacity_wrt_density_of_states": ["blt2-ad"],
    "blt2.dos_histogram_wrt_sample_weights": ["blt2-ad"],
    "blt2.heat_capacity_wrt_dos_sample_weights": ["blt2-ad"],
}


def main() -> None:
    discovered = {protocol: registry.available(protocol)
                  for protocol in EXPECTED}
    if discovered != EXPECTED:
        raise AssertionError("public registry discovery mismatch")

    prohibited_prefixes = (
        "adapters.candidates.fipy_ad_face_maps",
        "adapters.candidates.blt2_ad_heat_capacity",
        "jax",
        "fipy",
        "BoltzTraP2",
    )
    eager_imports = sorted(
        name for name in sys.modules
        if name == prohibited_prefixes[0]
        or name == prohibited_prefixes[1]
        or name == "jax"
        or name.startswith("jax.")
        or name == "fipy"
        or name.startswith("fipy.")
        or name == "BoltzTraP2"
        or name.startswith("BoltzTraP2.")
    )
    if eager_imports:
        raise AssertionError("registry imported implementations eagerly: %s"
                             % eager_imports)

    print(json.dumps({
        "status": "fresh_process_public_registry_discovery_pass",
        "discovered": discovered,
        "eager_candidate_or_host_imports": eager_imports,
        "timing_performed": False,
        "snapshot_written": False,
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
