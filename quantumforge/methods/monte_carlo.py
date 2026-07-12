from __future__ import annotations

import numpy as np

from quantumforge.methods.base import TeachingMethod
from quantumforge.models import MethodResult, PlotSpec


def energy_per_spin(spins: np.ndarray) -> float:
    return float(-0.5 * np.mean(spins * (np.roll(spins, 1, 0) + np.roll(spins, -1, 0) + np.roll(spins, 1, 1) + np.roll(spins, -1, 1))))


def checkerboard_sweep(spins: np.ndarray, beta: float, rng: np.random.Generator) -> None:
    rows, cols = np.indices(spins.shape)
    for parity in (0, 1):
        neighbors = np.roll(spins, 1, 0) + np.roll(spins, -1, 0) + np.roll(spins, 1, 1) + np.roll(spins, -1, 1)
        delta_e = 2.0 * spins * neighbors
        mask = ((rows + cols) % 2 == parity)
        accept = (delta_e <= 0.0) | (rng.random(spins.shape) < np.exp(-beta * delta_e))
        spins[mask & accept] *= -1


class MonteCarloIsingMethod(TeachingMethod):
    slug = "monte_carlo_ising"
    title = "2D Ising Monte Carlo"
    category = "Statistical physics"
    laptop_note = "Vectorized checkerboard Metropolis updates; defaults use a 24×24 lattice."
    default_parameters = {"lattice_size": 24, "t_min": 1.4, "t_max": 3.4, "t_points": 18, "equilibration_sweeps": 120, "measurement_sweeps": 220, "seed": 7}

    def run(self, parameters):
        p = self.merged_parameters(parameters)
        lattice_size = int(p["lattice_size"])
        temperatures = np.linspace(float(p["t_min"]), float(p["t_max"]), int(p["t_points"]))
        rng = np.random.default_rng(int(p["seed"]))
        spins = np.ones((lattice_size, lattice_size), dtype=np.int8)
        mags, energies, susceptibilities, heat_capacities = [], [], [], []
        for temp in temperatures:
            beta = 1.0 / temp
            for _ in range(int(p["equilibration_sweeps"])):
                checkerboard_sweep(spins, beta, rng)
            m_samples, e_samples = [], []
            for _ in range(int(p["measurement_sweeps"])):
                checkerboard_sweep(spins, beta, rng)
                m_samples.append(float(np.mean(spins)))
                e_samples.append(energy_per_spin(spins))
            m_arr, e_arr = np.asarray(m_samples), np.asarray(e_samples)
            mags.append(float(np.mean(np.abs(m_arr))))
            energies.append(float(np.mean(e_arr)))
            susceptibilities.append(float(lattice_size * lattice_size * beta * (np.mean(m_arr**2) - np.mean(np.abs(m_arr)) ** 2)))
            heat_capacities.append(float(lattice_size * lattice_size * beta**2 * (np.mean(e_arr**2) - np.mean(e_arr) ** 2)))
        peak_idx = int(np.argmax(susceptibilities))
        return MethodResult(
            method=self.slug,
            title=self.title,
            summary={"estimated_transition_temperature_from_susceptibility_peak": float(temperatures[peak_idx]), "lattice_size": lattice_size, "seed": int(p["seed"])},
            data={"temperature": temperatures.tolist(), "absolute_magnetization": mags, "energy_per_spin": energies, "susceptibility": susceptibilities, "heat_capacity": heat_capacities},
            plots=[
                PlotSpec("line", "temperature", ["absolute_magnetization"], "Monte Carlo magnetization", "Temperature", "|m|"),
                PlotSpec("line", "temperature", ["susceptibility", "heat_capacity"], "Fluctuation observables", "Temperature", "Response"),
            ],
            notes=["Monte Carlo samples configurations with the Boltzmann weight instead of replacing neighbors by an average field.", "Finite lattice size, equilibration, autocorrelation, and random uncertainty must be checked before reporting a critical temperature."],
        )
