import numpy as np

from quantumforge.registry import get_method


def test_monte_carlo_is_deterministic():
    params = {"lattice_size": 10, "t_points": 4, "equilibration_sweeps": 8, "measurement_sweeps": 12, "seed": 3}
    first = get_method("monte_carlo_ising").run(params)
    second = get_method("monte_carlo_ising").run(params)
    assert first.data["absolute_magnetization"] == second.data["absolute_magnetization"]


def test_md_outputs_finite_energy():
    result = get_method("molecular_dynamics_lj").run({"particles": 9, "steps": 80, "sample_every": 5, "time_step": 0.002})
    total = np.asarray(result.data["total_energy_per_particle"])
    assert np.all(np.isfinite(total))
    assert abs(result.summary["energy_drift_per_particle"]) < 1.0
