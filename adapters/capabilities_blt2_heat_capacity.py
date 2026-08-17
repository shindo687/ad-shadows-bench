"""Interface-neutral capabilities for ADBC-BLT2-04 and ADBC-BLT2-05."""

from __future__ import annotations

from typing import Any, Protocol

import numpy as np


HEAT_CAPACITY_DOS_PROTOCOL = "blt2.heat_capacity_wrt_density_of_states"
HEAT_CAPACITY_WEIGHTS_PROTOCOL = "blt2.heat_capacity_wrt_dos_sample_weights"
DOS_HISTOGRAM_WEIGHTS_PROTOCOL = "blt2.dos_histogram_wrt_sample_weights"


class HeatCapacityDosCapability(Protocol):
    """Electronic heat capacity and its gradient w.r.t. the DOS vector."""

    name: str
    version: str

    def prepare(self, epsilon: np.ndarray, temperature: float, mu: float,
                dosweight: float) -> Any:
        """Freeze the energy grid and scalar host controls."""

    def heat_capacity(self, state: Any, dos: np.ndarray) -> float:
        """Scalar electronic heat capacity for the frozen controls."""

    def heat_capacity_gradient(self, state: Any,
                               dos: np.ndarray) -> np.ndarray:
        """Full ``dC_v/dDOS`` in energy-grid order."""


class DosHistogramSampleWeightsCapability(Protocol):
    """Direct weighted-DOS map, independent of every downstream quantity."""

    name: str
    version: str

    def prepare(self, energy_samples: np.ndarray, erange: tuple,
                n_bins: int) -> Any:
        """Freeze only bin membership and histogram normalization."""

    def dos_histogram(self, state: Any, sample_weights: np.ndarray) -> np.ndarray:
        """DOS vector in bin-center order."""

    def dos_histogram_jacobian(self, state: Any,
                               sample_weights: np.ndarray) -> np.ndarray:
        """Full ``dDOS/dweights``, rows=bins and columns=samples."""


class HeatCapacitySampleWeightsCapability(Protocol):
    """Weighted DOS histogram and downstream heat-capacity composition."""

    name: str
    version: str

    def prepare(self, energy_samples: np.ndarray, erange: tuple,
                n_bins: int, temperature: float, mu: float,
                dosweight: float) -> Any:
        """Freeze bin membership and downstream heat-capacity controls."""

    def dos_histogram(self, state: Any, sample_weights: np.ndarray) -> np.ndarray:
        """DOS vector in bin-center order."""

    def dos_histogram_jacobian(self, state: Any,
                               sample_weights: np.ndarray) -> np.ndarray:
        """Full ``dDOS/dweights``, rows=bins and columns=samples."""

    def heat_capacity(self, state: Any, sample_weights: np.ndarray) -> float:
        """Scalar heat capacity of the weighted DOS."""

    def heat_capacity_gradient(self, state: Any,
                               sample_weights: np.ndarray) -> np.ndarray:
        """Full ``dC_v/dweights`` in original sample order."""

    def heat_capacity_wrt_dos(self, state: Any,
                              dos: np.ndarray) -> np.ndarray:
        """Downstream DOS gradient used to audit the explicit chain rule."""
