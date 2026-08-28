"""QuSpin-free scientific reference for ADBC-QUSPIN-07.

This module implements the SSH Hamiltonian and finite-temperature unequal-time
density correlator directly from the equations in QuSpin Part II.  It must stay
free of QuSpin imports and must never consume a matrix produced by QuSpin.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Literal

import numpy as np


Mutation = Literal[
    "flip_periodic_boundary_bond_sign",
    "remove_staggered_potential",
    "replace_remote_density_projector_with_site_zero",
]


def load_frozen_input(path: Path) -> dict[str, Any]:
    """Load and validate the frozen paper-scale input without importing QuSpin."""

    raw = Path(path).read_bytes()
    config = json.loads(raw)
    if config.get("problem_id") != "ADBC-QUSPIN-07":
        raise ValueError("expected ADBC-QUSPIN-07 input")
    if config.get("workflow_id") != "QUSPIN-WF-04":
        raise ValueError("expected QUSPIN-WF-04 input")
    if config.get("source_commit") != (
        "f0a5bf4adeb84a12855760059ee20078d2aa0d63"
    ):
        raise ValueError("input is not bound to pinned QuSpin 1.0.1 source")
    length = int(config["L"])
    if length < 4 or length % 2:
        raise ValueError("L must be an even integer of at least four sites")
    if int(config["time_num"]) < 2:
        raise ValueError("time_num must be at least two")
    finite_fields = ("J", "deltaJ", "Delta", "beta", "time_start", "time_stop")
    if not all(np.isfinite(float(config[name])) for name in finite_fields):
        raise ValueError("all continuous inputs must be finite")
    if float(config["beta"]) <= 0.0:
        raise ValueError("beta must be positive")
    if float(config["time_stop"]) <= float(config["time_start"]):
        raise ValueError("time_stop must exceed time_start")
    config["input_sha256"] = hashlib.sha256(raw).hexdigest()
    return config


def build_site_hamiltonian(
    length: int,
    coupling: float,
    dimerization: float,
    staggered_potential: float,
    *,
    mutation: Mutation | None = None,
) -> np.ndarray:
    """Construct Eq. (SSH) directly in the ordered one-particle site basis."""

    matrix = np.zeros((length, length), dtype=np.float64)
    for site in range(length):
        neighbour = (site + 1) % length
        hopping = -(coupling + dimerization * (-1) ** site)
        if mutation == "flip_periodic_boundary_bond_sign" and site == length - 1:
            hopping = -hopping
        matrix[site, neighbour] += hopping
        matrix[neighbour, site] += hopping
    if mutation != "remove_staggered_potential":
        matrix[np.diag_indices(length)] = [
            staggered_potential * (-1) ** site for site in range(length)
        ]
    return matrix


def reduced_brillouin_momenta(length: int) -> np.ndarray:
    """Return the paper's reduced Brillouin-zone grid [-pi/2, pi/2)."""

    return -np.pi / 2.0 + 2.0 * np.pi * np.arange(length // 2) / length


def build_fourier_transform(length: int, momenta: np.ndarray) -> np.ndarray:
    """Build the explicit even/odd sublattice transform used by the paper."""

    transform = np.zeros((length, length), dtype=np.complex128)
    normalisation = np.sqrt(2.0 / length)
    even_sites = np.arange(0, length, 2)
    odd_sites = np.arange(1, length, 2)
    for momentum_index, momentum in enumerate(momenta):
        transform[even_sites, 2 * momentum_index] = (
            normalisation * np.exp(-1j * momentum * even_sites)
        )
        transform[odd_sites, 2 * momentum_index + 1] = (
            normalisation * np.exp(-1j * momentum * odd_sites)
        )
    return transform


def build_bloch_blocks(
    momenta: np.ndarray,
    coupling: float,
    dimerization: float,
    staggered_potential: float,
) -> np.ndarray:
    """Construct every 2 by 2 Bloch matrix printed in QuSpin Part II."""

    blocks = np.empty((momenta.size, 2, 2), dtype=np.complex128)
    for index, momentum in enumerate(momenta):
        off_diagonal = (
            -(coupling + dimerization) * np.exp(-1j * momentum)
            - (coupling - dimerization) * np.exp(+1j * momentum)
        )
        blocks[index] = np.asarray(
            [
                [staggered_potential, off_diagonal],
                [off_diagonal.conjugate(), -staggered_potential],
            ],
            dtype=np.complex128,
        )
    return blocks


def thermal_correlator(
    hamiltonian: np.ndarray,
    times: np.ndarray,
    beta: float,
    remote_site: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Evaluate Tr[f(H) n_remote(t) n_0] by an independent spectral sum."""

    energies, vectors = np.linalg.eigh(hamiltonian)
    occupations = 1.0 / (np.exp(beta * energies) + 1.0)
    density_zero = np.zeros_like(hamiltonian)
    density_remote = np.zeros_like(hamiltonian)
    density_zero[0, 0] = 1.0
    density_remote[remote_site, remote_site] = 1.0
    density_zero_energy = vectors.conj().T @ density_zero @ vectors
    density_remote_energy = vectors.conj().T @ density_remote @ vectors
    kernel = (
        occupations[:, None]
        * density_remote_energy
        * density_zero_energy.T
    )
    energy_differences = energies[:, None] - energies[None, :]
    correlator = np.asarray(
        [
            np.sum(kernel * np.exp(1j * energy_differences * time))
            for time in times
        ],
        dtype=np.complex128,
    )
    return energies, occupations, correlator


def run_reference(
    config: dict[str, Any], *, mutation: Mutation | None = None
) -> dict[str, np.ndarray]:
    """Generate all independent arrays for the frozen paper-scale workflow."""

    length = int(config["L"])
    coupling = float(config["J"])
    dimerization = float(config["deltaJ"])
    staggered = float(config["Delta"])
    times = np.linspace(
        float(config["time_start"]),
        float(config["time_stop"]),
        int(config["time_num"]),
        dtype=np.float64,
    )
    site_hamiltonian = build_site_hamiltonian(
        length,
        coupling,
        dimerization,
        staggered,
        mutation=mutation,
    )
    momenta = reduced_brillouin_momenta(length)
    fourier_transform = build_fourier_transform(length, momenta)
    bloch_blocks = build_bloch_blocks(
        momenta, coupling, dimerization, staggered
    )
    remote_site = 0 if mutation == (
        "replace_remote_density_projector_with_site_zero"
    ) else length // 2
    energies, occupations, correlator = thermal_correlator(
        site_hamiltonian, times, float(config["beta"]), remote_site
    )
    block_energies = np.sort(
        np.linalg.eigvalsh(bloch_blocks).reshape(-1)
    )
    transformed = fourier_transform.conj().T @ site_hamiltonian @ fourier_transform
    explicit_block_diagonal = np.zeros_like(transformed)
    for index, block in enumerate(bloch_blocks):
        start = 2 * index
        explicit_block_diagonal[start : start + 2, start : start + 2] = block
    return {
        "times": times,
        "site_hamiltonian": site_hamiltonian,
        "momenta": momenta,
        "fourier_transform": fourier_transform,
        "bloch_blocks": bloch_blocks,
        "transformed_site_hamiltonian": transformed,
        "explicit_block_diagonal": explicit_block_diagonal,
        "real_space_energies": energies,
        "block_energies": block_energies,
        "fermi_dirac_occupations": occupations,
        "finite_temperature_correlator_complex": correlator,
        "finite_temperature_correlator": correlator.real,
        "remote_site": np.asarray(remote_site, dtype=np.int64),
    }


def array_byte_digests(arrays: dict[str, np.ndarray]) -> dict[str, str]:
    """Return stable digests of dtype, shape and C-order array bytes."""

    result: dict[str, str] = {}
    for name, value in sorted(arrays.items()):
        array = np.ascontiguousarray(np.asarray(value))
        digest = hashlib.sha256()
        digest.update(array.dtype.str.encode("ascii"))
        digest.update(json.dumps(list(array.shape), separators=(",", ":")).encode())
        digest.update(array.tobytes(order="C"))
        result[name] = digest.hexdigest()
    return result
