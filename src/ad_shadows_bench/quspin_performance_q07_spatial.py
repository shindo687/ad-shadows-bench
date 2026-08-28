"""Candidate-independent spatial-control reference for ADBC-QUSPIN-07.

The reproduced Q07 paper workflow is a periodic, one-particle SSH chain.  This
module keeps its complete finite-temperature unequal-time density-correlation
consumer and replaces the two global hopping parameters by either sixteen
smooth periodic bond modes or one real control per bond.  The extension is a
benchmark consumer, not a result reported by the source paper.

The strong non-AD derivative is an exact spectral matrix-function sensitivity.
For a Hermitian Hamiltonian ``H = V diag(e) V^H``, the Frechet derivative of
``f(H)`` in direction ``D`` is formed from the first divided differences of
``f`` and ``V^H D V``.  This supplies every spatial derivative without using
an AD package.  Finite differences are only independent construction checks;
this module does not time either method or make a performance claim.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
from scipy.special import expit

from .quspin_workflow_07_independent import build_site_hamiltonian


Array = np.ndarray


class Q07SpatialDefinitionError(ValueError):
    """Raised when a Q07 spatial-control definition is invalid."""


@dataclass(frozen=True)
class Q07SpatialCurveResult:
    """Complete curve and all spatial derivatives for one parameterization."""

    site_count: int
    control_count: int
    parameterization: str
    times: Array
    coefficients: Array
    bond_basis: Array
    bond_hoppings: Array
    hamiltonian: Array
    energies: Array
    occupations: Array
    complex_correlation_curve: Array
    correlation_curve: Array
    complex_curve_jacobian: Array
    curve_jacobian: Array
    diagnostics: dict[str, float]
    operation_counts: dict[str, int]


@dataclass(frozen=True)
class Q07SpatialLossResult:
    """Uniform full-curve inverse objective and its complete gradient."""

    objective: float
    gradient: Array
    target_curve: Array
    normalized_weights: Array
    curve_result: Q07SpatialCurveResult


@dataclass(frozen=True)
class Q07SpatialStrongLossResult:
    """Full-curve objective and matrix-function adjoint gradient.

    Unlike :class:`Q07SpatialLossResult`, this result does not construct the
    ``time_count x control_count`` curve Jacobian.  It first accumulates one
    loss sensitivity matrix in the Hamiltonian eigenbasis and only then
    contracts that matrix with every bond direction.  This is the strong
    non-AD method intended for a future fair value-and-gradient comparison.
    """

    objective: float
    gradient: Array
    target_curve: Array
    normalized_weights: Array
    times: Array
    coefficients: Array
    correlation_curve: Array
    energies: Array
    occupations: Array
    parameterization: str
    diagnostics: dict[str, float]
    operation_counts: dict[str, int]


def _even_length(value: Any) -> int:
    if isinstance(value, (bool, np.bool_)) or not isinstance(
        value, (int, np.integer)
    ):
        raise Q07SpatialDefinitionError("site_count must be an even integer")
    length = int(value)
    if length < 4 or length % 2:
        raise Q07SpatialDefinitionError(
            "site_count must be an even integer of at least four"
        )
    return length


def _control_count(value: Any, *, site_count: int) -> int:
    if isinstance(value, (bool, np.bool_)) or not isinstance(
        value, (int, np.integer)
    ):
        raise Q07SpatialDefinitionError("control_count must be an integer")
    count = int(value)
    if count <= 0 or count > site_count:
        raise Q07SpatialDefinitionError(
            "control_count must lie between one and site_count"
        )
    return count


def _finite_real_scalar(value: Any, *, name: str) -> float:
    raw = np.asarray(value)
    if raw.ndim != 0 or raw.dtype.kind == "b":
        raise Q07SpatialDefinitionError(f"{name} must be a finite real scalar")
    if np.iscomplexobj(raw) and float(np.imag(raw)) != 0.0:
        raise Q07SpatialDefinitionError(f"{name} must be a finite real scalar")
    try:
        result = float(np.real(raw))
    except (TypeError, ValueError, OverflowError) as error:
        raise Q07SpatialDefinitionError(
            f"{name} must be a finite real scalar"
        ) from error
    if not np.isfinite(result):
        raise Q07SpatialDefinitionError(f"{name} must be a finite real scalar")
    return result


def _finite_real_vector(value: Any, *, name: str, size: int) -> Array:
    raw = np.asarray(value)
    if raw.ndim != 1 or raw.size != size or raw.dtype.kind == "b":
        raise Q07SpatialDefinitionError(
            f"{name} must contain exactly {size} finite real values"
        )
    if np.iscomplexobj(raw) and np.any(np.imag(raw) != 0.0):
        raise Q07SpatialDefinitionError(f"{name} must be real")
    try:
        result = np.asarray(raw, dtype=np.float64)
    except (TypeError, ValueError, OverflowError) as error:
        raise Q07SpatialDefinitionError(f"{name} must be numeric") from error
    if not np.all(np.isfinite(result)):
        raise Q07SpatialDefinitionError(f"{name} must be finite")
    return np.array(result, dtype=np.float64, copy=True, order="C")


def _time_grid(value: Any) -> Array:
    raw = np.asarray(value)
    if raw.ndim != 1 or raw.size < 2 or raw.dtype.kind == "b":
        raise Q07SpatialDefinitionError(
            "times must be a real one-dimensional grid with at least two points"
        )
    if np.iscomplexobj(raw) and np.any(np.imag(raw) != 0.0):
        raise Q07SpatialDefinitionError("times must be real")
    try:
        times = np.asarray(raw, dtype=np.float64)
    except (TypeError, ValueError, OverflowError) as error:
        raise Q07SpatialDefinitionError("times must be numeric") from error
    if not np.all(np.isfinite(times)) or np.any(np.diff(times) <= 0.0):
        raise Q07SpatialDefinitionError(
            "times must be finite and strictly increasing"
        )
    return np.array(times, dtype=np.float64, copy=True, order="C")


def periodic_bond_control_basis(site_count: int, control_count: int) -> Array:
    """Return the frozen spatial bond basis in deterministic row order.

    The complete ``P=L`` parameterization is the ascending bondwise identity.
    For ``P<L``, rows are the first real orthonormal periodic Fourier modes:
    constant, cosine/sine pairs with increasing wave number, and finally the
    Nyquist mode when required.  This makes the 16-coordinate model smooth in
    space while keeping the 100-coordinate model directly interpretable.
    """

    length = _even_length(site_count)
    count = _control_count(control_count, site_count=length)
    if count == length:
        return np.eye(length, dtype=np.float64)

    bonds = np.arange(length, dtype=np.float64)
    rows: list[Array] = [np.full(length, 1.0 / np.sqrt(length))]
    for harmonic in range(1, length // 2):
        phase = 2.0 * np.pi * harmonic * bonds / length
        rows.append(np.sqrt(2.0 / length) * np.cos(phase))
        rows.append(np.sqrt(2.0 / length) * np.sin(phase))
    rows.append(((-1.0) ** bonds) / np.sqrt(length))
    basis = np.asarray(rows[:count], dtype=np.float64)
    defect = basis @ basis.T - np.eye(count)
    if float(np.max(np.abs(defect))) > 2.0e-13:
        raise RuntimeError("frozen periodic bond basis is not orthonormal")
    return np.array(basis, dtype=np.float64, copy=True, order="C")


def spatial_hamiltonian_directions(bond_basis: Any) -> Array:
    """Map bond-amplitude basis rows to real symmetric matrix directions."""

    raw = np.asarray(bond_basis)
    if raw.ndim != 2 or raw.shape[0] == 0 or raw.shape[1] < 4:
        raise Q07SpatialDefinitionError(
            "bond_basis must have shape (control_count, site_count)"
        )
    if raw.dtype.kind == "b" or np.iscomplexobj(raw):
        raise Q07SpatialDefinitionError("bond_basis must be real")
    basis = np.asarray(raw, dtype=np.float64)
    if not np.all(np.isfinite(basis)):
        raise Q07SpatialDefinitionError("bond_basis must be finite")
    count, length = basis.shape
    directions = np.zeros((count, length, length), dtype=np.float64)
    for bond in range(length):
        neighbour = (bond + 1) % length
        directions[:, bond, neighbour] -= basis[:, bond]
        directions[:, neighbour, bond] -= basis[:, bond]
    return directions


def q07_spatial_target_coefficients(control_count: int) -> Array:
    """Return the preregistered synthetic target coefficients."""

    count = _control_count(control_count, site_count=max(100, int(control_count)))
    index = np.arange(1, count + 1, dtype=np.float64)
    if count == 16:
        values = 0.008 * np.cos(index * np.sqrt(2.0))
        values += 0.003 * np.sin(index * np.sqrt(3.0))
    elif count == 100:
        values = 0.006 * np.cos(index * np.sqrt(2.0))
        values += 0.002 * np.sin(index * np.sqrt(5.0))
    else:
        # This deterministic bounded formula supports construction fixtures;
        # only P=16 and P=100 are registered scientific parameterizations.
        values = 0.006 * np.cos(index * np.sqrt(2.0))
        values += 0.002 * np.sin(index * np.sqrt(5.0))
    return np.asarray(values, dtype=np.float64)


def _first_divided_differences(
    energies: Array,
    values: Array,
    derivatives: Array,
) -> Array:
    """Vectorized first divided differences for one or more functions."""

    energy = np.asarray(energies, dtype=np.float64)
    function = np.asarray(values, dtype=np.complex128)
    derivative = np.asarray(derivatives, dtype=np.complex128)
    if function.ndim == 1:
        function = function[None, :]
        derivative = derivative[None, :]
    if (
        energy.ndim != 1
        or function.ndim != 2
        or function.shape != derivative.shape
        or function.shape[1] != energy.size
    ):
        raise Q07SpatialDefinitionError(
            "matrix-function arrays have inconsistent shapes"
        )
    delta = energy[:, None] - energy[None, :]
    scale = max(1.0, float(np.max(np.abs(energy))))
    repeated = np.abs(delta) <= 128.0 * np.finfo(np.float64).eps * scale
    result = np.empty(
        (function.shape[0], energy.size, energy.size), dtype=np.complex128
    )
    for index in range(function.shape[0]):
        numerator = function[index, :, None] - function[index, None, :]
        current = result[index]
        np.divide(numerator, delta, out=current, where=~repeated)
        derivative_average = 0.5 * (
            derivative[index, :, None] + derivative[index, None, :]
        )
        current[repeated] = derivative_average[repeated]
    return result


def spatial_curve_and_jacobian(
    site_count: int,
    times: Any,
    coefficients: Any,
    *,
    mean_hopping: Any = 1.0,
    dimerisation: Any = 0.1,
    staggered_potential: Any = 0.5,
    inverse_temperature: Any = 100.0,
    chunk_size: int = 16,
) -> Q07SpatialCurveResult:
    """Evaluate the complete Q07 curve and every spatial derivative."""

    length = _even_length(site_count)
    raw_coefficients = np.asarray(coefficients)
    if raw_coefficients.ndim != 1:
        raise Q07SpatialDefinitionError("coefficients must be one-dimensional")
    count = _control_count(raw_coefficients.size, site_count=length)
    point = _finite_real_vector(
        raw_coefficients, name="coefficients", size=count
    )
    grid = _time_grid(times)
    hopping = _finite_real_scalar(mean_hopping, name="mean_hopping")
    dimer = _finite_real_scalar(dimerisation, name="dimerisation")
    staggered = _finite_real_scalar(
        staggered_potential, name="staggered_potential"
    )
    beta = _finite_real_scalar(inverse_temperature, name="inverse_temperature")
    if beta <= 0.0:
        raise Q07SpatialDefinitionError(
            "inverse_temperature must be strictly positive"
        )
    chunk = _control_count(chunk_size, site_count=max(length, int(chunk_size)))

    basis = periodic_bond_control_basis(length, count)
    directions = spatial_hamiltonian_directions(basis)
    base = build_site_hamiltonian(length, hopping, dimer, staggered)
    hamiltonian = base + np.tensordot(point, directions, axes=(0, 0))
    if not np.all(np.isfinite(hamiltonian)):
        raise Q07SpatialDefinitionError("Hamiltonian became non-finite")
    hermiticity_error = float(np.max(np.abs(hamiltonian - hamiltonian.T)))
    if hermiticity_error > 2.0e-13:
        raise RuntimeError("spatial Hamiltonian lost Hermiticity")

    energies, vectors = np.linalg.eigh(hamiltonian)
    residual = hamiltonian @ vectors - vectors * energies[None, :]
    orthogonality = vectors.conj().T @ vectors - np.eye(length)
    directions_eigenbasis = np.einsum(
        "ai,pab,bj->pij",
        vectors.conj(),
        directions,
        vectors,
        optimize=True,
    )

    occupations = expit(-beta * energies)
    occupation_derivative = -beta * occupations * (1.0 - occupations)
    origin = vectors[0, :]
    remote = vectors[length // 2, :]
    phase_plus = np.exp(1.0j * np.multiply.outer(grid, energies))
    phase_minus = phase_plus.conj()
    first = np.sum(
        origin[None, :]
        * (occupations[None, :] * phase_plus)
        * remote.conj()[None, :],
        axis=1,
    )
    second = np.sum(
        remote[None, :] * phase_minus * origin.conj()[None, :], axis=1
    )
    curve = first * second
    jacobian = np.empty((grid.size, count), dtype=np.complex128)

    for start in range(0, grid.size, chunk):
        stop = min(grid.size, start + chunk)
        local_times = grid[start:stop]
        plus = phase_plus[start:stop]
        minus = phase_minus[start:stop]
        g_values = occupations[None, :] * plus
        g_derivatives = plus * (
            occupation_derivative[None, :]
            + 1.0j * local_times[:, None] * occupations[None, :]
        )
        h_values = minus
        h_derivatives = -1.0j * local_times[:, None] * minus
        g_divided = _first_divided_differences(
            energies, g_values, g_derivatives
        )
        h_divided = _first_divided_differences(
            energies, h_values, h_derivatives
        )
        first_kernel = (
            origin[None, :, None]
            * g_divided
            * remote.conj()[None, None, :]
        )
        second_kernel = (
            remote[None, :, None]
            * h_divided
            * origin.conj()[None, None, :]
        )
        first_derivative = np.einsum(
            "tij,pij->tp", first_kernel, directions_eigenbasis, optimize=True
        )
        second_derivative = np.einsum(
            "tij,pij->tp", second_kernel, directions_eigenbasis, optimize=True
        )
        jacobian[start:stop] = (
            first_derivative * second[start:stop, None]
            + first[start:stop, None] * second_derivative
        )

    if not np.all(np.isfinite(curve)) or not np.all(np.isfinite(jacobian)):
        raise RuntimeError("Q07 spatial curve or Jacobian became non-finite")
    base_bond_hoppings = hopping + dimer * ((-1.0) ** np.arange(length))
    bond_hoppings = base_bond_hoppings + point @ basis
    return Q07SpatialCurveResult(
        site_count=length,
        control_count=count,
        parameterization=(
            "bondwise_identity" if count == length else "smooth_real_Fourier"
        ),
        times=grid,
        coefficients=point,
        bond_basis=basis,
        bond_hoppings=np.asarray(bond_hoppings, dtype=np.float64),
        hamiltonian=np.asarray(hamiltonian, dtype=np.float64),
        energies=np.asarray(energies, dtype=np.float64),
        occupations=np.asarray(occupations, dtype=np.float64),
        complex_correlation_curve=np.asarray(curve, dtype=np.complex128),
        correlation_curve=np.asarray(curve.real, dtype=np.float64),
        complex_curve_jacobian=np.asarray(jacobian, dtype=np.complex128),
        curve_jacobian=np.asarray(jacobian.real, dtype=np.float64),
        diagnostics={
            "hamiltonian_hermiticity_max_abs": hermiticity_error,
            "eigensystem_residual_max_abs": float(np.max(np.abs(residual))),
            "eigenvector_orthogonality_max_abs": float(
                np.max(np.abs(orthogonality))
            ),
            "bond_basis_orthonormality_max_abs": float(
                np.max(np.abs(basis @ basis.T - np.eye(count)))
            ),
        },
        operation_counts={
            "site_count": length,
            "time_point_count": int(grid.size),
            "control_count": count,
            "dense_eigendecomposition_count": 1,
            "hamiltonian_direction_count": count,
            "matrix_function_divided_difference_time_count": 2 * int(grid.size),
            "complete_curve_jacobian_coordinate_count": count,
            "finite_difference_evaluation_count": 0,
        },
    )


def spatial_curve_value(
    site_count: int,
    times: Any,
    coefficients: Any,
    **parameters: Any,
) -> Array:
    """Value-only reference used by independent finite-difference checks."""

    length = _even_length(site_count)
    raw_coefficients = np.asarray(coefficients)
    if raw_coefficients.ndim != 1:
        raise Q07SpatialDefinitionError("coefficients must be one-dimensional")
    count = _control_count(raw_coefficients.size, site_count=length)
    point = _finite_real_vector(
        raw_coefficients, name="coefficients", size=count
    )
    grid = _time_grid(times)
    hopping = _finite_real_scalar(
        parameters.pop("mean_hopping", 1.0), name="mean_hopping"
    )
    dimer = _finite_real_scalar(
        parameters.pop("dimerisation", 0.1), name="dimerisation"
    )
    staggered = _finite_real_scalar(
        parameters.pop("staggered_potential", 0.5),
        name="staggered_potential",
    )
    beta = _finite_real_scalar(
        parameters.pop("inverse_temperature", 100.0),
        name="inverse_temperature",
    )
    if parameters:
        raise TypeError("unexpected spatial_curve_value keyword")
    if beta <= 0.0:
        raise Q07SpatialDefinitionError(
            "inverse_temperature must be strictly positive"
        )
    basis = periodic_bond_control_basis(length, count)
    directions = spatial_hamiltonian_directions(basis)
    hamiltonian = build_site_hamiltonian(
        length, hopping, dimer, staggered
    ) + np.tensordot(point, directions, axes=(0, 0))
    energies, vectors = np.linalg.eigh(hamiltonian)
    occupations = expit(-beta * energies)
    origin = vectors[0, :]
    remote = vectors[length // 2, :]
    phase_plus = np.exp(1.0j * np.multiply.outer(grid, energies))
    first = np.sum(
        origin[None, :]
        * occupations[None, :]
        * phase_plus
        * remote.conj()[None, :],
        axis=1,
    )
    second = np.sum(
        remote[None, :]
        * phase_plus.conj()
        * origin.conj()[None, :],
        axis=1,
    )
    curve = np.asarray(first * second, dtype=np.complex128)
    if not np.all(np.isfinite(curve)):
        raise RuntimeError("Q07 spatial curve became non-finite")
    return curve


def spatial_loss_and_gradient(
    site_count: int,
    times: Any,
    coefficients: Any,
    target_curve: Any,
    *,
    weights: Any | None = None,
    **parameters: Any,
) -> Q07SpatialLossResult:
    """Return the complete real-curve loss and analytic spatial gradient."""

    result = spatial_curve_and_jacobian(
        site_count, times, coefficients, **parameters
    )
    target = _finite_real_vector(
        target_curve,
        name="target_curve",
        size=result.times.size,
    )
    if weights is None:
        normalized = np.full(
            result.times.size, 1.0 / result.times.size, dtype=np.float64
        )
    else:
        normalized = _finite_real_vector(
            weights, name="weights", size=result.times.size
        )
        if np.any(normalized < 0.0) or not np.any(normalized > 0.0):
            raise Q07SpatialDefinitionError(
                "weights must be non-negative and not all zero"
            )
        normalized /= float(np.sum(normalized))
    residual = result.correlation_curve - target
    objective = 0.5 * float(np.dot(normalized, residual**2))
    gradient = result.curve_jacobian.T @ (normalized * residual)
    return Q07SpatialLossResult(
        objective=objective,
        gradient=np.asarray(gradient, dtype=np.float64),
        target_curve=target,
        normalized_weights=normalized,
        curve_result=result,
    )


def spatial_strong_loss_and_gradient(
    site_count: int,
    times: Any,
    coefficients: Any,
    target_curve: Any,
    *,
    weights: Any | None = None,
    mean_hopping: Any = 1.0,
    dimerisation: Any = 0.1,
    staggered_potential: Any = 0.5,
    inverse_temperature: Any = 100.0,
    chunk_size: int = 16,
) -> Q07SpatialStrongLossResult:
    """Evaluate the fair matrix-function loss gradient without a curve Jacobian.

    The method accumulates the scalar loss cotangent over all time points into
    one spectral sensitivity matrix.  Contracting that matrix with the fixed
    Hamiltonian directions gives all parameter coordinates.  Its leading
    matrix-function work is independent of the number of controls; the final
    direction contractions scale linearly with that number.
    """

    length = _even_length(site_count)
    raw_coefficients = np.asarray(coefficients)
    if raw_coefficients.ndim != 1:
        raise Q07SpatialDefinitionError("coefficients must be one-dimensional")
    count = _control_count(raw_coefficients.size, site_count=length)
    point = _finite_real_vector(
        raw_coefficients, name="coefficients", size=count
    )
    grid = _time_grid(times)
    hopping = _finite_real_scalar(mean_hopping, name="mean_hopping")
    dimer = _finite_real_scalar(dimerisation, name="dimerisation")
    staggered = _finite_real_scalar(
        staggered_potential, name="staggered_potential"
    )
    beta = _finite_real_scalar(inverse_temperature, name="inverse_temperature")
    if beta <= 0.0:
        raise Q07SpatialDefinitionError(
            "inverse_temperature must be strictly positive"
        )
    chunk = _control_count(chunk_size, site_count=max(length, int(chunk_size)))
    target = _finite_real_vector(
        target_curve, name="target_curve", size=grid.size
    )
    if weights is None:
        normalized = np.full(grid.size, 1.0 / grid.size, dtype=np.float64)
    else:
        normalized = _finite_real_vector(weights, name="weights", size=grid.size)
        if np.any(normalized < 0.0) or not np.any(normalized > 0.0):
            raise Q07SpatialDefinitionError(
                "weights must be non-negative and not all zero"
            )
        normalized /= float(np.sum(normalized))

    basis = periodic_bond_control_basis(length, count)
    directions = spatial_hamiltonian_directions(basis)
    base = build_site_hamiltonian(length, hopping, dimer, staggered)
    hamiltonian = base + np.tensordot(point, directions, axes=(0, 0))
    hermiticity_error = float(np.max(np.abs(hamiltonian - hamiltonian.T)))
    if not np.all(np.isfinite(hamiltonian)) or hermiticity_error > 2.0e-13:
        raise Q07SpatialDefinitionError(
            "spatial Hamiltonian must remain finite and Hermitian"
        )
    energies, vectors = np.linalg.eigh(hamiltonian)
    residual_matrix = hamiltonian @ vectors - vectors * energies[None, :]
    orthogonality = vectors.conj().T @ vectors - np.eye(length)
    directions_eigenbasis = np.einsum(
        "ai,pab,bj->pij",
        vectors.conj(),
        directions,
        vectors,
        optimize=True,
    )
    occupations = expit(-beta * energies)
    occupation_derivative = -beta * occupations * (1.0 - occupations)
    origin = vectors[0, :]
    remote = vectors[length // 2, :]
    phase_plus = np.exp(1.0j * np.multiply.outer(grid, energies))
    phase_minus = phase_plus.conj()
    first = np.sum(
        origin[None, :]
        * occupations[None, :]
        * phase_plus
        * remote.conj()[None, :],
        axis=1,
    )
    second = np.sum(
        remote[None, :] * phase_minus * origin.conj()[None, :], axis=1
    )
    complex_curve = first * second
    real_curve = np.asarray(complex_curve.real, dtype=np.float64)
    residual = real_curve - target
    objective = 0.5 * float(np.dot(normalized, residual**2))
    scalar_cotangent = normalized * residual
    eigenbasis_sensitivity = np.zeros(
        (length, length), dtype=np.complex128
    )

    for start in range(0, grid.size, chunk):
        stop = min(grid.size, start + chunk)
        local_times = grid[start:stop]
        plus = phase_plus[start:stop]
        minus = phase_minus[start:stop]
        g_values = occupations[None, :] * plus
        g_derivatives = plus * (
            occupation_derivative[None, :]
            + 1.0j * local_times[:, None] * occupations[None, :]
        )
        h_derivatives = -1.0j * local_times[:, None] * minus
        g_divided = _first_divided_differences(
            energies, g_values, g_derivatives
        )
        h_divided = _first_divided_differences(
            energies, minus, h_derivatives
        )
        first_kernel = (
            origin[None, :, None]
            * g_divided
            * remote.conj()[None, None, :]
        )
        second_kernel = (
            remote[None, :, None]
            * h_divided
            * origin.conj()[None, None, :]
        )
        curve_kernel = (
            first_kernel * second[start:stop, None, None]
            + second_kernel * first[start:stop, None, None]
        )
        eigenbasis_sensitivity += np.einsum(
            "t,tij->ij",
            scalar_cotangent[start:stop],
            curve_kernel,
            optimize=True,
        )

    gradient = np.real(
        np.einsum(
            "ij,pij->p",
            eigenbasis_sensitivity,
            directions_eigenbasis,
            optimize=True,
        )
    )
    if not np.all(np.isfinite(gradient)):
        raise RuntimeError("Q07 strong spatial gradient became non-finite")
    return Q07SpatialStrongLossResult(
        objective=objective,
        gradient=np.asarray(gradient, dtype=np.float64),
        target_curve=target,
        normalized_weights=normalized,
        times=grid,
        coefficients=point,
        correlation_curve=real_curve,
        energies=np.asarray(energies, dtype=np.float64),
        occupations=np.asarray(occupations, dtype=np.float64),
        parameterization=(
            "bondwise_identity" if count == length else "smooth_real_Fourier"
        ),
        diagnostics={
            "hamiltonian_hermiticity_max_abs": hermiticity_error,
            "eigensystem_residual_max_abs": float(
                np.max(np.abs(residual_matrix))
            ),
            "eigenvector_orthogonality_max_abs": float(
                np.max(np.abs(orthogonality))
            ),
            "bond_basis_orthonormality_max_abs": float(
                np.max(np.abs(basis @ basis.T - np.eye(count)))
            ),
        },
        operation_counts={
            "site_count": length,
            "time_point_count": int(grid.size),
            "control_count": count,
            "dense_eigendecomposition_count": 1,
            "matrix_function_divided_difference_time_count": 2 * int(grid.size),
            "loss_sensitivity_matrix_count": 1,
            "final_hamiltonian_direction_contraction_count": count,
            "complete_curve_jacobian_constructed": 0,
            "finite_difference_evaluation_count": 0,
        },
    )


__all__ = [
    "Q07SpatialCurveResult",
    "Q07SpatialDefinitionError",
    "Q07SpatialLossResult",
    "Q07SpatialStrongLossResult",
    "periodic_bond_control_basis",
    "q07_spatial_target_coefficients",
    "spatial_curve_and_jacobian",
    "spatial_curve_value",
    "spatial_hamiltonian_directions",
    "spatial_loss_and_gradient",
    "spatial_strong_loss_and_gradient",
]
