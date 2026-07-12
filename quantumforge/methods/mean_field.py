from __future__ import annotations

import numpy as np
from scipy.optimize import brentq

from quantumforge.methods.base import TeachingMethod
from quantumforge.models import MethodResult, PlotSpec


class MeanFieldIsingMethod(TeachingMethod):
    slug = "mean_field_ising"
    title = "Mean-field theory of an Ising ferromagnet"
    category = "Statistical physics"
    laptop_note = "Negligible cost; useful as a baseline for comparison with Monte Carlo."
    default_parameters = {"t_min": 0.2, "t_max": 2.0, "t_points": 100, "tc": 1.0, "field": 0.0, "damping": 0.45}

    def run(self, parameters):
        p = self.merged_parameters(parameters)
        temps = np.linspace(float(p["t_min"]), float(p["t_max"]), int(p["t_points"]))
        tc, h, damping = float(p["tc"]), float(p["field"]), float(p["damping"])
        mags, iterations, residuals = [], [], []
        previous = 1.0 if h >= 0 else -1.0
        for temp in temps:
            if abs(h) < 1e-15:
                if temp >= tc:
                    m, niter = 0.0, 1
                else:
                    def function(value: float) -> float:
                        return float(value - np.tanh(tc * value / temp))

                    m = float(brentq(function, 1e-10, 1.0, xtol=1e-13, rtol=1e-13))
                    niter = 1
            else:
                m = previous
                for i in range(5000):
                    target = np.tanh((tc * m + h) / temp)
                    new = (1.0 - damping) * m + damping * target
                    if abs(new - m) < 1e-11:
                        break
                    m = new
                niter = i + 1
            previous = m
            mags.append(float(m))
            iterations.append(niter)
            residuals.append(float(abs(m - np.tanh((tc * m + h) / temp))))
        return MethodResult(
            method=self.slug,
            title=self.title,
            summary={"critical_temperature_model_units": tc, "field": h, "maximum_self_consistency_residual": max(residuals)},
            data={"temperature": temps.tolist(), "magnetization": mags, "iterations": iterations, "residual": residuals},
            plots=[PlotSpec("line", "temperature", ["magnetization"], "Mean-field order parameter", "Temperature", "Magnetization")],
            notes=["The self-consistency equation is m = tanh[(Tc m + h)/T].", "Mean field neglects spatial correlations and usually overestimates ordering temperatures."],
        )
