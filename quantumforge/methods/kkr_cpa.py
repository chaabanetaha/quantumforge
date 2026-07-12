from __future__ import annotations

import numpy as np
from scipy.optimize import root

from quantumforge.methods.base import TeachingMethod
from quantumforge.models import MethodResult, PlotSpec


def bethe_green(z: complex, sigma: complex, hopping: float) -> complex:
    value = z - sigma
    discriminant = np.sqrt(value * value - 4.0 * hopping**2)
    g1 = (value - discriminant) / (2.0 * hopping**2)
    g2 = (value + discriminant) / (2.0 * hopping**2)
    return g1 if g1.imag < 0 else g2


def cpa_condition(sigma: complex, z: complex, e_a: float, e_b: float, concentration: float, hopping: float) -> complex:
    g = bethe_green(z, sigma, hopping)
    da, db = e_a - sigma, e_b - sigma
    return concentration * da / (1.0 - da * g) + (1.0 - concentration) * db / (1.0 - db * g)


class KKRCPAMethod(TeachingMethod):
    slug = "kkr_cpa"
    title = "Green-function KKR/CPA alloy model"
    category = "Electronic structure"
    laptop_note = "Scalar single-site CPA over a one-dimensional energy grid; intended for small grids."
    default_parameters = {"epsilon_a": -1.0, "epsilon_b": 1.0, "concentration_a": 0.5, "hopping": 1.0, "eta": 0.05, "energy_min": -4.0, "energy_max": 4.0, "energy_points": 260}

    def run(self, parameters):
        p = self.merged_parameters(parameters)
        e_a, e_b = float(p["epsilon_a"]), float(p["epsilon_b"])
        c, hopping, eta = float(p["concentration_a"]), float(p["hopping"]), float(p["eta"])
        if not 0.0 <= c <= 1.0:
            raise ValueError("concentration_a must be between 0 and 1")
        energy = np.linspace(float(p["energy_min"]), float(p["energy_max"]), int(p["energy_points"]))
        sigmas, dos, residuals, success = [], [], [], []
        guess = c * e_a + (1.0 - c) * e_b - 0.01j
        for e in energy:
            z = complex(e, eta)
            def objective(v):
                val = cpa_condition(complex(v[0], v[1]), z, e_a, e_b, c, hopping)
                return [val.real, val.imag]
            solution = root(objective, [guess.real, guess.imag], method="hybr", options={"maxfev": 150})
            sigma = complex(solution.x[0], solution.x[1])
            if sigma.imag > 0:
                sigma = sigma.conjugate()
            g = bethe_green(z, sigma, hopping)
            residual = abs(cpa_condition(sigma, z, e_a, e_b, c, hopping))
            sigmas.append(sigma)
            dos.append(float(max(0.0, -g.imag / np.pi)))
            residuals.append(float(residual))
            success.append(bool(solution.success or residual < 1e-6))
            guess = sigma
        pure_dos = []
        for e in energy:
            z = complex(e, eta)
            g_a = bethe_green(z, complex(e_a, 0.0), hopping)
            g_b = bethe_green(z, complex(e_b, 0.0), hopping)
            pure_dos.append(float(-((c * g_a + (1.0 - c) * g_b).imag) / np.pi))
        return MethodResult(
            method=self.slug,
            title=self.title,
            summary={"concentration_a": c, "max_cpa_residual": max(residuals), "successful_energy_points": int(sum(success)), "total_energy_points": len(energy)},
            data={"energy": energy.tolist(), "cpa_dos": dos, "unmixed_component_dos": pure_dos, "sigma_real": [s.real for s in sigmas], "sigma_imag": [s.imag for s in sigmas], "cpa_residual": residuals},
            plots=[
                PlotSpec("line", "energy", ["cpa_dos", "unmixed_component_dos"], "Binary-alloy CPA density of states", "Energy", "DOS"),
                PlotSpec("line", "energy", ["sigma_real", "sigma_imag"], "Coherent self-energy", "Energy", "Self-energy"),
            ],
            notes=["KKR formulates electronic structure through scattering matrices and Green functions.", "CPA replaces random substitutional disorder by a self-consistent coherent medium whose average excess scattering vanishes."],
            warnings=["This is a scalar Bethe-lattice single-site CPA model, not a three-dimensional angular-momentum KKR implementation."],
        )
