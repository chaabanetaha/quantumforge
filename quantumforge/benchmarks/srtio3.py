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


@dataclass(frozen=True)
class SrTiO3Profile:
    name: str
    mode: str
    basis: str | None
    h: float | None
    cutoff_ev: float | None
    kpts: tuple[int, int, int]
    energy_tolerance: float
    density_tolerance: float
    eigenstate_tolerance: float
    smearing_ev: float
    description: str


PROFILES: dict[str, SrTiO3Profile] = {
    "pilot": SrTiO3Profile(
        name="pilot",
        mode="lcao",
        basis="sz(dzp)",
        h=0.35,
        cutoff_ev=None,
        kpts=(2, 2, 2),
        energy_tolerance=1e-3,
        density_tolerance=1e-2,
        eigenstate_tolerance=1e-4,
        smearing_ev=0.10,
        description="Execution smoke test only; intentionally underconverged and not publishable.",
    ),
    "standard": SrTiO3Profile(
        name="standard",
        mode="lcao",
        basis="dzp",
        h=0.22,
        cutoff_ev=None,
        kpts=(6, 6, 6),
        energy_tolerance=2e-5,
        density_tolerance=1e-4,
        eigenstate_tolerance=1e-7,
        smearing_ev=0.03,
        description="Laptop research-development profile; must still pass convergence studies.",
    ),
    "publication": SrTiO3Profile(
        name="publication",
        mode="pw",
        basis=None,
        h=None,
        cutoff_ev=500.0,
        kpts=(8, 8, 8),
        energy_tolerance=1e-6,
        density_tolerance=1e-5,
        eigenstate_tolerance=1e-8,
        smearing_ev=0.02,
        description="Starting point for convergence, not a universal converged setting.",
    ),
}


def build_structure(a: float = 3.905):
    try:
        from ase import Atoms
    except ImportError as exc:
        raise RuntimeError("ASE is required: install the 'perovskite' extra.") from exc
    return Atoms(
        "SrTiO3",
        scaled_positions=[
            (0.0, 0.0, 0.0),
            (0.5, 0.5, 0.5),
            (0.5, 0.5, 0.0),
            (0.5, 0.0, 0.5),
            (0.0, 0.5, 0.5),
        ],
        cell=[a, a, a],
        pbc=True,
    )


def _gpaw_class():
    # GPAW 26.7's legacy calculator was more stable for the small LCAO pilot
    # in the verified Python 3.13 environment. Fall back to the public API.
    try:
        from gpaw.old.calculator import GPAW
    except ImportError:
        from gpaw import GPAW
    return GPAW


def run_srtio3(
    profile_name: str = "pilot",
    lattice_constant: float = 3.905,
    xc: str = "PBE",
    output_dir: str | Path = "runs/srtio3-pilot",
) -> dict[str, Any]:
    if profile_name not in PROFILES:
        raise ValueError(f"Unknown profile {profile_name!r}; choose from {sorted(PROFILES)}")

    # Avoid severe BLAS oversubscription on laptops. Users can override these.
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    os.environ.setdefault("MKL_NUM_THREADS", "1")

    try:
        import ase
        import gpaw
        from ase.dft.bandgap import bandgap
        from gpaw import FermiDirac, Mixer, PW
    except ImportError as exc:
        raise RuntimeError("GPAW and ASE are required: install the 'perovskite' extra.") from exc

    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    profile = PROFILES[profile_name]
    atoms = build_structure(lattice_constant)
    GPAW = _gpaw_class()

    mode: Any
    kwargs: dict[str, Any] = {}
    if profile.mode == "pw":
        mode = PW(profile.cutoff_ev)
    else:
        mode = profile.mode
        kwargs["basis"] = profile.basis
        kwargs["h"] = profile.h

    calc = GPAW(
        mode=mode,
        xc=xc,
        kpts={"size": profile.kpts, "gamma": True},
        occupations=FermiDirac(profile.smearing_ev),
        mixer=Mixer(0.05, 3, 50.0),
        convergence={
            "energy": profile.energy_tolerance,
            "density": profile.density_tolerance,
            "eigenstates": profile.eigenstate_tolerance,
        },
        maxiter=180,
        txt=str(output / "gpaw.txt"),
        **kwargs,
    )
    atoms.calc = calc
    started = time.perf_counter()
    energy = float(atoms.get_potential_energy())
    wall_time = time.perf_counter() - started
    indirect_gap, vbm, cbm = bandgap(calc, direct=False, output=None)
    direct_gap, direct_vbm, direct_cbm = bandgap(calc, direct=True, output=None)

    if resource is None:
        max_rss_mb = None
    else:
        max_rss_raw = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        max_rss_mb = (
            max_rss_raw / (1024.0**2)
            if platform.system() == "Darwin"
            else max_rss_raw / 1024.0
        )

    result = {
        "status": "computed",
        "scientific_label": "underconverged pilot" if profile_name == "pilot" else "requires convergence validation",
        "material": "cubic SrTiO3",
        "space_group": "Pm-3m (No. 221)",
        "lattice_constant_A": lattice_constant,
        "xc": xc,
        "profile": asdict(profile),
        "total_energy_eV_per_cell": energy,
        "indirect_gap_eV": float(indirect_gap),
        "direct_gap_eV": float(direct_gap),
        "indirect_transition": {"vbm": str(vbm), "cbm": str(cbm)},
        "direct_transition": {"vbm": str(direct_vbm), "cbm": str(direct_cbm)},
        "wall_time_s": wall_time,
        "max_rss_mb": max_rss_mb,
        "software": {
            "python": platform.python_version(),
            "ase": ase.__version__,
            "gpaw": gpaw.__version__,
            "platform": platform.platform(),
        },
        "warning": profile.description,
    }
    (output / "result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    (output / "input.json").write_text(
        json.dumps({"profile": profile_name, "lattice_constant_A": lattice_constant, "xc": xc}, indent=2),
        encoding="utf-8",
    )
    return result
