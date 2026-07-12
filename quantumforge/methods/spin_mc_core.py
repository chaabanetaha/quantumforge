from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

KB_MEV_K = 0.08617333262145


@dataclass(frozen=True, slots=True)
class LatticeSpec:
    name: str
    dimension: int
    colors: int


def _index_grids(shape: tuple[int, ...]) -> tuple[np.ndarray, ...]:
    return tuple(np.indices(shape, sparse=False))


def color_masks(shape: tuple[int, ...], lattice: str) -> list[np.ndarray]:
    grids = _index_grids(shape)
    if lattice in {"square", "cubic"}:
        colors = np.zeros(shape, dtype=np.int8)
        for g in grids:
            colors += g.astype(np.int8)
        colors %= 2
        return [colors == value for value in range(2)]
    if lattice == "simple_hexagonal":
        i, j = grids[0], grids[1]
        plane = (i - j) % 3
        if len(shape) == 2:
            colors = plane
            ncolors = 3
        else:
            k = grids[2]
            colors = plane + 3 * (k % 2)
            ncolors = 6
        return [colors == value for value in range(ncolors)]
    raise ValueError(f"Unsupported lattice: {lattice}")


def scalar_neighbor_field(spins: np.ndarray, lattice: str, j_xy: float, j_z: float) -> np.ndarray:
    if lattice in {"square", "cubic"}:
        field = j_xy * (
            np.roll(spins, 1, axis=0) + np.roll(spins, -1, axis=0)
            + np.roll(spins, 1, axis=1) + np.roll(spins, -1, axis=1)
        )
        if spins.ndim == 3:
            field += j_z * (np.roll(spins, 1, axis=2) + np.roll(spins, -1, axis=2))
        return field
    if lattice == "simple_hexagonal":
        field = j_xy * (
            np.roll(spins, 1, axis=0) + np.roll(spins, -1, axis=0)
            + np.roll(spins, 1, axis=1) + np.roll(spins, -1, axis=1)
            + np.roll(np.roll(spins, 1, axis=0), -1, axis=1)
            + np.roll(np.roll(spins, -1, axis=0), 1, axis=1)
        )
        if spins.ndim == 3:
            field += j_z * (np.roll(spins, 1, axis=2) + np.roll(spins, -1, axis=2))
        return field
    raise ValueError(f"Unsupported lattice: {lattice}")


def vector_neighbor_field(spins: np.ndarray, lattice: str, j_xy: float, j_z: float) -> np.ndarray:
    # Last axis is Cartesian spin component, preceding axes are lattice coordinates.
    if lattice in {"square", "cubic"}:
        field = j_xy * (
            np.roll(spins, 1, axis=0) + np.roll(spins, -1, axis=0)
            + np.roll(spins, 1, axis=1) + np.roll(spins, -1, axis=1)
        )
        if spins.ndim == 4:
            field += j_z * (np.roll(spins, 1, axis=2) + np.roll(spins, -1, axis=2))
        return field
    if lattice == "simple_hexagonal":
        field = j_xy * (
            np.roll(spins, 1, axis=0) + np.roll(spins, -1, axis=0)
            + np.roll(spins, 1, axis=1) + np.roll(spins, -1, axis=1)
            + np.roll(np.roll(spins, 1, axis=0), -1, axis=1)
            + np.roll(np.roll(spins, -1, axis=0), 1, axis=1)
        )
        if spins.ndim == 4:
            field += j_z * (np.roll(spins, 1, axis=2) + np.roll(spins, -1, axis=2))
        return field
    raise ValueError(f"Unsupported lattice: {lattice}")


def ising_energy_per_spin(spins: np.ndarray, lattice: str, j_xy: float, j_z: float, field_mev: float) -> float:
    local = scalar_neighbor_field(spins, lattice, j_xy, j_z)
    return float(-0.5 * np.mean(spins * local) - field_mev * np.mean(spins))


def ising_sweep(
    spins: np.ndarray,
    beta: float,
    masks: list[np.ndarray],
    lattice: str,
    j_xy: float,
    j_z: float,
    field_mev: float,
    rng: np.random.Generator,
) -> float:
    accepted = 0
    attempted = 0
    for mask in masks:
        local = scalar_neighbor_field(spins, lattice, j_xy, j_z) + field_mev
        delta = 2.0 * spins * local
        randoms = rng.random(spins.shape)
        accept = mask & ((delta <= 0.0) | (randoms < np.exp(-beta * np.maximum(delta, 0.0))))
        spins[accept] *= -1
        accepted += int(np.count_nonzero(accept))
        attempted += int(np.count_nonzero(mask))
    return accepted / max(attempted, 1)


def random_unit_vectors(shape: tuple[int, ...], rng: np.random.Generator) -> np.ndarray:
    # Uniform on the sphere: cos(theta) is uniform, phi is uniform.
    u = rng.uniform(-1.0, 1.0, size=shape)
    phi = rng.uniform(0.0, 2.0 * math.pi, size=shape)
    radial = np.sqrt(np.maximum(0.0, 1.0 - u * u))
    return np.stack((radial * np.cos(phi), radial * np.sin(phi), u), axis=-1)


def heisenberg_energy_per_spin(
    spins: np.ndarray,
    lattice: str,
    j_xy: float,
    j_z: float,
    anisotropy_mev: float,
    field_mev: float,
) -> float:
    local = vector_neighbor_field(spins, lattice, j_xy, j_z)
    exchange = -0.5 * np.mean(np.sum(spins * local, axis=-1))
    anisotropy = -anisotropy_mev * np.mean(spins[..., 2] ** 2)
    zeeman = -field_mev * np.mean(spins[..., 2])
    return float(exchange + anisotropy + zeeman)


def heisenberg_sweep(
    spins: np.ndarray,
    beta: float,
    masks: list[np.ndarray],
    lattice: str,
    j_xy: float,
    j_z: float,
    anisotropy_mev: float,
    field_mev: float,
    rng: np.random.Generator,
) -> float:
    accepted = 0
    attempted = 0
    lattice_shape = spins.shape[:-1]
    for mask in masks:
        local = vector_neighbor_field(spins, lattice, j_xy, j_z)
        proposal = random_unit_vectors(lattice_shape, rng)
        delta_exchange = -np.sum((proposal - spins) * local, axis=-1)
        delta_anisotropy = -anisotropy_mev * (proposal[..., 2] ** 2 - spins[..., 2] ** 2)
        delta_zeeman = -field_mev * (proposal[..., 2] - spins[..., 2])
        delta = delta_exchange + delta_anisotropy + delta_zeeman
        randoms = rng.random(lattice_shape)
        accept = mask & ((delta <= 0.0) | (randoms < np.exp(-beta * np.maximum(delta, 0.0))))
        spins[accept] = proposal[accept]
        accepted += int(np.count_nonzero(accept))
        attempted += int(np.count_nonzero(mask))
    return accepted / max(attempted, 1)


def summarize_scalar(samples_e: np.ndarray, samples_m: np.ndarray, temperature_k: float, nspins: int) -> dict[str, float]:
    beta = 1.0 / (KB_MEV_K * temperature_k)
    mabs = np.abs(samples_m)
    e_mean = float(np.mean(samples_e))
    m_mean = float(np.mean(mabs))
    e2 = float(np.mean(samples_e ** 2))
    m2 = float(np.mean(samples_m ** 2))
    m4 = float(np.mean(samples_m ** 4))
    return {
        "energy_meV_spin": e_mean,
        "absolute_magnetization": m_mean,
        "susceptibility_meV_inverse": float(nspins * beta * (m2 - m_mean * m_mean)),
        "heat_capacity_kB_spin": float(nspins * beta * beta * (e2 - e_mean * e_mean)),
        "binder_U4": float(1.0 - m4 / (3.0 * m2 * m2)) if m2 > 1e-15 else float("nan"),
    }


def summarize_vector(samples_e: np.ndarray, samples_vec: np.ndarray, temperature_k: float, nspins: int) -> dict[str, float]:
    beta = 1.0 / (KB_MEV_K * temperature_k)
    mags = np.linalg.norm(samples_vec, axis=1)
    e_mean = float(np.mean(samples_e))
    m_mean = float(np.mean(mags))
    e2 = float(np.mean(samples_e ** 2))
    m2 = float(np.mean(mags ** 2))
    m4 = float(np.mean(mags ** 4))
    mean_vec = np.mean(samples_vec, axis=0)
    # O(3)-normalized Binder cumulant: approaches zero for a Gaussian disordered vector.
    binder = 1.0 - 3.0 * m4 / (5.0 * m2 * m2) if m2 > 1e-15 else float("nan")
    return {
        "energy_meV_spin": e_mean,
        "magnetization_magnitude": m_mean,
        "magnetization_x": float(mean_vec[0]),
        "magnetization_y": float(mean_vec[1]),
        "magnetization_z": float(mean_vec[2]),
        "susceptibility_meV_inverse": float(nspins * beta * (m2 - m_mean * m_mean)),
        "heat_capacity_kB_spin": float(nspins * beta * beta * (e2 - e_mean * e_mean)),
        "binder_U4_O3": float(binder),
    }
