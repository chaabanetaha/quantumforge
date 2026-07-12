from __future__ import annotations

import numpy as np

from quantumforge.methods.base import TeachingMethod
from quantumforge.methods.spin_mc_core import (
    KB_MEV_K,
    color_masks,
    ising_energy_per_spin,
    ising_sweep,
    summarize_scalar,
)
from quantumforge.models import MethodResult, PlotSpec


class MonteCarloIsingNDMethod(TeachingMethod):
    slug = "monte_carlo_ising_nd"
    title = "2D/3D anisotropic Ising Monte Carlo"
    category = "Statistical physics"
    laptop_note = "Vectorized color-decomposed Metropolis updates on square, cubic, or simple-hexagonal lattices."
    default_parameters = {
        "dimension": 3,
        "lattice": "simple_hexagonal",
        "size_xy": 10,
        "size_z": 8,
        "j_xy_meV": 1.0,
        "j_z_meV": 1.0,
        "field_meV": 0.0,
        "t_min_K": 20.0,
        "t_max_K": 180.0,
        "t_points": 17,
        "equilibration_sweeps": 120,
        "measurement_sweeps": 240,
        "sample_every": 2,
        "seed": 17,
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
        field = float(p["field_meV"])
        temperatures = np.linspace(float(p["t_min_K"]), float(p["t_max_K"]), int(p["t_points"]))
        rng = np.random.default_rng(int(p["seed"]))
        spins = np.ones(shape, dtype=np.int8)
        masks = color_masks(shape, lattice)
        rows: list[dict[str, float]] = []
        acceptances: list[float] = []
        for temperature in temperatures:
            beta = 1.0 / (KB_MEV_K * float(temperature))
            for _ in range(int(p["equilibration_sweeps"])):
                ising_sweep(spins, beta, masks, lattice, j_xy, j_z, field, rng)
            es, ms, acc = [], [], []
            for sweep in range(int(p["measurement_sweeps"])):
                acc.append(ising_sweep(spins, beta, masks, lattice, j_xy, j_z, field, rng))
                if sweep % int(p["sample_every"]) == 0:
                    es.append(ising_energy_per_spin(spins, lattice, j_xy, j_z, field))
                    ms.append(float(np.mean(spins)))
            row = summarize_scalar(np.asarray(es), np.asarray(ms), float(temperature), nspins)
            rows.append(row)
            acceptances.append(float(np.mean(acc)))
        susceptibility = [r["susceptibility_meV_inverse"] for r in rows]
        peak = int(np.nanargmax(susceptibility))
        data = {
            "temperature_K": temperatures.tolist(),
            "energy_meV_spin": [r["energy_meV_spin"] for r in rows],
            "absolute_magnetization": [r["absolute_magnetization"] for r in rows],
            "susceptibility_meV_inverse": susceptibility,
            "heat_capacity_kB_spin": [r["heat_capacity_kB_spin"] for r in rows],
            "binder_U4": [r["binder_U4"] for r in rows],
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
                "seed": int(p["seed"]),
            },
            data=data,
            plots=[
                PlotSpec("line", "temperature_K", ["absolute_magnetization"], "Ising magnetization", "Temperature (K)", "|m|"),
                PlotSpec("line", "temperature_K", ["susceptibility_meV_inverse", "heat_capacity_kB_spin"], "Ising response functions", "Temperature (K)", "Response"),
            ],
            notes=[
                "Spins are discrete Cartesian variables s=±1.",
                "The simple-hexagonal lattice uses a six-color decomposition in 3D, preserving valid simultaneous Metropolis updates.",
                "A publication-quality critical temperature requires size scaling, replica statistics, and autocorrelation analysis.",
            ],
        )
