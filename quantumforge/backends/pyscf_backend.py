from __future__ import annotations

import importlib.util

from quantumforge.backends.base import BackendStatus


def status() -> BackendStatus:
    available = importlib.util.find_spec("pyscf") is not None
    return BackendStatus(
        name="PySCF",
        available=available,
        purpose="Molecular/periodic Hartree–Fock and named DFT functionals",
        detail="Ready for small laptop calculations." if available else "Python package not installed.",
        install_hint="pip install 'quantumforge-laptop[chemistry]' (use WSL on Windows)",
    )


def run_molecule(atom: str = "H 0 0 0; H 0 0 0.74", basis: str = "sto-3g", method: str = "RHF", xc: str = "PBE") -> dict:
    if not status().available:
        raise RuntimeError(status().install_hint)
    from pyscf import dft, gto, scf

    mol = gto.M(atom=atom, basis=basis, verbose=0)
    key = method.upper()
    if key == "RHF":
        solver = scf.RHF(mol)
    elif key == "UHF":
        solver = scf.UHF(mol)
    elif key in {"DFT", "RKS"}:
        solver = dft.RKS(mol)
        solver.xc = xc
    else:
        raise ValueError("method must be RHF, UHF, DFT, or RKS")
    energy = solver.kernel()
    return {"energy_hartree": float(energy), "converged": bool(solver.converged), "basis": basis, "method": key, "xc": xc if key in {"DFT", "RKS"} else None}
