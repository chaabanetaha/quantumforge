import pytest

from quantumforge.benchmarks.srtio3 import PROFILES, build_structure


def test_profiles_have_honest_labels():
    assert PROFILES['pilot'].description.lower().find('not publishable') >= 0
    assert PROFILES['publication'].cutoff_ev == 500.0
    assert PROFILES['publication'].kpts == (8, 8, 8)


def test_srtio3_structure():
    pytest.importorskip('ase', reason="ASE is an optional perovskite extra")
    atoms = build_structure(3.905)
    assert atoms.get_chemical_formula() == 'O3SrTi'
    assert len(atoms) == 5
    assert atoms.pbc.all()
