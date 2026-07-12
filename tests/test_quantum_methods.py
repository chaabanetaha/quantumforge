import numpy as np

from quantumforge.registry import get_method


def test_born_oppenheimer_has_minimum():
    result = get_method("born_oppenheimer").run({"r_points": 12, "grid_points": 180})
    r = result.summary["equilibrium_distance_bohr"]
    assert 0.7 <= r <= 6.0
    assert np.isfinite(result.summary["minimum_total_energy_hartree"])


def test_hartree_fock_variational_bound():
    result = get_method("hartree_fock_hubbard").run({"u_points": 12})
    hf = np.array(result.data["hf_energy"])
    exact = np.array(result.data["exact_energy"])
    assert np.all(hf >= exact - 1e-8)


def test_pseudopotential_and_paw_are_finite():
    pseudo = get_method("pseudopotential").run({"grid_points": 300})
    paw = get_method("paw_reconstruction").run({"grid_points": 300})
    assert 0 <= pseudo.summary["wavefunction_overlap"] <= 1.000001
    assert np.isfinite(paw.summary["projector_coefficient"])
