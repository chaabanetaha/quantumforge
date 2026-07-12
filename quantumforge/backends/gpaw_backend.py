from __future__ import annotations

import importlib.util

from quantumforge.backends.base import BackendStatus


def status() -> BackendStatus:
    gpaw = importlib.util.find_spec("gpaw") is not None
    ase = importlib.util.find_spec("ase") is not None
    available = gpaw and ase
    return BackendStatus(
        name="GPAW + ASE",
        available=available,
        purpose="PAW DFT in LCAO, finite-difference, or plane-wave representations; DFT+U path",
        detail="Python modules detected; GPAW datasets must also be configured." if available else "GPAW and/or ASE not installed.",
        install_hint="Follow GPAW's platform guide; use LCAO mode and tiny cells for laptop teaching.",
    )


def h2_lcao(distance: float = 0.74, xc: str = "PBE") -> dict:
    if not status().available:
        raise RuntimeError(status().install_hint)
    from ase import Atoms
    from gpaw import GPAW

    atoms = Atoms("H2", positions=[[0, 0, 0], [0, 0, distance]], cell=[6, 6, 6], pbc=False)
    atoms.center()
    atoms.calc = GPAW(mode="lcao", basis="dzp", xc=xc, txt=None)
    energy = atoms.get_potential_energy()
    return {"energy_eV": float(energy), "distance_A": distance, "xc": xc, "mode": "lcao"}
