from __future__ import annotations

from quantumforge.methods.born_oppenheimer import BornOppenheimerMethod
from quantumforge.methods.dft_ladder import DFTLadderMethod
from quantumforge.methods.dmft import DMFTHubbardIMethod
from quantumforge.methods.hartree_fock import HartreeFockHubbardMethod
from quantumforge.methods.kkr_cpa import KKRCPAMethod
from quantumforge.methods.mean_field import MeanFieldIsingMethod
from quantumforge.methods.molecular_dynamics import MolecularDynamicsLJMethod
from quantumforge.methods.monte_carlo import MonteCarloIsingMethod
from quantumforge.methods.monte_carlo_nd import MonteCarloIsingNDMethod
from quantumforge.methods.heisenberg_mc import MonteCarloHeisenbergSphericalMethod
from quantumforge.methods.spin_lattice_mc import MnAsSpinLatticeMonteCarloMethod
from quantumforge.methods.paw import PAWReconstructionMethod
from quantumforge.methods.pseudopotential import PseudopotentialMethod
from quantumforge.methods.tight_binding import TightBindingSSHMethod

_METHODS = [
    BornOppenheimerMethod(),
    MeanFieldIsingMethod(),
    HartreeFockHubbardMethod(),
    DFTLadderMethod(),
    PseudopotentialMethod(),
    PAWReconstructionMethod(),
    TightBindingSSHMethod(),
    KKRCPAMethod(),
    DMFTHubbardIMethod(),
    MonteCarloIsingMethod(),
    MonteCarloIsingNDMethod(),
    MonteCarloHeisenbergSphericalMethod(),
    MnAsSpinLatticeMonteCarloMethod(),
    MolecularDynamicsLJMethod(),
]
METHODS = {method.slug: method for method in _METHODS}


def get_method(slug: str):
    try:
        return METHODS[slug]
    except KeyError as exc:
        raise KeyError(f"Unknown method '{slug}'. Available: {', '.join(METHODS)}") from exc
