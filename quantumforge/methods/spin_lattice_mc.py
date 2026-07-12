from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from quantumforge.methods.base import TeachingMethod
from quantumforge.methods.spin_mc_core import KB_MEV_K, color_masks, random_unit_vectors
from quantumforge.models import MethodResult, PlotSpec


def _neighbor_arrays(arr: np.ndarray):
    """Return six in-plane and two axial periodic neighbours."""
    return (
        [
            np.roll(arr, 1, axis=0),
            np.roll(arr, -1, axis=0),
            np.roll(arr, 1, axis=1),
            np.roll(arr, -1, axis=1),
            np.roll(np.roll(arr, 1, axis=0), -1, axis=1),
            np.roll(np.roll(arr, -1, axis=0), 1, axis=1),
        ],
        [np.roll(arr, 1, axis=2), np.roll(arr, -1, axis=2)],
    )


def _pair_exchange(tau_i: np.ndarray, tau_j: np.ndarray, j_hex: float, j_ortho: float, j_mixed: float) -> np.ndarray:
    both_hex = (tau_i > 0) & (tau_j > 0)
    both_ortho = (tau_i < 0) & (tau_j < 0)
    return np.where(both_hex, j_hex, np.where(both_ortho, j_ortho, j_mixed))


def coupled_spin_field(
    spins: np.ndarray,
    tau: np.ndarray,
    jh_xy: float,
    jh_z: float,
    jo_xy: float,
    jo_z: float,
    jm_xy: float,
    jm_z: float,
) -> np.ndarray:
    spin_xy, spin_z = _neighbor_arrays(spins)
    tau_xy, tau_z = _neighbor_arrays(tau)
    field = np.zeros_like(spins)
    for s_j, t_j in zip(spin_xy, tau_xy):
        field += _pair_exchange(tau, t_j, jh_xy, jo_xy, jm_xy)[..., None] * s_j
    for s_j, t_j in zip(spin_z, tau_z):
        field += _pair_exchange(tau, t_j, jh_z, jo_z, jm_z)[..., None] * s_j
    return field


def structural_neighbor_field(tau: np.ndarray, k_xy: float, k_z: float) -> np.ndarray:
    tau_xy, tau_z = _neighbor_arrays(tau)
    field = np.zeros_like(tau, dtype=float)
    for t_j in tau_xy:
        field += k_xy * t_j
    for t_j in tau_z:
        field += k_z * t_j
    return field


def spin_sweep(
    spins: np.ndarray,
    tau: np.ndarray,
    beta: float,
    masks: list[np.ndarray],
    params: dict[str, float],
    rng: np.random.Generator,
    proposal_mode: str = "spherical",
) -> float:
    accepted = attempted = 0
    shape = tau.shape
    for mask in masks:
        field = coupled_spin_field(
            spins,
            tau,
            params["j_hex_xy"], params["j_hex_z"],
            params["j_ortho_xy"], params["j_ortho_z"],
            params["j_mixed_xy"], params["j_mixed_z"],
        )
        if proposal_mode == "spherical":
            proposal = random_unit_vectors(shape, rng)
        elif proposal_mode == "cartesian":
            proposal = rng.normal(size=shape + (3,))
            proposal /= np.linalg.norm(proposal, axis=-1, keepdims=True)
        else:
            raise ValueError("proposal_mode must be spherical or cartesian")
        delta = -np.sum((proposal - spins) * field, axis=-1)
        delta += -params["anisotropy"] * (proposal[..., 2] ** 2 - spins[..., 2] ** 2)
        delta += -params["field"] * (proposal[..., 2] - spins[..., 2])
        r = rng.random(shape)
        accept = mask & ((delta <= 0.0) | (r < np.exp(-beta * np.maximum(delta, 0.0))))
        spins[accept] = proposal[accept]
        accepted += int(np.count_nonzero(accept))
        attempted += int(np.count_nonzero(mask))
    return accepted / max(attempted, 1)


def structural_sweep(
    spins: np.ndarray,
    tau: np.ndarray,
    beta: float,
    masks: list[np.ndarray],
    params: dict[str, float],
    rng: np.random.Generator,
) -> float:
    accepted = attempted = 0
    for mask in masks:
        spin_xy, spin_z = _neighbor_arrays(spins)
        tau_xy, tau_z = _neighbor_arrays(tau)
        delta = np.zeros(tau.shape, dtype=float)
        # Onsite term E_ortho=-delta_ortho, E_hex=0.
        delta += -params["delta_ortho"] * tau
        # Cooperative structural domain energy -K tau_i tau_j.
        delta += 2.0 * tau * structural_neighbor_field(tau, params["k_tau_xy"], params["k_tau_z"])
        # Change in magnetic bond energies when the local structural state flips.
        tau_new = -tau
        for s_j, t_j in zip(spin_xy, tau_xy):
            dot = np.sum(spins * s_j, axis=-1)
            old_j = _pair_exchange(tau, t_j, params["j_hex_xy"], params["j_ortho_xy"], params["j_mixed_xy"])
            new_j = _pair_exchange(tau_new, t_j, params["j_hex_xy"], params["j_ortho_xy"], params["j_mixed_xy"])
            delta += -(new_j - old_j) * dot
        for s_j, t_j in zip(spin_z, tau_z):
            dot = np.sum(spins * s_j, axis=-1)
            old_j = _pair_exchange(tau, t_j, params["j_hex_z"], params["j_ortho_z"], params["j_mixed_z"])
            new_j = _pair_exchange(tau_new, t_j, params["j_hex_z"], params["j_ortho_z"], params["j_mixed_z"])
            delta += -(new_j - old_j) * dot
        r = rng.random(tau.shape)
        accept = mask & ((delta <= 0.0) | (r < np.exp(-beta * np.maximum(delta, 0.0))))
        tau[accept] *= -1
        accepted += int(np.count_nonzero(accept))
        attempted += int(np.count_nonzero(mask))
    return accepted / max(attempted, 1)


def total_energy_per_site(spins: np.ndarray, tau: np.ndarray, params: dict[str, float]) -> float:
    field = coupled_spin_field(
        spins, tau,
        params["j_hex_xy"], params["j_hex_z"],
        params["j_ortho_xy"], params["j_ortho_z"],
        params["j_mixed_xy"], params["j_mixed_z"],
    )
    e_spin = -0.5 * np.mean(np.sum(spins * field, axis=-1))
    e_spin += -params["anisotropy"] * np.mean(spins[..., 2] ** 2)
    e_spin += -params["field"] * np.mean(spins[..., 2])
    struct_field = structural_neighbor_field(tau, params["k_tau_xy"], params["k_tau_z"])
    e_struct = -0.5 * np.mean(tau * struct_field)
    e_struct += -params["delta_ortho"] * np.mean(tau < 0)
    return float(e_spin + e_struct)


def _vector_observables(spins: np.ndarray) -> tuple[float, float]:
    axes = tuple(range(3))
    m = float(np.linalg.norm(np.mean(spins, axis=axes)))
    k = np.indices(spins.shape[:-1])[2]
    stagger = ((-1.0) ** k)[..., None]
    ms = float(np.linalg.norm(np.mean(spins * stagger, axis=axes)))
    return m, ms


@dataclass(slots=True)
class SweepResult:
    temperature: float
    energy: float
    magnetization: float
    staggered: float
    hex_fraction: float
    heat_capacity: float
    spin_susceptibility: float
    structural_susceptibility: float
    spin_acceptance: float
    structure_acceptance: float


class MnAsSpinLatticeMonteCarloMethod(TeachingMethod):
    slug = "mnas_spin_lattice_mc"
    title = "Coupled MnAs spin-structure Monte Carlo"
    category = "Magnetostructural materials"
    laptop_note = "A reduced, auditable Heisenberg-plus-structural-state model designed for laptop-scale MnAs studies."
    default_parameters = {
        "size_xy": 5,
        "size_z": 4,
        "j_hex_xy_meV": 12.087,
        "j_hex_z_meV": 9.695,
        "j_ortho_xy_meV": 8.0,
        "j_ortho_z_meV": -4.0,
        "j_mixed_xy_meV": 5.0,
        "j_mixed_z_meV": 0.0,
        "structural_coupling_xy_meV": 7.0,
        "structural_coupling_z_meV": 5.0,
        "ortho_bias_meV": 14.0,
        "uniaxial_anisotropy_meV": 0.05,
        "field_z_meV": 0.0,
        "t_min_K": 280.0,
        "t_max_K": 350.0,
        "t_points": 15,
        "equilibration_sweeps": 35,
        "measurement_sweeps": 70,
        "sample_every": 2,
        "seed": 41,
        "schedule": "heating",
        "proposal_mode": "spherical",
    }

    def run(self, parameters):
        p = self.merged_parameters(parameters)
        shape = (int(p["size_xy"]), int(p["size_xy"]), int(p["size_z"]))
        nsites = int(np.prod(shape))
        params = {
            "j_hex_xy": float(p["j_hex_xy_meV"]),
            "j_hex_z": float(p["j_hex_z_meV"]),
            "j_ortho_xy": float(p["j_ortho_xy_meV"]),
            "j_ortho_z": float(p["j_ortho_z_meV"]),
            "j_mixed_xy": float(p["j_mixed_xy_meV"]),
            "j_mixed_z": float(p["j_mixed_z_meV"]),
            "k_tau_xy": float(p["structural_coupling_xy_meV"]),
            "k_tau_z": float(p["structural_coupling_z_meV"]),
            "delta_ortho": float(p["ortho_bias_meV"]),
            "anisotropy": float(p["uniaxial_anisotropy_meV"]),
            "field": float(p["field_z_meV"]),
        }
        temperatures = np.linspace(float(p["t_min_K"]), float(p["t_max_K"]), int(p["t_points"]))
        schedule = str(p["schedule"])
        if schedule == "cooling":
            temperatures = temperatures[::-1]
        elif schedule != "heating":
            raise ValueError("schedule must be heating or cooling")
        rng = np.random.default_rng(int(p["seed"]))
        masks = color_masks(shape, "simple_hexagonal")
        if schedule == "heating":
            spins = np.zeros(shape + (3,), dtype=float)
            spins[..., 2] = 1.0
            tau = np.ones(shape, dtype=np.int8)
        else:
            spins = random_unit_vectors(shape, rng)
            tau = -np.ones(shape, dtype=np.int8)
        rows: list[SweepResult] = []
        for temperature in temperatures:
            beta = 1.0 / (KB_MEV_K * float(temperature))
            for _ in range(int(p["equilibration_sweeps"])):
                spin_sweep(spins, tau, beta, masks, params, rng, str(p["proposal_mode"]))
                structural_sweep(spins, tau, beta, masks, params, rng)
            e_samples = []
            m_samples = []
            ms_samples = []
            h_samples = []
            sa = []
            ta = []
            for sweep in range(int(p["measurement_sweeps"])):
                sa.append(spin_sweep(spins, tau, beta, masks, params, rng, str(p["proposal_mode"])))
                ta.append(structural_sweep(spins, tau, beta, masks, params, rng))
                if sweep % int(p["sample_every"]) == 0:
                    e_samples.append(total_energy_per_site(spins, tau, params))
                    m, ms = _vector_observables(spins)
                    m_samples.append(m)
                    ms_samples.append(ms)
                    h_samples.append(float(np.mean(tau > 0)))
            e = np.asarray(e_samples)
            m = np.asarray(m_samples)
            ms = np.asarray(ms_samples)
            hf = np.asarray(h_samples)
            rows.append(SweepResult(
                temperature=float(temperature),
                energy=float(np.mean(e)),
                magnetization=float(np.mean(m)),
                staggered=float(np.mean(ms)),
                hex_fraction=float(np.mean(hf)),
                heat_capacity=float(nsites * beta * beta * np.var(e)),
                spin_susceptibility=float(nsites * beta * (np.mean(m*m)-np.mean(m)**2)),
                structural_susceptibility=float(nsites * beta * (np.mean(hf*hf)-np.mean(hf)**2)),
                spin_acceptance=float(np.mean(sa)),
                structure_acceptance=float(np.mean(ta)),
            ))
        if schedule == "cooling":
            rows = list(reversed(rows))
        t = np.array([r.temperature for r in rows])
        sf = np.array([r.hex_fraction for r in rows])
        crossings = []
        for i in range(len(t) - 1):
            if (sf[i] - 0.5) * (sf[i + 1] - 0.5) <= 0.0:
                if abs(sf[i + 1] - sf[i]) > 1e-12:
                    frac = (0.5 - sf[i]) / (sf[i + 1] - sf[i])
                    crossings.append(float(t[i] + frac * (t[i + 1] - t[i])))
                else:
                    crossings.append(float(0.5 * (t[i] + t[i + 1])))
        phase_crossing = crossings[0] if crossings else float(t[int(np.argmin(np.abs(sf - 0.5)))])
        struct_chi = np.array([r.structural_susceptibility for r in rows])
        idx_peak = int(np.nanargmax(struct_chi))
        data = {
            "temperature_K": t.tolist(),
            "energy_meV_site": [r.energy for r in rows],
            "ferromagnetic_order": [r.magnetization for r in rows],
            "z_staggered_order": [r.staggered for r in rows],
            "hexagonal_fraction": sf.tolist(),
            "orthorhombic_fraction": (1.0-sf).tolist(),
            "heat_capacity_kB_site": [r.heat_capacity for r in rows],
            "spin_susceptibility_meV_inverse": [r.spin_susceptibility for r in rows],
            "structural_susceptibility_meV_inverse": struct_chi.tolist(),
            "spin_acceptance": [r.spin_acceptance for r in rows],
            "structure_acceptance": [r.structure_acceptance for r in rows],
        }
        return MethodResult(
            method=self.slug,
            title=self.title,
            summary={
                "shape": list(shape),
                "sites": nsites,
                "schedule": schedule,
                "phase_fraction_crossing_K": phase_crossing,
                "structural_susceptibility_peak_K": float(t[idx_peak]),
                "seed": int(p["seed"]),
                "proposal_mode": str(p["proposal_mode"]),
                "parameter_status": "reduced hybrid DFT/literature model; not a parameter-free phase-transition prediction",
            },
            data=data,
            plots=[
                PlotSpec("line", "temperature_K", ["ferromagnetic_order", "z_staggered_order"], "Magnetic order", "Temperature (K)", "Order parameter"),
                PlotSpec("line", "temperature_K", ["hexagonal_fraction", "orthorhombic_fraction"], "Structural phase fractions", "Temperature (K)", "Fraction"),
                PlotSpec("line", "temperature_K", ["structural_susceptibility_meV_inverse", "heat_capacity_kB_site"], "Magnetostructural response", "Temperature (K)", "Response"),
            ],
            notes=[
                "The structural variable tau=+1/-1 represents local hexagonal/orthorhombic character.",
                "Continuous spins are proposed uniformly in spherical coordinates and stored as Cartesian vectors.",
                "The model captures a low-temperature exchange-stabilized hexagonal ferromagnet and a high-temperature orthorhombic phase.",
                "The onsite structural bias is calibrated, so the transition temperature is a model benchmark rather than an independent first-principles prediction.",
            ],
        )
