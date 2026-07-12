from __future__ import annotations

import numpy as np

from quantumforge.methods.base import TeachingMethod
from quantumforge.methods.spin_mc_core import (
    KB_MEV_K,
    color_masks,
    heisenberg_energy_per_spin,
    heisenberg_sweep,
    random_unit_vectors,
    summarize_vector,
)
from quantumforge.models import MethodResult, PlotSpec


class MonteCarloHeisenbergSphericalMethod(TeachingMethod):
    slug = "monte_carlo_heisenberg_spherical"
    title = "2D/3D Heisenberg Monte Carlo in spherical spin coordinates"
    category = "Magnetism and statistical physics"
    laptop_note = "Continuous unit-vector spins; proposals are uniform in spherical coordinates and evaluated in a Cartesian lattice frame."
    default_parameters = {
        "dimension": 3,
        "lattice": "simple_hexagonal",
        "size_xy": 8,
        "size_z": 6,
        "j_xy_meV": 1.0,
        "j_z_meV": 1.0,
        "uniaxial_anisotropy_meV": 0.05,
        "field_z_meV": 0.0,
        "t_min_K": 20.0,
        "t_max_K": 180.0,
        "t_points": 17,
        "equilibration_sweeps": 120,
        "measurement_sweeps": 240,
        "sample_every": 2,
        "seed": 23,
        "initial_state": "ferromagnetic",
    }

    def run(self, parameters):
        p = self.merged_parameters(parameters)
        dimension = int(p["dimension"])
        lattice = str(p["lattice"])
        if dimension not in (2, 3):
            raise ValueError("dimension must be 2 or 3")
        if lattice == "cubic" and dimension != 3:
            raise ValueError("cubic lattice requires dimension=3")
        if lattice == "square" and dimension != 2:
            raise ValueError("square lattice requires dimension=2")
        lxy = int(p["size_xy"])
        lz = int(p["size_z"])
        shape = (lxy, lxy) if dimension == 2 else (lxy, lxy, lz)
        nspins = int(np.prod(shape))
        j_xy = float(p["j_xy_meV"])
        j_z = float(p["j_z_meV"]) if dimension == 3 else 0.0
        anisotropy = float(p["uniaxial_anisotropy_meV"])
        field = float(p["field_z_meV"])
        temperatures = np.linspace(float(p["t_min_K"]), float(p["t_max_K"]), int(p["t_points"]))
        rng = np.random.default_rng(int(p["seed"]))
        if str(p["initial_state"]) == "random":
            spins = random_unit_vectors(shape, rng)
        else:
            spins = np.zeros(shape + (3,), dtype=float)
            spins[..., 2] = 1.0
        masks = color_masks(shape, lattice)
        rows: list[dict[str, float]] = []
        acceptances: list[float] = []
        mean_theta: list[float] = []
        mean_phi: list[float] = []
        for temperature in temperatures:
            beta = 1.0 / (KB_MEV_K * float(temperature))
            for _ in range(int(p["equilibration_sweeps"])):
                heisenberg_sweep(spins, beta, masks, lattice, j_xy, j_z, anisotropy, field, rng)
            es, vectors, acc = [], [], []
            for sweep in range(int(p["measurement_sweeps"])):
                acc.append(heisenberg_sweep(spins, beta, masks, lattice, j_xy, j_z, anisotropy, field, rng))
                if sweep % int(p["sample_every"]) == 0:
                    es.append(heisenberg_energy_per_spin(spins, lattice, j_xy, j_z, anisotropy, field))
                    vectors.append(np.mean(spins, axis=tuple(range(dimension))))
            vector_samples = np.asarray(vectors)
            row = summarize_vector(np.asarray(es), vector_samples, float(temperature), nspins)
            rows.append(row)
            acceptances.append(float(np.mean(acc)))
            mvec = np.mean(vector_samples, axis=0)
            norm = float(np.linalg.norm(mvec))
            mean_theta.append(float(np.arccos(np.clip(mvec[2] / norm, -1.0, 1.0))) if norm > 1e-12 else float("nan"))
            mean_phi.append(float(np.arctan2(mvec[1], mvec[0])) if norm > 1e-12 else float("nan"))
        susceptibility = [r["susceptibility_meV_inverse"] for r in rows]
        peak = int(np.nanargmax(susceptibility))
        data = {
            "temperature_K": temperatures.tolist(),
            "energy_meV_spin": [r["energy_meV_spin"] for r in rows],
            "magnetization_magnitude": [r["magnetization_magnitude"] for r in rows],
            "magnetization_x": [r["magnetization_x"] for r in rows],
            "magnetization_y": [r["magnetization_y"] for r in rows],
            "magnetization_z": [r["magnetization_z"] for r in rows],
            "mean_polar_angle_rad": mean_theta,
            "mean_azimuthal_angle_rad": mean_phi,
            "susceptibility_meV_inverse": susceptibility,
            "heat_capacity_kB_spin": [r["heat_capacity_kB_spin"] for r in rows],
            "binder_U4_O3": [r["binder_U4_O3"] for r in rows],
            "acceptance": acceptances,
        }
        return MethodResult(
            method=self.slug,
            title=self.title,
            summary={
                "dimension": dimension,
                "lattice": lattice,
                "shape": list(shape),
                "nspins": nspins,
                "estimated_transition_temperature_K": float(temperatures[peak]),
                "j_xy_meV": j_xy,
                "j_z_meV": j_z,
                "uniaxial_anisotropy_meV": anisotropy,
                "seed": int(p["seed"]),
            },
            data=data,
            plots=[
                PlotSpec("line", "temperature_K", ["magnetization_magnitude", "magnetization_z"], "Heisenberg magnetization", "Temperature (K)", "m"),
                PlotSpec("line", "temperature_K", ["susceptibility_meV_inverse", "heat_capacity_kB_spin"], "Heisenberg response functions", "Temperature (K)", "Response"),
            ],
            notes=[
                "The lattice positions are represented in a 2D or 3D Cartesian frame.",
                "Every spin is a continuous unit vector; proposed orientations use uniform spherical sampling with cos(theta) and phi.",
                "Finite-temperature MnAs requires exchange parameters from DFT and ultimately spin-lattice coupling near its first-order transition.",
            ],
        )
