from __future__ import annotations

import numpy as np
from scipy.linalg import eigh_tridiagonal

from quantumforge.methods.base import TeachingMethod
from quantumforge.models import MethodResult, PlotSpec


class BornOppenheimerMethod(TeachingMethod):
    slug = "born_oppenheimer"
    title = "Born–Oppenheimer potential-energy surface"
    category = "Quantum mechanics"
    laptop_note = "A one-electron 1D softened-Coulomb molecule; normally completes in a few seconds."
    default_parameters = {
        "r_min": 0.7,
        "r_max": 6.0,
        "r_points": 36,
        "grid_points": 320,
        "x_extent": 14.0,
        "softening": 0.7,
    }

    def run(self, parameters):
        p = self.merged_parameters(parameters)
        rs = np.linspace(float(p["r_min"]), float(p["r_max"]), int(p["r_points"]))
        n = int(p["grid_points"])
        x = np.linspace(-float(p["x_extent"]), float(p["x_extent"]), n)
        dx = x[1] - x[0]
        kinetic_diag = np.full(n, 1.0 / dx**2)
        kinetic_off = np.full(n - 1, -0.5 / dx**2)
        electronic, total = [], []
        a = float(p["softening"])
        for r in rs:
            potential = -1.0 / np.sqrt((x - r / 2) ** 2 + a**2) - 1.0 / np.sqrt((x + r / 2) ** 2 + a**2)
            eig = eigh_tridiagonal(kinetic_diag + potential, kinetic_off, select="i", select_range=(0, 0), check_finite=False)[0][0]
            electronic.append(float(eig))
            total.append(float(eig + 1.0 / r))
        idx = int(np.argmin(total))
        return MethodResult(
            method=self.slug,
            title=self.title,
            summary={
                "equilibrium_distance_bohr": float(rs[idx]),
                "minimum_total_energy_hartree": float(total[idx]),
                "model": "1D one-electron softened-Coulomb diatomic",
            },
            data={"R_bohr": rs.tolist(), "electronic_energy_Ha": electronic, "total_energy_Ha": total},
            plots=[PlotSpec("line", "R_bohr", ["electronic_energy_Ha", "total_energy_Ha"], "Born–Oppenheimer energy surface", "Nuclear separation (bohr)", "Energy (hartree)")],
            notes=["Electrons are solved at fixed nuclear positions; nuclear repulsion is then added.", "The minimum defines an equilibrium geometry within this reduced model."],
            warnings=["This is a one-dimensional softened-Coulomb teaching model, not a quantitative molecular calculation."],
        )
