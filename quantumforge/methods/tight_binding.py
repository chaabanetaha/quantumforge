from __future__ import annotations

import numpy as np

from quantumforge.methods.base import TeachingMethod
from quantumforge.models import MethodResult, PlotSpec


class TightBindingSSHMethod(TeachingMethod):
    slug = "tight_binding_ssh"
    title = "Tight-binding SSH chain"
    category = "Condensed matter"
    laptop_note = "Analytic 2x2 Bloch Hamiltonian over a k-grid."
    default_parameters = {"intracell_hopping": 0.7, "intercell_hopping": 1.3, "k_points": 500, "broadening": 0.06, "energy_points": 500}

    def run(self, parameters):
        p = self.merged_parameters(parameters)
        t1, t2 = float(p["intracell_hopping"]), float(p["intercell_hopping"])
        k = np.linspace(-np.pi, np.pi, int(p["k_points"]), endpoint=False)
        q = t1 + t2 * np.exp(-1j * k)
        lower, upper = -np.abs(q), np.abs(q)
        phase = np.unwrap(np.angle(q))
        winding = float((phase[-1] - phase[0]) / (2 * np.pi))
        gap = float(2.0 * abs(abs(t2) - abs(t1)))
        energies = np.concatenate([lower, upper])
        egrid = np.linspace(float(energies.min() - 0.5), float(energies.max() + 0.5), int(p["energy_points"]))
        eta = float(p["broadening"])
        dos = np.mean(np.exp(-0.5 * ((egrid[:, None] - energies[None, :]) / eta) ** 2) / (eta * np.sqrt(2 * np.pi)), axis=1)
        return MethodResult(
            method=self.slug,
            title=self.title,
            summary={"band_gap": gap, "winding_indicator": winding, "topological_phase_expected": abs(t2) > abs(t1)},
            data={"k": k.tolist(), "lower_band": lower.tolist(), "upper_band": upper.tolist(), "energy": egrid.tolist(), "dos": dos.tolist()},
            plots=[
                PlotSpec("line", "k", ["lower_band", "upper_band"], "SSH band structure", "k", "Energy"),
                PlotSpec("line", "energy", ["dos"], "SSH density of states", "Energy", "DOS"),
            ],
            notes=["Tight binding keeps selected localized orbitals and parameterizes hopping between them.", "The SSH model becomes topological when the intercell hopping exceeds the intracell hopping."],
        )
