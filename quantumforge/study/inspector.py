from __future__ import annotations

import math
from collections import Counter
from functools import reduce
from math import gcd

import numpy as np

from quantumforge.study.models import InspectionReport, StructureData
from quantumforge.study.periodic import ATOMIC_NUMBERS, CORRELATED, POSSIBLE_MAGNETIC, STRONG_MAGNETIC


def _formula(composition: Counter[str], reduced: bool = False, preserve_order: bool = False) -> str:
    counts = dict(composition)
    if reduced and counts:
        divisor = reduce(gcd, counts.values())
        counts = {key: value // divisor for key, value in counts.items()}
    if "C" in counts:
        order = ["C"] + (["H"] if "H" in counts else []) + sorted(key for key in counts if key not in {"C", "H"})
    elif preserve_order:
        order = list(counts)
    else:
        order = sorted(counts)
    return "".join(f"{key}{counts[key] if counts[key] != 1 else ''}" for key in order)


def _minimum_distance(structure: StructureData) -> float | None:
    if structure.atom_count < 2:
        return None
    positions = np.asarray(structure.positions_angstrom, dtype=float)
    minimum = math.inf
    if structure.cell_angstrom is not None and any(structure.pbc):
        cell = np.asarray(structure.cell_angstrom, dtype=float)
        inv = np.linalg.inv(cell)
        frac = positions @ inv
        for i in range(len(positions)):
            for j in range(i + 1, len(positions)):
                delta = frac[j] - frac[i]
                for axis, periodic in enumerate(structure.pbc):
                    if periodic:
                        delta[axis] -= np.round(delta[axis])
                minimum = min(minimum, float(np.linalg.norm(delta @ cell)))
    else:
        for i in range(len(positions)):
            distances = np.linalg.norm(positions[i + 1:] - positions[i], axis=1)
            if len(distances):
                minimum = min(minimum, float(np.min(distances)))
    return minimum if math.isfinite(minimum) else None


def _periodic_dimensions(structure: StructureData) -> tuple[int, list[bool], list[str]]:
    if structure.cell_angstrom is None or not any(structure.pbc):
        return 0, [False, False, False], []
    cell = np.asarray(structure.cell_angstrom, dtype=float)
    frac = np.asarray(structure.fractional_positions, dtype=float)
    active: list[bool] = []
    warnings: list[str] = []
    for axis, periodic in enumerate(structure.pbc):
        if not periodic:
            active.append(False)
            continue
        values = np.sort(np.mod(frac[:, axis], 1.0))
        if len(values) <= 1:
            largest_gap = 1.0
        else:
            gaps = np.diff(np.r_[values, values[0] + 1.0])
            largest_gap = float(np.max(gaps))
        axis_length = float(np.linalg.norm(cell[axis]))
        vacuum = largest_gap * axis_length
        is_vacuum = axis_length >= 10.0 and vacuum >= 6.0
        active.append(not is_vacuum)
        if is_vacuum:
            warnings.append(f"Axis {axis + 1} appears to contain approximately {vacuum:.1f} Å of vacuum.")
    return sum(active), active, warnings


def _estimate_kmesh(structure: StructureData, active_axes: list[bool], spacing: float) -> list[int] | None:
    if structure.cell_angstrom is None:
        return None
    cell = np.asarray(structure.cell_angstrom, dtype=float)
    reciprocal = 2.0 * np.pi * np.linalg.inv(cell).T
    mesh: list[int] = []
    for axis in range(3):
        if not active_axes[axis]:
            mesh.append(1)
            continue
        value = max(1, int(math.ceil(float(np.linalg.norm(reciprocal[axis])) / spacing)))
        mesh.append(min(value, 12))
    return mesh


def inspect_structure(structure: StructureData, profile: str = "laptop") -> InspectionReport:
    composition = Counter(structure.symbols)
    errors: list[str] = []
    warnings = list(structure.warnings)
    review: list[str] = []
    if structure.atom_count == 0:
        errors.append("No atoms were parsed.")
    if any(symbol == "X" or symbol.startswith("X") for symbol in structure.symbols):
        warnings.append("One or more chemical symbols are unknown; chemistry-dependent inference is incomplete.")
    volume: float | None = None
    if structure.cell_angstrom is not None:
        cell = np.asarray(structure.cell_angstrom, dtype=float)
        volume = abs(float(np.linalg.det(cell)))
        if volume < 1e-6:
            errors.append("The unit-cell volume is zero or singular.")
    minimum = _minimum_distance(structure)
    if minimum is not None and minimum < 0.55:
        errors.append(f"Atoms overlap: minimum separation is only {minimum:.3f} Å.")
    elif minimum is not None and minimum < 0.8:
        warnings.append(f"Very short interatomic distance detected: {minimum:.3f} Å.")

    dimensions, active_axes, dimension_warnings = _periodic_dimensions(structure)
    warnings.extend(dimension_warnings)
    labels = {0: "0D molecule/cluster", 1: "1D chain", 2: "2D layer/slab", 3: "3D periodic crystal"}

    magnetic = sorted(set(structure.symbols) & POSSIBLE_MAGNETIC)
    strong_magnetic = sorted(set(structure.symbols) & STRONG_MAGNETIC)
    correlated = sorted(set(structure.symbols) & CORRELATED)
    soc_elements = sorted({symbol for symbol in structure.symbols if ATOMIC_NUMBERS.get(symbol, 0) >= 50})
    likely_magnetic = bool(strong_magnetic)
    if likely_magnetic:
        review.append("Confirm initial magnetic moments and enumerate plausible magnetic orderings.")
    elif magnetic:
        review.append("Possible open-shell elements are present; confirm oxidation states before enabling spin polarization.")
    if correlated:
        review.append("Do not choose Hubbard U automatically; justify and scan any DFT+U values.")
    if soc_elements:
        review.append("Compare scalar-relativistic and spin–orbit-coupled calculations.")
    if any(abs(value - 1.0) > 1e-6 for value in structure.occupancies):
        review.append("Resolve partial occupancies using an ordered supercell, virtual crystal, CPA, or ensemble model.")
    if dimensions < 3 and dimensions > 0:
        review.append("Converge vacuum thickness and disable k-point sampling along nonperiodic directions.")
    if dimensions == 0:
        review.append("Confirm total charge and spin multiplicity before molecular calculations.")

    hints: list[str] = []
    reduced_counts = dict(composition)
    divisor = reduce(gcd, reduced_counts.values()) if reduced_counts else 1
    reduced_counts = {key: value // divisor for key, value in reduced_counts.items()}
    if reduced_counts.get("O") == 3 and len(reduced_counts) == 3 and sorted(reduced_counts.values()) == [1, 1, 3]:
        hints.append("ABO3 perovskite candidate")
    if len(composition) == 1:
        hints.append("elemental material")
    if dimensions == 2:
        hints.append("two-dimensional/slab model")
    if likely_magnetic:
        hints.append("magnetic-material candidate")
    if correlated:
        hints.append("correlated-electron candidate")
    if any(abs(value - 1.0) > 1e-6 for value in structure.occupancies):
        hints.append("disordered or partially occupied crystal")

    electron_count = None
    if all(symbol in ATOMIC_NUMBERS for symbol in structure.symbols):
        electron_count = sum(ATOMIC_NUMBERS[symbol] for symbol in structure.symbols)
        if dimensions == 0 and electron_count % 2:
            review.append("Neutral electron count is odd; an open-shell multiplicity is required.")

    atom_count = structure.atom_count
    if dimensions == 0:
        backend = "PySCF"
        feasible = atom_count <= 80
        profile_label = "tiny" if atom_count <= 15 else "standard" if atom_count <= 50 else "advanced laptop"
    else:
        backend = "GPAW + ASE"
        feasible = atom_count <= 120
        profile_label = "tiny" if atom_count <= 10 else "standard" if atom_count <= 50 else "advanced laptop"
    if not feasible:
        warnings.append("The structure is larger than the default laptop-safe range; use a reduced cell or external compute resource.")
    spacing = {"pilot": 0.35, "laptop": 0.24, "research": 0.18}.get(profile, 0.24)
    kmesh = _estimate_kmesh(structure, active_axes, spacing) if dimensions else None

    confidence = {
        "structure_parse": 0.98 if structure.parser == "ase" else 0.90,
        "dimensionality": 0.90 if dimensions in {0, 3} else 0.72,
        "magnetism_hint": 0.80 if strong_magnetic else 0.45,
        "electronic_character": 0.10,
    }
    warnings.append("Metallic versus insulating character cannot be determined reliably from composition; run a pilot ground state and DOS.")
    return InspectionReport(
        formula=_formula(composition, preserve_order=dimensions > 0),
        reduced_formula=_formula(composition, reduced=True, preserve_order=dimensions > 0),
        composition=dict(sorted(composition.items())),
        atom_count=atom_count,
        periodic_dimensions=dimensions,
        dimensionality_label=labels[dimensions],
        cell_volume_angstrom3=volume,
        minimum_distance_angstrom=minimum,
        likely_magnetic=likely_magnetic,
        magnetic_elements=magnetic,
        correlated_elements=correlated,
        soc_recommended=bool(soc_elements),
        soc_elements=soc_elements,
        material_family_hints=hints,
        electron_count_neutral=electron_count,
        estimated_kmesh=kmesh,
        laptop_profile=profile_label,
        laptop_feasible=feasible,
        backend_recommendation=backend,
        validation_errors=errors,
        validation_warnings=warnings,
        review_required=list(dict.fromkeys(review)),
        confidence=confidence,
    )
