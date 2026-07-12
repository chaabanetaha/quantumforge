from __future__ import annotations

import numpy as np

from quantumforge.methods.base import TeachingMethod
from quantumforge.models import MethodResult, PlotSpec


class PAWReconstructionMethod(TeachingMethod):
    slug = "paw_reconstruction"
    title = "Projector augmented-wave reconstruction"
    category = "Electronic structure"
    laptop_note = "Analytic one-projector reconstruction on a radial grid."
    default_parameters = {"augmentation_radius": 1.2, "grid_points": 900, "r_max": 7.0, "pseudo_smoothing": 0.55}

    def run(self, parameters):
        p = self.merged_parameters(parameters)
        r = np.linspace(0.0, float(p["r_max"]), int(p["grid_points"]))
        rc, smooth = float(p["augmentation_radius"]), float(p["pseudo_smoothing"])
        phi_ae = r * np.exp(-r)
        blend = np.exp(-(r / smooth) ** 4)
        phi_ps = (r * np.exp(-r) * (1.0 - blend) + r * (1.0 - 0.35 * r) * blend)
        projector = np.where(r <= rc, phi_ps * (1.0 - (r / rc) ** 2) ** 2, 0.0)
        norm = np.trapezoid(projector * phi_ps, r)
        projector /= norm if abs(norm) > 1e-14 else 1.0
        psi_tilde = phi_ps + 0.12 * r * np.exp(-0.45 * r)
        coefficient = float(np.trapezoid(projector * psi_tilde, r))
        reconstructed = psi_tilde + (phi_ae - phi_ps) * coefficient
        outside = r >= rc
        outside_error = float(np.sqrt(np.trapezoid((reconstructed[outside] - psi_tilde[outside]) ** 2, r[outside])))
        return MethodResult(
            method=self.slug,
            title=self.title,
            summary={"projector_coefficient": coefficient, "outside_augmentation_difference_norm": outside_error, "augmentation_radius": rc},
            data={"r": r.tolist(), "partial_wave_AE": phi_ae.tolist(), "partial_wave_pseudo": phi_ps.tolist(), "pseudo_state": psi_tilde.tolist(), "reconstructed_AE_state": reconstructed.tolist(), "projector": projector.tolist()},
            plots=[PlotSpec("line", "r", ["partial_wave_AE", "partial_wave_pseudo", "pseudo_state", "reconstructed_AE_state"], "PAW transformation", "r", "Radial amplitude")],
            notes=["PAW reconstructs an all-electron state from a smooth state plus localized partial-wave corrections.", "The transformation is exact only within a complete projector/partial-wave set; this lesson uses one channel."],
            warnings=["This demonstration does not generate a transferable PAW dataset."],
        )
