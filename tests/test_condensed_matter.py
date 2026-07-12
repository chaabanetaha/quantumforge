import numpy as np

from quantumforge.registry import get_method


def test_ssh_gap_formula():
    result = get_method("tight_binding_ssh").run({"intracell_hopping": 0.7, "intercell_hopping": 1.3})
    assert abs(result.summary["band_gap"] - 1.2) < 1e-12
    assert result.summary["topological_phase_expected"] is True


def test_cpa_returns_nonnegative_dos():
    result = get_method("kkr_cpa").run({"energy_points": 80})
    dos = np.asarray(result.data["cpa_dos"])
    assert np.all(np.isfinite(dos))
    assert np.all(dos >= 0)
    assert result.summary["successful_energy_points"] >= 60


def test_dmft_spectrum_is_nonnegative():
    result = get_method("dmft_hubbard_i").run({"energy_points": 300})
    spectrum = np.asarray(result.data["spectral_function"])
    assert np.all(np.isfinite(spectrum))
    assert np.all(spectrum >= 0)
