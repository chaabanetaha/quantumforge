from __future__ import annotations

import json
import os
import platform
import time

try:
    import resource
except ImportError:  # Windows
    resource = None
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from quantumforge.methods.heisenberg_mc import MonteCarloHeisenbergSphericalMethod
from quantumforge.methods.monte_carlo_nd import MonteCarloIsingNDMethod
from quantumforge.methods.spin_mc_core import KB_MEV_K


@dataclass(frozen=True)
class MnAsProfile:
    name: str
    basis: str
    h: float
    kpts: tuple[int, int, int]
    nbands: int
    smearing_ev: float
    fixed_total_moment_muB_cell: float | None
    description: str


PROFILES = {
    "pilot": MnAsProfile(
        "pilot", "sz(dzp)", 0.30, (2, 2, 2), 28, 0.20, 6.40,
        "Fast execution and installation check; underconverged.",
    ),
    "standard": MnAsProfile(
        "standard", "sz(dzp)", 0.30, (4, 4, 3), 32, 0.15, None,
        "Laptop research-development profile used for the verified v0.3 benchmark.",
    ),
    "publication": MnAsProfile(
        "publication", "dzp", 0.22, (10, 10, 8), 40, 0.08, None,
        "Starting point only; basis, grid, k-point, smearing, and volume convergence remain mandatory.",
    ),
}

REFERENCE = {
    "paper": "Sandratskii and Sasioglu, Phys. Rev. B 74, 214422 (2006)",
    "a_A": 7.039 * 0.529177210903,
    "c_over_a": 1.534,
    "mn_moment_muB": 3.32,
    "as_moment_muB": -0.10,
    "measured_moment_muB_formula": 3.4,
    "tc_mfa_K": 711.0,
    "tc_rpa_K": 574.0,
    "experimental_transition_K": 318.0,
}


def build_structure(a: float | None = None, c: float | None = None):
    try:
        from ase import Atoms
    except ImportError as exc:
        raise RuntimeError("ASE is required: install the magnetism extra.") from exc
    a = float(a or REFERENCE["a_A"])
    c = float(c or (a * REFERENCE["c_over_a"]))
    cell = [[a, 0.0, 0.0], [-a / 2.0, 3.0**0.5 * a / 2.0, 0.0], [0.0, 0.0, c]]
    atoms = Atoms(
        "Mn2As2",
        scaled_positions=[(0, 0, 0), (0, 0, 0.5), (1 / 3, 2 / 3, 0.25), (2 / 3, 1 / 3, 0.75)],
        cell=cell,
        pbc=True,
    )
    atoms.set_initial_magnetic_moments([3.2, 3.2, -0.1, -0.1])
    return atoms


def run_dft(profile_name: str, output: Path) -> dict[str, Any]:
    if profile_name not in PROFILES:
        raise ValueError(f"Unknown profile {profile_name!r}; choose from {sorted(PROFILES)}")
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    os.environ.setdefault("MKL_NUM_THREADS", "1")
    try:
        import ase
        import gpaw
        from gpaw import FermiDirac, MixerSum
        from gpaw.old.calculator import GPAW
    except ImportError as exc:
        raise RuntimeError("GPAW and ASE are required: install the magnetism extra.") from exc
    profile = PROFILES[profile_name]
    atoms = build_structure()
    fix = profile.fixed_total_moment_muB_cell is not None
    if fix:
        atoms.set_initial_magnetic_moments([3.2, 3.2, 0.0, 0.0])
    calc = GPAW(
        mode="lcao",
        basis=profile.basis,
        h=profile.h,
        xc="PBE",
        spinpol=True,
        kpts={"size": profile.kpts, "gamma": True},
        nbands=profile.nbands,
        occupations=FermiDirac(profile.smearing_ev, fixmagmom=fix),
        mixer=MixerSum(0.05, 5, 100.0),
        convergence={"energy": 5e-5, "density": 2e-4, "eigenstates": 2e-6},
        maxiter=220,
        txt=str(output / "gpaw.txt"),
    )
    atoms.calc = calc
    start = time.perf_counter()
    try:
        from threadpoolctl import threadpool_limits
        with threadpool_limits(limits=1):
            energy = float(atoms.get_potential_energy())
    except ImportError:
        energy = float(atoms.get_potential_energy())
    wall = time.perf_counter() - start
    local = [float(x) for x in atoms.get_magnetic_moments()]
    try:
        fermi = [float(x) for x in calc.get_fermi_levels()]
    except ValueError:
        fermi = [float(calc.get_fermi_level())]
    calc.write(str(output / "MnAs_PBE.gpw"), mode="all")
    return {
        "status": "computed",
        "material": "hexagonal alpha-MnAs",
        "space_group": "P63/mmc (No. 194), NiAs prototype",
        "profile": asdict(profile),
        "lattice": {"a_A": REFERENCE["a_A"], "c_A": REFERENCE["a_A"] * REFERENCE["c_over_a"]},
        "energy_eV_cell": energy,
        "atomic_moments_muB": local,
        "total_moment_muB_cell": float(calc.get_magnetic_moment()),
        "total_moment_muB_formula": float(calc.get_magnetic_moment()) / 2.0,
        "fermi_levels_eV": fermi,
        "wall_s": wall,
        "max_rss_mb": None if resource is None else resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0,
        "software": {"gpaw": gpaw.__version__, "ase": ase.__version__, "python": platform.python_version()},
        "warning": profile.description,
    }


def exchange_model(j_c_mev: float = 9.695, reference_mfa_tc_k: float = 711.0) -> dict[str, float]:
    # For the anisotropic nearest-neighbor simple-hexagonal model:
    # J(0) = 6 J_ab + 2 J_c and k_B Tc^MFA = (2/3) J(0).
    j0 = 1.5 * KB_MEV_K * reference_mfa_tc_k
    j_ab = (j0 - 2.0 * j_c_mev) / 6.0
    return {"j_ab_meV": j_ab, "j_c_meV": j_c_mev, "j0_meV": j0, "mfa_target_K": reference_mfa_tc_k}


def run_mc(output: Path, quick: bool = True) -> dict[str, Any]:
    model = exchange_model()
    common = {
        "dimension": 3,
        "lattice": "simple_hexagonal",
        "size_xy": 8 if quick else 12,
        "size_z": 6 if quick else 10,
        "j_xy_meV": model["j_ab_meV"],
        "j_z_meV": model["j_c_meV"],
        "equilibration_sweeps": 120 if quick else 500,
        "measurement_sweeps": 240 if quick else 1000,
        "sample_every": 3,
    }
    ising_p = common | {
        "field_meV": 0.0,
        "t_min_K": 300.0,
        "t_max_K": 1200.0,
        "t_points": 31,
        "seed": 20260710,
    }
    heis_p = common | {
        "uniaxial_anisotropy_meV": 0.05,
        "field_z_meV": 0.0,
        "t_min_K": 160.0,
        "t_max_K": 460.0,
        "t_points": 31,
        "seed": 20260711,
        "initial_state": "ferromagnetic",
    }
    start = time.perf_counter()
    ising = MonteCarloIsingNDMethod().run(ising_p).to_dict()
    heisenberg = MonteCarloHeisenbergSphericalMethod().run(heis_p).to_dict()
    result = {
        "exchange_model": model,
        "ising_parameters": ising_p,
        "heisenberg_parameters": heis_p,
        "ising": ising,
        "heisenberg": heisenberg,
        "wall_s": time.perf_counter() - start,
        "scientific_label": "hybrid benchmark model: DFT-mapped Jc and J_ab calibrated to the reference MFA exchange sum",
        "limitation": "The first-order 318 K magnetostructural transition cannot be predicted quantitatively by this fixed-lattice spin-only model.",
    }
    (output / "mc_result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def run_mnas(profile_name: str = "pilot", output_dir: str | Path = "runs/mnas", skip_dft: bool = False) -> dict[str, Any]:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    dft = None if skip_dft else run_dft(profile_name, output)
    mc = run_mc(output, quick=profile_name == "pilot")
    result = {"reference": REFERENCE, "dft": dft, "monte_carlo": mc}
    (output / "result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result
