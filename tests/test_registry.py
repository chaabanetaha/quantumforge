from quantumforge.registry import METHODS


def test_all_expected_methods_registered():
    expected = {
        "born_oppenheimer", "mean_field_ising", "hartree_fock_hubbard", "dft_ladder",
        "pseudopotential", "paw_reconstruction", "tight_binding_ssh", "kkr_cpa",
        "dmft_hubbard_i", "monte_carlo_ising", "monte_carlo_ising_nd",
        "monte_carlo_heisenberg_spherical", "mnas_spin_lattice_mc", "molecular_dynamics_lj",
    }
    assert set(METHODS) == expected
