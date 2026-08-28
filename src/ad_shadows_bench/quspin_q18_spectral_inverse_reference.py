"""Candidate-independent L4/P3 spectral-inverse reference for Q18.

The implementation constructs the affine spin Hamiltonian directly inside
exact total-Sz sectors.  It imports neither QuSpin nor an automatic-
differentiation package.  Degenerate full-space energy clusters are represented
by their symmetry-resolved projectors; no derivative of an arbitrary basis
inside a degenerate cluster is exposed.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Any

import numpy as np


PARAMETER_NAMES = ("J1_meV", "J2_meV", "A_meV")
SITE_COUNT = 4
LOCAL_SPIN = 3.5
LOCAL_DIMENSION = 8
HILBERT_DIMENSION = LOCAL_DIMENSION**SITE_COUNT
RAISING_ORDERS = (1, 2, 3, 4)
SPECTROSCOPY_SITE = 0
CLUSTER_EPSILON_MULTIPLIER = 256.0


@dataclass(frozen=True)
class SectorOperators:
    """Product basis and the three affine Hamiltonian terms for one sector."""

    total_sz: int
    full_indices: np.ndarray
    digits: np.ndarray
    parameter_matrices: np.ndarray


@dataclass(frozen=True)
class SectorSolution:
    """Hermitian eigensystem and parameter derivatives for one sector."""

    total_sz: int
    full_indices: np.ndarray
    digits: np.ndarray
    parameter_matrices: np.ndarray
    energies: np.ndarray
    vectors: np.ndarray
    energy_derivatives: np.ndarray
    response_coefficients: np.ndarray


def _canonical_basis() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    indices = np.arange(HILBERT_DIMENSION, dtype=np.int64)
    digits = np.empty((HILBERT_DIMENSION, SITE_COUNT), dtype=np.int8)
    remainder = indices.copy()
    for site in range(SITE_COUNT - 1, -1, -1):
        digits[:, site] = remainder % LOCAL_DIMENSION
        remainder //= LOCAL_DIMENSION
    total_sz_twice = np.sum(
        7 - 2 * digits.astype(np.int16), axis=1, dtype=np.int16
    )
    return indices, digits, total_sz_twice


def _raising_coefficient(digit: int) -> float:
    m = LOCAL_SPIN - float(digit)
    return float(np.sqrt(LOCAL_SPIN * (LOCAL_SPIN + 1.0) - m * (m + 1.0)))


def _lowering_coefficient(digit: int) -> float:
    m = LOCAL_SPIN - float(digit)
    return float(np.sqrt(LOCAL_SPIN * (LOCAL_SPIN + 1.0) - m * (m - 1.0)))


def _target_full_index(source: int, changes: dict[int, int]) -> int:
    strides = (LOCAL_DIMENSION**3, LOCAL_DIMENSION**2, LOCAL_DIMENSION, 1)
    return int(source + sum(strides[site] * delta for site, delta in changes.items()))


def _add_exchange_matrix(
    matrix: np.ndarray,
    sector_digits: np.ndarray,
    sector_indices: np.ndarray,
    full_to_local: np.ndarray,
    left: int,
    right: int,
) -> None:
    for column, (full_index, state_digits) in enumerate(
        zip(sector_indices, sector_digits, strict=True)
    ):
        left_digit = int(state_digits[left])
        right_digit = int(state_digits[right])
        left_m = LOCAL_SPIN - left_digit
        right_m = LOCAL_SPIN - right_digit
        matrix[column, column] += left_m * right_m

        if left_digit > 0 and right_digit < LOCAL_DIMENSION - 1:
            target = _target_full_index(
                int(full_index), {left: -1, right: 1}
            )
            row = int(full_to_local[target])
            if row < 0:
                raise RuntimeError("exchange transition left its total-Sz sector")
            matrix[row, column] += 0.5 * _raising_coefficient(
                left_digit
            ) * _lowering_coefficient(right_digit)

        if left_digit < LOCAL_DIMENSION - 1 and right_digit > 0:
            target = _target_full_index(
                int(full_index), {left: 1, right: -1}
            )
            row = int(full_to_local[target])
            if row < 0:
                raise RuntimeError("exchange transition left its total-Sz sector")
            matrix[row, column] += 0.5 * _lowering_coefficient(
                left_digit
            ) * _raising_coefficient(right_digit)


@lru_cache(maxsize=1)
def sector_operators() -> tuple[SectorOperators, ...]:
    """Return immutable operator data for nonnegative total-Sz sectors.

    Spin inversion makes the negative sectors isospectral.  Keeping only
    total Sz = 0,...,14 halves the eigensolver work while retaining exact
    multiplicities in the full 4096-dimensional Hilbert space.
    """

    full_indices, digits, total_sz_twice = _canonical_basis()
    records: list[SectorOperators] = []
    nearest = ((0, 1), (1, 2), (2, 3))
    next_nearest = ((0, 2), (1, 3))
    for total_sz in range(15):
        indices = full_indices[total_sz_twice == 2 * total_sz]
        sector_digits = digits[indices]
        dimension = int(indices.size)
        matrices = np.zeros((3, dimension, dimension), dtype=np.float64)
        full_to_local = np.full(HILBERT_DIMENSION, -1, dtype=np.int32)
        full_to_local[indices] = np.arange(dimension, dtype=np.int32)
        for left, right in nearest:
            _add_exchange_matrix(
                matrices[0],
                sector_digits,
                indices,
                full_to_local,
                left,
                right,
            )
        for left, right in next_nearest:
            _add_exchange_matrix(
                matrices[1],
                sector_digits,
                indices,
                full_to_local,
                left,
                right,
            )
        local_m = LOCAL_SPIN - sector_digits.astype(np.float64)
        matrices[2, np.arange(dimension), np.arange(dimension)] = np.sum(
            local_m * local_m, axis=1
        )
        asymmetry = float(np.max(np.abs(matrices - matrices.transpose(0, 2, 1))))
        if asymmetry > 16.0 * np.finfo(np.float64).eps:
            raise RuntimeError(f"sector {total_sz} operator is not symmetric")
        matrices.setflags(write=False)
        indices.setflags(write=False)
        sector_digits.setflags(write=False)
        records.append(
            SectorOperators(total_sz, indices, sector_digits, matrices)
        )
    covered = int(records[0].full_indices.size) + 2 * sum(
        int(record.full_indices.size) for record in records[1:]
    )
    if covered != HILBERT_DIMENSION:
        raise RuntimeError("nonnegative sectors and spin inversion do not cover 4096 states")
    return tuple(records)


@lru_cache(maxsize=4)
def _raising_matrix(source_total_sz: int) -> np.ndarray:
    operators = sector_operators()
    source = operators[source_total_sz]
    target = operators[source_total_sz + 1]
    full_to_target = np.full(HILBERT_DIMENSION, -1, dtype=np.int32)
    full_to_target[target.full_indices] = np.arange(
        target.full_indices.size, dtype=np.int32
    )
    matrix = np.zeros(
        (target.full_indices.size, source.full_indices.size), dtype=np.float64
    )
    stride = LOCAL_DIMENSION ** (SITE_COUNT - 1 - SPECTROSCOPY_SITE)
    for column, (full_index, state_digits) in enumerate(
        zip(source.full_indices, source.digits, strict=True)
    ):
        digit = int(state_digits[SPECTROSCOPY_SITE])
        if digit == 0:
            continue
        target_full_index = int(full_index) - stride
        row = int(full_to_target[target_full_index])
        if row < 0:
            raise RuntimeError("local raising transition entered the wrong sector")
        matrix[row, column] = _raising_coefficient(digit)
    matrix.setflags(write=False)
    return matrix


def solve_sectors(
    theta_mev: np.ndarray, *, compute_derivatives: bool = True
) -> tuple[SectorSolution, ...]:
    """Solve every nonnegative exact-symmetry sector and its perturbations."""

    theta = np.asarray(theta_mev, dtype=np.float64)
    if theta.shape != (3,) or not np.all(np.isfinite(theta)):
        raise ValueError("theta_mev must contain three finite float64 values")
    solutions: list[SectorSolution] = []
    for operators in sector_operators():
        hamiltonian = np.tensordot(
            theta, operators.parameter_matrices, axes=(0, 0)
        )
        energies, vectors = np.linalg.eigh(hamiltonian)
        derivatives = np.empty((3, energies.size), dtype=np.float64)
        responses = np.zeros(
            (3, energies.size, energies.size), dtype=np.float64
        )
        if energies.size > 1:
            denominator = energies[None, :] - energies[:, None]
            off_diagonal = ~np.eye(energies.size, dtype=bool)
            minimum_gap = float(np.min(np.abs(denominator[off_diagonal])))
            tolerance = (
                CLUSTER_EPSILON_MULTIPLIER
                * energies.size
                * np.finfo(np.float64).eps
                * max(1.0, float(np.max(np.abs(energies))))
            )
            if minimum_gap <= tolerance:
                raise RuntimeError(
                    "a same-total-Sz eigenspace is degenerate; the registered "
                    "singleton-sector projector contract is not satisfied"
                )
        if compute_derivatives:
            for parameter_index, operator in enumerate(
                operators.parameter_matrices
            ):
                transformed = vectors.T @ operator @ vectors
                derivatives[parameter_index] = np.diag(transformed)
                if energies.size > 1:
                    coefficient = responses[parameter_index]
                    coefficient[off_diagonal] = (
                        transformed[off_diagonal] / denominator[off_diagonal]
                    )
        else:
            derivatives.fill(0.0)
        solutions.append(
            SectorSolution(
                operators.total_sz,
                operators.full_indices,
                operators.digits,
                operators.parameter_matrices,
                np.asarray(energies, dtype=np.float64),
                np.asarray(vectors, dtype=np.float64),
                derivatives,
                responses,
            )
        )
    return tuple(solutions)


def _cluster_table(
    solutions: tuple[SectorSolution, ...], *, require_all_isolated: bool
) -> dict[str, np.ndarray]:
    ground_energy = float(solutions[0].energies[0])
    records: list[tuple[float, int, int, int]] = []
    for solution in solutions:
        multiplicity = 1 if solution.total_sz == 0 else 2
        for rank, energy in enumerate(solution.energies):
            records.append(
                (
                    float(energy - ground_energy),
                    int(solution.total_sz),
                    int(rank),
                    multiplicity,
                )
            )
    records.sort(key=lambda row: (row[0], row[1], row[2]))
    excitation = np.asarray([row[0] for row in records], dtype=np.float64)
    abs_total_sz = np.asarray([row[1] for row in records], dtype=np.int16)
    rank = np.asarray([row[2] for row in records], dtype=np.int32)
    multiplicity = np.asarray([row[3] for row in records], dtype=np.int8)
    if excitation.size != 2220 or int(np.sum(multiplicity)) != HILBERT_DIMENSION:
        raise RuntimeError("cluster table does not cover the full Hilbert space")
    gaps = np.diff(excitation)
    cluster_tolerance = (
        CLUSTER_EPSILON_MULTIPLIER
        * HILBERT_DIMENSION
        * np.finfo(np.float64).eps
        * max(1.0, float(np.max(np.abs(excitation))))
    )
    if require_all_isolated and np.any(gaps <= cluster_tolerance):
        raise RuntimeError(
            "two symmetry-resolved clusters are not externally isolated"
        )
    external_gap = np.empty_like(excitation)
    external_gap[0] = gaps[0]
    external_gap[-1] = gaps[-1]
    if excitation.size > 2:
        external_gap[1:-1] = np.minimum(gaps[:-1], gaps[1:])
    return {
        "all_cluster_excitation_energies_meV": excitation,
        "all_cluster_abs_total_sz": abs_total_sz,
        "all_cluster_sector_rank": rank,
        "all_cluster_multiplicity": multiplicity,
        "all_cluster_external_gap_meV": external_gap,
        "cluster_tolerance_meV": np.asarray(cluster_tolerance),
    }


def discover_target_definition(
    theta_star_mev: np.ndarray,
    omega_maximum_mev: float,
) -> dict[str, np.ndarray]:
    """Discover the target cluster partition before freezing its manifest."""

    solutions = solve_sectors(theta_star_mev, compute_derivatives=False)
    table = _cluster_table(solutions, require_all_isolated=True)
    excitation = table["all_cluster_excitation_energies_meV"]
    low_indices = np.flatnonzero(excitation <= float(omega_maximum_mev))
    if low_indices.size == 0 or not np.array_equal(
        low_indices, np.arange(low_indices.size, dtype=np.int64)
    ):
        raise RuntimeError("registered low-energy clusters must form a prefix")
    definition = {name: np.array(value, copy=True) for name, value in table.items()}
    definition["low_cluster_indices"] = low_indices.astype(np.int32)
    return definition


def audit_registered_domain_point(
    theta_mev: np.ndarray,
    definition: dict[str, np.ndarray],
    omega_maximum_mev: float,
) -> dict[str, Any]:
    """Check value-only branch and gap gates without computing derivatives."""

    theta = np.asarray(theta_mev, dtype=np.float64)
    if theta.shape != (3,) or not np.all(np.isfinite(theta)):
        raise ValueError("theta_mev must contain three finite values")
    sector_energies: list[np.ndarray] = []
    same_sector_minimum_gap = np.inf
    for operators in sector_operators():
        hamiltonian = np.tensordot(
            theta, operators.parameter_matrices, axes=(0, 0)
        )
        energies = np.asarray(np.linalg.eigvalsh(hamiltonian), dtype=np.float64)
        sector_energies.append(energies)
        if energies.size > 1:
            same_sector_minimum_gap = min(
                same_sector_minimum_gap, float(np.min(np.diff(energies)))
            )
    ground_energy = float(sector_energies[0][0])
    ground_gap = min(
        float(sector_energies[0][1] - ground_energy),
        min(float(values[0] - ground_energy) for values in sector_energies[1:]),
    )
    records: list[tuple[float, int, int]] = []
    for total_sz, values in enumerate(sector_energies):
        records.extend(
            (float(value - ground_energy), total_sz, rank)
            for rank, value in enumerate(values)
        )
    records.sort(key=lambda row: (row[0], row[1], row[2]))
    excitation = np.asarray([row[0] for row in records], dtype=np.float64)
    keys = [(row[1], row[2]) for row in records]
    lookup = {key: index for index, key in enumerate(keys)}
    gaps = np.diff(excitation)
    external_gap = np.empty_like(excitation)
    external_gap[0] = gaps[0]
    external_gap[-1] = gaps[-1]
    external_gap[1:-1] = np.minimum(gaps[:-1], gaps[1:])
    fixed_keys = list(
        zip(
            np.asarray(definition["all_cluster_abs_total_sz"], dtype=np.int64),
            np.asarray(definition["all_cluster_sector_rank"], dtype=np.int64),
            strict=True,
        )
    )
    low_count = int(np.asarray(definition["low_cluster_indices"]).size)
    registered_keys = fixed_keys[:low_count]
    registered_set = set(registered_keys)
    current_registered_order = [key for key in keys if key in registered_set]
    registered_positions = np.asarray(
        [lookup[key] for key in registered_keys], dtype=np.int64
    )
    tolerance = (
        CLUSTER_EPSILON_MULTIPLIER
        * HILBERT_DIMENSION
        * np.finfo(np.float64).eps
        * max(1.0, float(np.max(np.abs(excitation))))
    )
    minimum_registered_gap = float(np.min(external_gap[registered_positions]))
    maximum_registered_energy = float(np.max(excitation[registered_positions]))
    return {
        "ground_is_total_Sz_zero": bool(
            ground_energy < min(values[0] for values in sector_energies[1:])
        ),
        "ground_gap_meV": ground_gap,
        "same_sector_minimum_gap_meV": float(same_sector_minimum_gap),
        "registered_minimum_external_gap_meV": minimum_registered_gap,
        "registered_order_unchanged": current_registered_order == registered_keys,
        "registered_maximum_excitation_meV": maximum_registered_energy,
        "registered_inside_fixed_grid": bool(
            maximum_registered_energy <= float(omega_maximum_mev)
        ),
        "numeric_cluster_tolerance_meV": float(tolerance),
        "passed": bool(
            ground_gap > tolerance
            and same_sector_minimum_gap > tolerance
            and minimum_registered_gap > tolerance
            and current_registered_order == registered_keys
            and maximum_registered_energy <= float(omega_maximum_mev)
        ),
    }


def _validate_fixed_definition(definition: dict[str, np.ndarray]) -> None:
    required = {
        "all_cluster_abs_total_sz",
        "all_cluster_sector_rank",
        "all_cluster_multiplicity",
        "low_cluster_indices",
    }
    missing = sorted(required - set(definition))
    if missing:
        raise ValueError(f"fixed target definition is missing {missing}")
    abs_sz = np.asarray(definition["all_cluster_abs_total_sz"])
    rank = np.asarray(definition["all_cluster_sector_rank"])
    multiplicity = np.asarray(definition["all_cluster_multiplicity"])
    low = np.asarray(definition["low_cluster_indices"])
    if not (abs_sz.shape == rank.shape == multiplicity.shape == (2220,)):
        raise ValueError("fixed target cluster arrays must all have length 2220")
    if np.any(abs_sz < 0) or np.any(abs_sz > 14):
        raise ValueError("fixed target contains an impossible total-Sz label")
    if not np.array_equal(multiplicity, np.where(abs_sz == 0, 1, 2)):
        raise ValueError("fixed target multiplicities violate spin inversion")
    if low.ndim != 1 or not np.array_equal(low, np.arange(low.size)):
        raise ValueError("fixed low-energy cluster list must be an ordered prefix")


def _registered_cluster_values(
    solutions: tuple[SectorSolution, ...],
    definition: dict[str, np.ndarray],
) -> tuple[np.ndarray, np.ndarray]:
    _validate_fixed_definition(definition)
    abs_sz = np.asarray(definition["all_cluster_abs_total_sz"], dtype=np.int64)
    ranks = np.asarray(definition["all_cluster_sector_rank"], dtype=np.int64)
    ground_energy = float(solutions[0].energies[0])
    ground_derivative = np.asarray(
        solutions[0].energy_derivatives[:, 0], dtype=np.float64
    )
    energy = np.empty(abs_sz.size, dtype=np.float64)
    derivative = np.empty((3, abs_sz.size), dtype=np.float64)
    for index, (sector, rank) in enumerate(zip(abs_sz, ranks, strict=True)):
        solution = solutions[int(sector)]
        if rank < 0 or rank >= solution.energies.size:
            raise ValueError("fixed cluster rank is outside its total-Sz sector")
        energy[index] = solution.energies[int(rank)] - ground_energy
        derivative[:, index] = (
            solution.energy_derivatives[:, int(rank)] - ground_derivative
        )
    return energy, derivative


def _registered_low_projector_receipt(
    solutions: tuple[SectorSolution, ...],
    definition: dict[str, np.ndarray],
) -> dict[str, np.ndarray]:
    """Pack every registered projector and its three parameter derivatives.

    Each target cluster is simple inside one exact nonnegative-total-Sz block.
    For a nonzero total Sz, spin inversion supplies the isomorphic negative
    block.  The upper triangle of the representative block projector is thus
    an exact, basis-invariant receipt for the full one- or two-block cluster;
    ``all_cluster_multiplicity`` records whether the representative occurs
    once or twice in the complete Hilbert space.  Packing avoids materializing
    any unnecessary 4096 by 4096 dense matrix.
    """

    low = np.asarray(definition["low_cluster_indices"], dtype=np.int64)
    abs_sz = np.asarray(definition["all_cluster_abs_total_sz"], dtype=np.int64)
    ranks = np.asarray(definition["all_cluster_sector_rank"], dtype=np.int64)
    dimensions = np.empty(low.size, dtype=np.int32)
    offsets = np.zeros(low.size + 1, dtype=np.int64)
    for output_index, cluster_index in enumerate(low):
        dimension = int(solutions[int(abs_sz[cluster_index])].energies.size)
        dimensions[output_index] = dimension
        offsets[output_index + 1] = (
            offsets[output_index] + dimension * (dimension + 1) // 2
        )
    packed = np.empty(int(offsets[-1]), dtype=np.float64)
    packed_derivative = np.empty((3, int(offsets[-1])), dtype=np.float64)
    for output_index, cluster_index in enumerate(low):
        solution = solutions[int(abs_sz[cluster_index])]
        rank = int(ranks[cluster_index])
        vector = np.asarray(solution.vectors[:, rank], dtype=np.float64)
        vector_derivative = np.asarray(
            [
                solution.vectors
                @ solution.response_coefficients[parameter_index, :, rank]
                for parameter_index in range(3)
            ],
            dtype=np.float64,
        )
        triangle = np.triu_indices(vector.size)
        start = int(offsets[output_index])
        stop = int(offsets[output_index + 1])
        projector = np.outer(vector, vector)
        packed[start:stop] = projector[triangle]
        for parameter_index in range(3):
            derivative = (
                np.outer(vector_derivative[parameter_index], vector)
                + np.outer(vector, vector_derivative[parameter_index])
            )
            packed_derivative[parameter_index, start:stop] = derivative[triangle]
    return {
        "registered_low_projector_packed_values": packed,
        "registered_low_projector_packed_gradients": packed_derivative,
        "registered_low_projector_packed_offsets": offsets,
        "registered_low_projector_sector_dimensions": dimensions,
        "registered_low_projector_cluster_indices": low.astype(np.int32),
        "registered_low_projector_representation": np.asarray(
            "upper_triangle_of_nonnegative_total_Sz_representative;"
            "spin_inversion_partner_included_by_cluster_multiplicity"
        ),
    }


def _raised_states_and_derivatives(
    solutions: tuple[SectorSolution, ...],
) -> tuple[
    list[np.ndarray],
    list[np.ndarray],
    np.ndarray,
    np.ndarray,
    np.ndarray,
    np.ndarray,
]:
    ground = solutions[0]
    ground_state = np.asarray(ground.vectors[:, 0], dtype=np.float64)
    ground_derivative = np.empty((3, ground_state.size), dtype=np.float64)
    for parameter_index in range(3):
        ground_derivative[parameter_index] = (
            ground.vectors @ ground.response_coefficients[parameter_index, :, 0]
        )
    ground_projector = np.outer(ground_state, ground_state)
    ground_projector_derivative = np.asarray(
        [
            np.outer(value, ground_state) + np.outer(ground_state, value)
            for value in ground_derivative
        ],
        dtype=np.float64,
    )
    raised_states: list[np.ndarray] = []
    raised_derivatives: list[np.ndarray] = []
    state = ground_state
    derivative = ground_derivative
    for source_total_sz in range(4):
        raising = _raising_matrix(source_total_sz)
        state = raising @ state
        derivative = derivative @ raising.T
        raised_states.append(np.asarray(state, dtype=np.float64))
        raised_derivatives.append(np.asarray(derivative, dtype=np.float64))
    norms = np.asarray([np.dot(value, value) for value in raised_states])
    norm_derivatives = np.asarray(
        [
            [2.0 * np.dot(derivative[p], state) for state, derivative in zip(
                raised_states, raised_derivatives, strict=True
            )]
            for p in range(3)
        ],
        dtype=np.float64,
    )
    return (
        raised_states,
        raised_derivatives,
        norms,
        norm_derivatives,
        ground_projector,
        ground_projector_derivative,
    )


def _cluster_weights_and_derivatives(
    solutions: tuple[SectorSolution, ...],
    definition: dict[str, np.ndarray],
    raised_states: list[np.ndarray],
    raised_derivatives: list[np.ndarray],
) -> tuple[np.ndarray, np.ndarray]:
    abs_sz = np.asarray(definition["all_cluster_abs_total_sz"], dtype=np.int64)
    ranks = np.asarray(definition["all_cluster_sector_rank"], dtype=np.int64)
    weights = np.zeros((4, abs_sz.size), dtype=np.float64)
    derivatives = np.zeros((3, 4, abs_sz.size), dtype=np.float64)
    for order_index, total_sz in enumerate(RAISING_ORDERS):
        solution = solutions[total_sz]
        state = raised_states[order_index]
        state_derivative = raised_derivatives[order_index]
        amplitude = solution.vectors.T @ state
        positions = np.flatnonzero(abs_sz == total_sz)
        sector_ranks = ranks[positions]
        if not np.array_equal(
            np.sort(sector_ranks), np.arange(solution.energies.size)
        ):
            raise RuntimeError("fixed cluster list does not cover a raising sector")
        weights[order_index, positions] = amplitude[sector_ranks] ** 2
        for parameter_index in range(3):
            coefficient = solution.response_coefficients[parameter_index]
            amplitude_derivative = (
                coefficient.T @ amplitude
                + solution.vectors.T @ state_derivative[parameter_index]
            )
            derivatives[parameter_index, order_index, positions] = (
                2.0
                * amplitude[sector_ranks]
                * amplitude_derivative[sector_ranks]
            )
    return weights, derivatives


def _profiles_and_derivatives(
    omega_grid_mev: np.ndarray,
    fwhm_mev: float,
    excitation_mev: np.ndarray,
    excitation_derivatives: np.ndarray,
    weights: np.ndarray,
    weight_derivatives: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    sigma = float(fwhm_mev) / (2.0 * np.sqrt(2.0 * np.log(2.0)))
    if sigma <= 0.0:
        raise ValueError("Gaussian FWHM must be positive")
    grid = np.asarray(omega_grid_mev, dtype=np.float64)
    profiles = np.zeros((4, grid.size), dtype=np.float64)
    derivatives = np.zeros((3, 4, grid.size), dtype=np.float64)
    for order_index, total_sz in enumerate(RAISING_ORDERS):
        # Zero target weights can acquire nonzero derivatives only at a branch
        # boundary, which the registered domain excludes.  Use the complete
        # total-Sz sector, including numerically tiny nonzero weights.
        positions = np.flatnonzero(
            np.asarray(weights[order_index] != 0.0)
            | np.any(np.asarray(weight_derivatives[:, order_index]) != 0.0, axis=0)
        )
        energy = excitation_mev[positions]
        delta = grid[None, :] - energy[:, None]
        gaussian = np.exp(-0.5 * (delta / sigma) ** 2)
        row_weight = weights[order_index, positions]
        profiles[order_index] = row_weight @ gaussian
        derivative_gaussian_per_energy = gaussian * delta / (sigma * sigma)
        for parameter_index in range(3):
            derivatives[parameter_index, order_index] = (
                weight_derivatives[
                    parameter_index, order_index, positions
                ]
                @ gaussian
                + (row_weight * excitation_derivatives[parameter_index, positions])
                @ derivative_gaussian_per_energy
            )
    return profiles, derivatives


def evaluate_registered_reference(
    theta_mev: np.ndarray,
    definition: dict[str, np.ndarray],
    x_grid: np.ndarray,
    energy_scale_star_mev: float,
    gaussian_fwhm_mev: float,
    *,
    compute_derivatives: bool = True,
) -> dict[str, np.ndarray]:
    """Evaluate all registered values and their three analytic derivatives."""

    solutions = solve_sectors(
        theta_mev, compute_derivatives=compute_derivatives
    )
    current_table = _cluster_table(solutions, require_all_isolated=False)
    fixed_abs_sz = np.asarray(definition["all_cluster_abs_total_sz"])
    fixed_rank = np.asarray(definition["all_cluster_sector_rank"])
    current_keys = list(
        zip(
            np.asarray(current_table["all_cluster_abs_total_sz"], dtype=np.int64),
            np.asarray(current_table["all_cluster_sector_rank"], dtype=np.int64),
            strict=True,
        )
    )
    current_lookup = {key: index for index, key in enumerate(current_keys)}
    fixed_keys = list(
        zip(
            np.asarray(fixed_abs_sz, dtype=np.int64),
            np.asarray(fixed_rank, dtype=np.int64),
            strict=True,
        )
    )
    if len(current_lookup) != len(fixed_keys) or any(
        key not in current_lookup for key in fixed_keys
    ):
        raise RuntimeError("current symmetry-resolved clusters do not match the target")
    current_external_gap_fixed_order = np.asarray(
        [
            current_table["all_cluster_external_gap_meV"][current_lookup[key]]
            for key in fixed_keys
        ],
        dtype=np.float64,
    )
    low = np.asarray(definition["low_cluster_indices"], dtype=np.int64)
    current_tolerance = float(current_table["cluster_tolerance_meV"])
    if np.any(current_external_gap_fixed_order[low] <= current_tolerance):
        raise RuntimeError("a registered low-energy cluster lost its external gap")
    excitation, excitation_derivative = _registered_cluster_values(
        solutions, definition
    )
    projector_receipt = _registered_low_projector_receipt(
        solutions, definition
    )
    (
        raised_states,
        raised_derivatives,
        raised_norms,
        raised_norm_derivatives,
        ground_projector,
        ground_projector_derivative,
    ) = _raised_states_and_derivatives(solutions)
    weights, weight_derivatives = _cluster_weights_and_derivatives(
        solutions,
        definition,
        raised_states,
        raised_derivatives,
    )
    x = np.asarray(x_grid, dtype=np.float64)
    omega = x * float(energy_scale_star_mev)
    profiles, profile_derivatives = _profiles_and_derivatives(
        omega,
        gaussian_fwhm_mev,
        excitation,
        excitation_derivative,
        weights,
        weight_derivatives,
    )
    multiplicity = np.asarray(
        definition["all_cluster_multiplicity"], dtype=np.int64
    )[low]
    low_energy = excitation[low]
    low_energy_derivative = excitation_derivative[:, low]
    trace_values = np.zeros((low.size, 2), dtype=np.float64)
    trace_derivatives = np.zeros((3, low.size, 2), dtype=np.float64)
    trace_order_count = np.minimum(multiplicity, 2).astype(np.int8)
    for cluster_index, (energy, count) in enumerate(
        zip(low_energy, multiplicity, strict=True)
    ):
        for order in range(1, int(trace_order_count[cluster_index]) + 1):
            trace_values[cluster_index, order - 1] = count * energy**order
            trace_derivatives[:, cluster_index, order - 1] = (
                count
                * order
                * energy ** (order - 1)
                * low_energy_derivative[:, cluster_index]
            )
    sum_rule_residual = np.sum(weights, axis=1) - raised_norms
    sum_rule_derivative_residual = (
        np.sum(weight_derivatives, axis=2) - raised_norm_derivatives
    )
    low_weight_sums = np.sum(weights[:, low], axis=1)
    low_weight_sum_derivatives = np.sum(
        weight_derivatives[:, :, low], axis=2
    )
    complement_weight_sums = raised_norms - low_weight_sums
    complement_weight_sum_derivatives = (
        raised_norm_derivatives - low_weight_sum_derivatives
    )
    ground = solutions[0]
    ground_energy = np.asarray(ground.energies[0])
    ground_energy_derivative = np.asarray(
        ground.energy_derivatives[:, 0], dtype=np.float64
    )
    next_energy = min(
        float(solution.energies[0])
        for solution in solutions[1:]
    )
    ground_gap = min(
        float(ground.energies[1] - ground.energies[0]),
        next_energy - float(ground.energies[0]),
    )
    result = {
        "theta_meV": np.asarray(theta_mev, dtype=np.float64),
        "ground_energy_meV": ground_energy,
        "ground_energy_gradient": ground_energy_derivative,
        "ground_projector_Sz0": ground_projector,
        "ground_projector_gradient_Sz0": ground_projector_derivative,
        "ground_external_gap_meV": np.asarray(ground_gap),
        "all_cluster_excitation_energies_meV": excitation,
        "all_cluster_excitation_energy_gradients": excitation_derivative,
        "all_cluster_external_gap_meV": current_external_gap_fixed_order,
        "low_cluster_trace_invariants": trace_values,
        "low_cluster_trace_invariant_gradients": trace_derivatives,
        "low_cluster_trace_order_count": trace_order_count,
        "all_cluster_raising_weights": weights,
        "all_cluster_raising_weight_gradients": weight_derivatives,
        "raised_state_norms": raised_norms,
        "raised_state_norm_gradients": raised_norm_derivatives,
        "weight_sum_rule_residuals": sum_rule_residual,
        "weight_sum_rule_gradient_residuals": sum_rule_derivative_residual,
        "registered_low_cluster_weight_sums": low_weight_sums,
        "registered_low_cluster_weight_sum_gradients": (
            low_weight_sum_derivatives
        ),
        "complement_cluster_weight_sums": complement_weight_sums,
        "complement_cluster_weight_sum_gradients": (
            complement_weight_sum_derivatives
        ),
        "x_grid": x,
        "omega_grid_meV": omega,
        "gaussian_fwhm_meV": np.asarray(gaussian_fwhm_mev),
        "broadened_profiles": profiles,
        "broadened_profile_gradients": profile_derivatives,
    }
    result.update(projector_receipt)
    return result


def build_objective_normalization(
    target: dict[str, np.ndarray],
    definition: dict[str, np.ndarray],
    energy_scale_star_mev: float,
) -> dict[str, np.ndarray]:
    """Freeze dimensionless, family-balanced objective multipliers."""

    order_count = np.asarray(target["low_cluster_trace_order_count"], dtype=np.int64)
    multiplicity = np.asarray(definition["all_cluster_multiplicity"], dtype=np.int64)[
        np.asarray(definition["low_cluster_indices"], dtype=np.int64)
    ]
    energy_cluster: list[int] = []
    energy_order: list[int] = []
    energy_multiplier: list[float] = []
    for cluster_index, count in enumerate(order_count):
        for order in range(1, int(count) + 1):
            energy_cluster.append(cluster_index)
            energy_order.append(order)
            energy_multiplier.append(
                1.0
                / (
                    multiplicity[cluster_index]
                    * energy_scale_star_mev**order
                )
            )
    energy_multiplier_array = np.asarray(energy_multiplier, dtype=np.float64)
    energy_multiplier_array /= np.sqrt(energy_multiplier_array.size)

    low_count = int(np.asarray(definition["low_cluster_indices"]).size)
    raised_norms = np.asarray(target["raised_state_norms"], dtype=np.float64)
    weight_multiplier = np.repeat(
        (1.0 / raised_norms)[:, None], low_count, axis=1
    ) / np.sqrt(4 * low_count)

    x = np.asarray(target["x_grid"], dtype=np.float64)
    dx = float(x[1] - x[0])
    span = float(x[-1] - x[0])
    profile_multiplier = np.repeat(
        (
            np.sqrt(dx / span)
            / (2.0 * raised_norms)
        )[:, None],
        x.size,
        axis=1,
    )
    return {
        "energy_feature_cluster_index": np.asarray(
            energy_cluster, dtype=np.int16
        ),
        "energy_feature_trace_order": np.asarray(energy_order, dtype=np.int8),
        "energy_feature_multiplier": energy_multiplier_array,
        "low_cluster_weight_multiplier": weight_multiplier,
        "profile_multiplier": profile_multiplier,
        "family_weights": np.ones(3, dtype=np.float64),
    }


def normalized_features_and_jacobian(
    result: dict[str, np.ndarray],
    definition: dict[str, np.ndarray],
    normalization: dict[str, np.ndarray],
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Pack the complete registered objective and analytic Jacobian."""

    energy_cluster = np.asarray(
        normalization["energy_feature_cluster_index"], dtype=np.int64
    )
    energy_order = np.asarray(
        normalization["energy_feature_trace_order"], dtype=np.int64
    )
    energy_multiplier = np.asarray(
        normalization["energy_feature_multiplier"], dtype=np.float64
    )
    energy_values = result["low_cluster_trace_invariants"][
        energy_cluster, energy_order - 1
    ]
    energy_jacobian = result["low_cluster_trace_invariant_gradients"][
        :, energy_cluster, energy_order - 1
    ].T
    energy_values = energy_values * energy_multiplier
    energy_jacobian = energy_jacobian * energy_multiplier[:, None]

    low = np.asarray(definition["low_cluster_indices"], dtype=np.int64)
    weight_multiplier = np.asarray(
        normalization["low_cluster_weight_multiplier"], dtype=np.float64
    )
    weight_values = result["all_cluster_raising_weights"][:, low]
    weight_jacobian = result["all_cluster_raising_weight_gradients"][:, :, low]
    weight_values = (weight_values * weight_multiplier).reshape(-1)
    weight_jacobian = (
        weight_jacobian * weight_multiplier[None, :, :]
    ).reshape(3, -1).T

    profile_multiplier = np.asarray(
        normalization["profile_multiplier"], dtype=np.float64
    )
    profile_values = (
        result["broadened_profiles"] * profile_multiplier
    ).reshape(-1)
    profile_jacobian = (
        result["broadened_profile_gradients"]
        * profile_multiplier[None, :, :]
    ).reshape(3, -1).T
    values = np.concatenate((energy_values, weight_values, profile_values))
    jacobian = np.vstack((energy_jacobian, weight_jacobian, profile_jacobian))
    offsets = np.asarray(
        [
            0,
            energy_values.size,
            energy_values.size + weight_values.size,
            values.size,
        ],
        dtype=np.int32,
    )
    return values, jacobian, offsets


def complete_observables_and_jacobian(
    result: dict[str, np.ndarray],
) -> tuple[np.ndarray, np.ndarray, np.ndarray, tuple[str, ...]]:
    """Pack every authoritative inverse value and its analytic Jacobian.

    The absolute ground energy is kept as an explicit receipt, all excitation
    energies use ``K=H-E_g I``, low-energy traces are rotation invariant, and
    the weight block contains all 2220 clusters rather than only the 18 used by
    the inverse objective.
    """

    values: list[np.ndarray] = []
    jacobians: list[np.ndarray] = []
    names = (
        "ground_energy",
        "all_excitation_energies",
        "low_excitation_trace_invariants",
        "all_cluster_raising_weights",
        "raised_state_norms",
        "complete_fixed_grid_profiles",
    )

    values.append(np.ravel(result["ground_energy_meV"]))
    jacobians.append(
        np.asarray(result["ground_energy_gradient"], dtype=np.float64).reshape(
            1, 3
        )
    )
    values.append(np.ravel(result["all_cluster_excitation_energies_meV"]))
    jacobians.append(
        np.asarray(
            result["all_cluster_excitation_energy_gradients"], dtype=np.float64
        ).T
    )
    order_count = np.asarray(
        result["low_cluster_trace_order_count"], dtype=np.int64
    )
    trace_values: list[float] = []
    trace_jacobian: list[np.ndarray] = []
    for cluster_index, count in enumerate(order_count):
        for order_index in range(int(count)):
            trace_values.append(
                float(
                    result["low_cluster_trace_invariants"][
                        cluster_index, order_index
                    ]
                )
            )
            trace_jacobian.append(
                np.asarray(
                    result["low_cluster_trace_invariant_gradients"][
                        :, cluster_index, order_index
                    ],
                    dtype=np.float64,
                )
            )
    values.append(np.asarray(trace_values, dtype=np.float64))
    jacobians.append(np.asarray(trace_jacobian, dtype=np.float64))
    values.append(np.ravel(result["all_cluster_raising_weights"]))
    jacobians.append(
        np.asarray(
            result["all_cluster_raising_weight_gradients"], dtype=np.float64
        ).reshape(3, -1).T
    )
    values.append(np.ravel(result["raised_state_norms"]))
    jacobians.append(
        np.asarray(result["raised_state_norm_gradients"], dtype=np.float64).T
    )
    values.append(np.ravel(result["broadened_profiles"]))
    jacobians.append(
        np.asarray(result["broadened_profile_gradients"], dtype=np.float64)
        .reshape(3, -1)
        .T
    )
    offsets = [0]
    for value in values:
        offsets.append(offsets[-1] + int(value.size))
    return (
        np.concatenate(values),
        np.vstack(jacobians),
        np.asarray(offsets, dtype=np.int32),
        names,
    )


def objective_value_and_gradient(
    result: dict[str, np.ndarray],
    target_features: np.ndarray,
    definition: dict[str, np.ndarray],
    normalization: dict[str, np.ndarray],
) -> tuple[float, np.ndarray, np.ndarray]:
    values, jacobian, offsets = normalized_features_and_jacobian(
        result, definition, normalization
    )
    residual = values - np.asarray(target_features, dtype=np.float64)
    return (
        0.5 * float(np.dot(residual, residual)),
        np.asarray(jacobian.T @ residual, dtype=np.float64),
        offsets,
    )


def projector_weight(vectors: np.ndarray, state: np.ndarray) -> float:
    """Rotation-invariant weight of ``state`` in a supplied subspace basis."""

    basis = np.asarray(vectors, dtype=np.float64)
    value = np.asarray(state, dtype=np.float64)
    if basis.ndim != 2 or value.shape != (basis.shape[0],):
        raise ValueError("subspace basis and state have incompatible shapes")
    gram = basis.T @ basis
    if not np.allclose(gram, np.eye(basis.shape[1]), atol=1e-12, rtol=0.0):
        raise ValueError("subspace basis must be orthonormal")
    return float(np.dot(basis.T @ value, basis.T @ value))


def array_inventory(arrays: dict[str, np.ndarray]) -> dict[str, dict[str, Any]]:
    """Return a JSON-safe dtype/shape inventory for a reference archive."""

    return {
        name: {"dtype": str(np.asarray(value).dtype), "shape": list(np.shape(value))}
        for name, value in sorted(arrays.items())
    }
