from __future__ import annotations

import numpy as np
from scipy.linalg import eigh_tridiagonal

from quantumforge.methods.base import TeachingMethod
from quantumforge.models import MethodResult, PlotSpec


class PseudopotentialMethod(TeachingMethod):
    slug = "pseudopotential"
    title = "Local pseudopotential smoothing"
    category = "Electronic structure"
    laptop_note = "Single tridiagonal eigenproblem for each potential."
    default_parameters = {"z": 1.0, "soft_core_ae": 0.12, "core_radius": 0.75, "grid_points": 1000, "x_extent": 12.0}

    def run(self, parameters):
        p = self.merged_parameters(parameters)
        n = int(p["grid_points"])
        x = np.linspace(-float(p["x_extent"]), float(p["x_extent"]), n)
        dx = x[1] - x[0]
        z, ae_soft, rc = float(p["z"]), float(p["soft_core_ae"]), float(p["core_radius"])
        v_ae = -z / np.sqrt(x**2 + ae_soft**2)
        v_ps = -z / np.sqrt(x**2 + rc**2) * (1.0 - np.exp(-(x / rc) ** 4)) - z / rc * np.exp(-(x / rc) ** 4)
        diag_t = np.full(n, 1.0 / dx**2)
        off_t = np.full(n - 1, -0.5 / dx**2)
        e_ae, psi_ae = eigh_tridiagonal(diag_t + v_ae, off_t, select="i", select_range=(0, 0))
        e_ps, psi_ps = eigh_tridiagonal(diag_t + v_ps, off_t, select="i", select_range=(0, 0))
        psi_ae = psi_ae[:, 0] / np.sqrt(np.trapezoid(psi_ae[:, 0] ** 2, x))
        psi_ps = psi_ps[:, 0] / np.sqrt(np.trapezoid(psi_ps[:, 0] ** 2, x))
        overlap = abs(float(np.trapezoid(psi_ae * psi_ps, x)))
        return MethodResult(
            method=self.slug,
            title=self.title,
            summary={"all_electron_like_energy": float(e_ae[0]), "pseudo_energy": float(e_ps[0]), "wavefunction_overlap": overlap},
            data={"x": x.tolist(), "V_all_electron_like": v_ae.tolist(), "V_pseudo": v_ps.tolist(), "psi_all_electron_like": psi_ae.tolist(), "psi_pseudo": psi_ps.tolist()},
            plots=[
                PlotSpec("line", "x", ["V_all_electron_like", "V_pseudo"], "Core-potential smoothing", "x", "Potential"),
                PlotSpec("line", "x", ["psi_all_electron_like", "psi_pseudo"], "Ground-state wavefunctions", "x", "Wavefunction"),
            ],
            notes=["A pseudopotential removes rapid core oscillations while preserving valence scattering outside a chosen core radius."],
            warnings=["This is a one-dimensional local model and is not a norm-conserving, ultrasoft, or PAW dataset generator."],
        )
