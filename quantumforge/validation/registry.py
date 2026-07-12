from __future__ import annotations

from dataclasses import asdict, dataclass, field
from importlib.resources import files
from pathlib import Path
from typing import Any


@dataclass(frozen=True, slots=True)
class ObservableSpec:
    name: str
    unit: str
    reference: float | str
    absolute_tolerance: float | None = None
    relative_tolerance: float | None = None
    source: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class BenchmarkSpec:
    id: str
    title: str
    material_class: str
    structure_path: str
    backend: str
    purpose: str
    observables: tuple[ObservableSpec, ...] = field(default_factory=tuple)
    required_capabilities: tuple[str, ...] = field(default_factory=tuple)
    status: str = "frozen_specification"
    limitations: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["observables"] = [item.to_dict() for item in self.observables]
        return payload

    def resolve_structure(self) -> Path:
        """Return the installed benchmark structure as a filesystem path."""
        resource = files("quantumforge.data.benchmarks").joinpath(Path(self.structure_path).name)
        return Path(str(resource))


BENCHMARKS: dict[str, BenchmarkSpec] = {
    "h2o": BenchmarkSpec(
        id="h2o",
        title="Water molecule",
        material_class="molecule",
        structure_path="data/benchmarks/H2O.xyz",
        backend="PySCF",
        purpose="Molecular HF/DFT energy, charge, and geometry smoke benchmark.",
        required_capabilities=("molecular_hf", "molecular_dft"),
        observables=(
            ObservableSpec(
                "electron_count",
                "electrons",
                10.0,
                absolute_tolerance=0.0,
                source="Stoichiometric electron count",
            ),
        ),
        limitations=("A publication reference energy requires a frozen basis, geometry, and functional.",),
    ),
    "si": BenchmarkSpec(
        id="si",
        title="Diamond silicon",
        material_class="nonmagnetic semiconductor",
        structure_path="data/benchmarks/Si_diamond.cif",
        backend="GPAW + ASE",
        purpose="Periodic energy, force, band, and DOS regression benchmark.",
        required_capabilities=("periodic_dft", "dos", "band_structure", "forces"),
        observables=(
            ObservableSpec("electronic_character", "label", "semiconductor", source="Established bulk behavior"),
        ),
        limitations=("PBE underestimates the experimental indirect gap.",),
    ),
    "fe": BenchmarkSpec(
        id="fe",
        title="BCC iron",
        material_class="ferromagnetic metal",
        structure_path="data/benchmarks/Fe_bcc.cif",
        backend="GPAW + ASE",
        purpose="Spin-polarized metallic DFT and local-moment regression benchmark.",
        required_capabilities=("periodic_dft", "dos", "forces"),
        observables=(
            ObservableSpec("electronic_character", "label", "metal", source="Established bulk behavior"),
        ),
        limitations=("Moment tolerance must be tied to the selected PAW dataset and numerical representation.",),
    ),
    "srtio3": BenchmarkSpec(
        id="srtio3",
        title="Cubic SrTiO3",
        material_class="oxide perovskite",
        structure_path="data/benchmarks/SrTiO3.cif",
        backend="GPAW + ASE",
        purpose="Convergence, DOS/PDOS, bands, and functional-error benchmark.",
        required_capabilities=("periodic_dft", "dos", "band_structure"),
        observables=(
            ObservableSpec(
                "pbe_indirect_gap",
                "eV",
                1.81,
                absolute_tolerance=0.08,
                source="Published plane-wave PBE benchmark",
            ),
            ObservableSpec(
                "pbe_direct_gap",
                "eV",
                2.18,
                absolute_tolerance=0.10,
                source="Published plane-wave PBE benchmark",
            ),
        ),
        limitations=("Agreement with PBE does not imply agreement with the experimental excitation gap.",),
    ),
    "mnas": BenchmarkSpec(
        id="mnas",
        title="Hexagonal alpha-MnAs",
        material_class="magnetic metal",
        structure_path="data/benchmarks/MnAs_alpha_NiAs.cif",
        backend="GPAW + ASE + QuantumForge Monte Carlo",
        purpose="Magnetic moment, metallic DOS, exchange mapping, and Monte Carlo validation.",
        required_capabilities=("periodic_dft", "dos"),
        observables=(
            ObservableSpec("mn_local_moment", "mu_B", 3.32, absolute_tolerance=0.25, source="Reference DFT paper"),
            ObservableSpec("as_induced_moment", "mu_B", -0.10, absolute_tolerance=0.08, source="Reference DFT paper"),
            ObservableSpec("electronic_character", "label", "metal", source="Reference DFT paper"),
        ),
        limitations=(
            "A rigid-spin Hamiltonian cannot fully reproduce the first-order magnetostructural transition.",
            "Exchange and structural parameters must be independently fitted and reviewed.",
        ),
    ),
}


def get_benchmark(identifier: str) -> BenchmarkSpec:
    try:
        return BENCHMARKS[identifier.lower()]
    except KeyError as exc:
        raise KeyError(
            f"Unknown benchmark {identifier!r}. Available: {', '.join(sorted(BENCHMARKS))}"
        ) from exc
