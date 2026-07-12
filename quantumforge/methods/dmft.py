from __future__ import annotations

import numpy as np

from quantumforge.methods.base import TeachingMethod
from quantumforge.models import MethodResult, PlotSpec


def physical_bethe_root(a: np.ndarray, hopping: float) -> np.ndarray:
    disc = np.sqrt(a * a - 4.0 * hopping**2)
    g1 = (a - disc) / (2.0 * hopping**2)
    g2 = (a + disc) / (2.0 * hopping**2)
    return np.where(g1.imag < 0, g1, g2)


class DMFTHubbardIMethod(TeachingMethod):
    slug = "dmft_hubbard_i"
    title = "DMFT with the Hubbard-I impurity approximation"
    category = "Strongly correlated electrons"
    laptop_note = "Analytic real-frequency half-filled Bethe-lattice solution; negligible cost."
    default_parameters = {"u": 3.0, "half_bandwidth": 2.0, "eta": 0.05, "energy_min": -6.0, "energy_max": 6.0, "energy_points": 1000}

    def run(self, parameters):
        p = self.merged_parameters(parameters)
        u, bandwidth, eta = float(p["u"]), float(p["half_bandwidth"]), float(p["eta"])
        hopping = bandwidth / 2.0
        omega = np.linspace(float(p["energy_min"]), float(p["energy_max"]), int(p["energy_points"]))
        z = omega + 1j * eta
        sigma = u / 2.0 + (u**2) / (4.0 * z)
        mu = u / 2.0
        a = z + mu - sigma
        green = physical_bethe_root(a, hopping)
        spectral = np.maximum(0.0, -green.imag / np.pi)
        sigma_atomic = sigma - u / 2.0
        center_mask = np.abs(omega) < 0.15
        center_weight = float(np.trapezoid(spectral[center_mask], omega[center_mask])) if np.any(center_mask) else 0.0
        return MethodResult(
            method=self.slug,
            title=self.title,
            summary={"U": u, "half_bandwidth": bandwidth, "low_energy_spectral_weight": center_weight, "insulating_tendency": center_weight < 0.03},
            data={"omega": omega.tolist(), "spectral_function": spectral.tolist(), "self_energy_real": sigma_atomic.real.tolist(), "self_energy_imag": sigma_atomic.imag.tolist()},
            plots=[
                PlotSpec("line", "omega", ["spectral_function"], "Hubbard-I DMFT spectrum", "Frequency", "A(ω)"),
                PlotSpec("line", "omega", ["self_energy_real", "self_energy_imag"], "Atomic self-energy", "Frequency", "Σ(ω) - U/2"),
            ],
            notes=["DMFT maps a lattice problem to a self-consistent quantum impurity problem with a local, frequency-dependent self-energy.", "Hubbard-I uses the atomic-limit impurity self-energy and captures Hubbard bands but not a coherent quasiparticle peak."],
            warnings=["This solver is restricted to a half-filled single-band Bethe lattice and is not a continuous-time quantum Monte Carlo impurity solver."],
        )
