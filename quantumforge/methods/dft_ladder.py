from __future__ import annotations

import numpy as np
from scipy.integrate import simpson

from quantumforge.methods.base import TeachingMethod
from quantumforge.models import MethodResult, PlotSpec


class DFTLadderMethod(TeachingMethod):
    slug = "dft_ladder"
    title = "DFT approximation ladder explorer"
    category = "Electronic structure"
    laptop_note = "Evaluates functional ingredients on a model density; no SCF loop or basis-set cost."
    default_parameters = {
        "separation": 2.4,
        "width": 0.85,
        "grid_points": 1200,
        "x_extent": 8.0,
        "gga_mu": 0.22,
        "meta_alpha": 0.06,
        "hybrid_fraction": 0.25,
        "hubbard_u": 4.0,
        "orbital_occupancy": 0.75,
    }

    def run(self, parameters):
        p = self.merged_parameters(parameters)
        x = np.linspace(-float(p["x_extent"]), float(p["x_extent"]), int(p["grid_points"]))
        d, width = float(p["separation"]), float(p["width"])
        n = np.exp(-((x - d / 2) / width) ** 2) + np.exp(-((x + d / 2) / width) ** 2)
        n *= 2.0 / simpson(n, x=x)
        grad = np.gradient(n, x)
        lap = np.gradient(grad, x)
        eps = 1e-12
        c_x = 0.75 * (3.0 / np.pi) ** (1.0 / 3.0)
        e_lda_density = -c_x * n ** (4.0 / 3.0)
        reduced_gradient = np.abs(grad) / (n ** (4.0 / 3.0) + eps)
        enhancement = 1.0 + float(p["gga_mu"]) * reduced_gradient**2 / (1.0 + reduced_gradient**2)
        e_gga_density = e_lda_density * enhancement
        tau_vw = grad**2 / (8.0 * n + eps)
        tau_tf = (3.0 / 10.0) * (3.0 * np.pi**2) ** (2.0 / 3.0) * n ** (5.0 / 3.0)
        alpha_indicator = np.clip(tau_vw / (tau_tf + eps), 0.0, 5.0)
        e_meta_density = e_gga_density * (1.0 + float(p["meta_alpha"]) * alpha_indicator / (1.0 + alpha_indicator))
        e_lda = float(simpson(e_lda_density, x=x))
        e_gga = float(simpson(e_gga_density, x=x))
        e_meta = float(simpson(e_meta_density, x=x))
        exact_exchange_proxy = -0.5 * float(simpson(n**1.5, x=x))
        fraction = float(p["hybrid_fraction"])
        e_hybrid = (1 - fraction) * e_gga + fraction * exact_exchange_proxy
        occ, u = float(p["orbital_occupancy"]), float(p["hubbard_u"])
        e_plus_u = e_gga + 0.5 * u * occ * (1.0 - occ)
        labels = ["LDA", "GGA-like", "meta-GGA-like", "hybrid proxy", "GGA+U correction"]
        energies = [e_lda, e_gga, e_meta, e_hybrid, e_plus_u]
        return MethodResult(
            method=self.slug,
            title=self.title,
            summary={"integrated_electron_count": float(simpson(n, x=x)), "energies": dict(zip(labels, energies))},
            data={
                "x": x.tolist(),
                "density": n.tolist(),
                "reduced_gradient": reduced_gradient.tolist(),
                "laplacian": lap.tolist(),
                "tau_vw_over_tau_tf": alpha_indicator.tolist(),
                "functional_index": list(range(len(labels))),
                "functional_energy": energies,
                "functional_labels": labels,
            },
            plots=[
                PlotSpec("line", "x", ["density", "reduced_gradient", "tau_vw_over_tau_tf"], "Density and functional ingredients", "x", "Model value"),
                PlotSpec("bar", "functional_labels", ["functional_energy"], "Approximation ladder on one density", "Approximation", "Exchange/correction energy"),
            ],
            notes=["LDA uses the density, GGA adds its gradient, and meta-GGA adds kinetic-density or Laplacian information.", "Hybrid functionals mix semilocal exchange with nonlocal Fock exchange; DFT+U penalizes fractional occupation in a chosen localized subspace."],
            warnings=["GGA, meta-GGA, and hybrid values here are transparent educational proxies, not named production functionals. Use PySCF/Libxc or GPAW for research values."],
        )
