from __future__ import annotations

import io
import math
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import matplotlib.pyplot as plt
import numpy as np

from quantumforge.study.models import StructureData
from quantumforge.study.periodic import ATOMIC_NUMBERS


# Periodic-table layout: (period, group). Lanthanides and actinides are shown
# on dedicated rows in the UI, but keep their conventional group-3 anchor.
PERIODIC_POSITIONS: dict[str, tuple[int, int]] = {
    "H": (1, 1), "He": (1, 18),
    "Li": (2, 1), "Be": (2, 2), "B": (2, 13), "C": (2, 14), "N": (2, 15), "O": (2, 16), "F": (2, 17), "Ne": (2, 18),
    "Na": (3, 1), "Mg": (3, 2), "Al": (3, 13), "Si": (3, 14), "P": (3, 15), "S": (3, 16), "Cl": (3, 17), "Ar": (3, 18),
    "K": (4, 1), "Ca": (4, 2), "Sc": (4, 3), "Ti": (4, 4), "V": (4, 5), "Cr": (4, 6), "Mn": (4, 7), "Fe": (4, 8), "Co": (4, 9), "Ni": (4, 10), "Cu": (4, 11), "Zn": (4, 12), "Ga": (4, 13), "Ge": (4, 14), "As": (4, 15), "Se": (4, 16), "Br": (4, 17), "Kr": (4, 18),
    "Rb": (5, 1), "Sr": (5, 2), "Y": (5, 3), "Zr": (5, 4), "Nb": (5, 5), "Mo": (5, 6), "Tc": (5, 7), "Ru": (5, 8), "Rh": (5, 9), "Pd": (5, 10), "Ag": (5, 11), "Cd": (5, 12), "In": (5, 13), "Sn": (5, 14), "Sb": (5, 15), "Te": (5, 16), "I": (5, 17), "Xe": (5, 18),
    "Cs": (6, 1), "Ba": (6, 2), "La": (6, 3), "Hf": (6, 4), "Ta": (6, 5), "W": (6, 6), "Re": (6, 7), "Os": (6, 8), "Ir": (6, 9), "Pt": (6, 10), "Au": (6, 11), "Hg": (6, 12), "Tl": (6, 13), "Pb": (6, 14), "Bi": (6, 15), "Po": (6, 16), "At": (6, 17), "Rn": (6, 18),
    "Fr": (7, 1), "Ra": (7, 2), "Ac": (7, 3), "Rf": (7, 4), "Db": (7, 5), "Sg": (7, 6), "Bh": (7, 7), "Hs": (7, 8), "Mt": (7, 9), "Ds": (7, 10), "Rg": (7, 11), "Cn": (7, 12), "Nh": (7, 13), "Fl": (7, 14), "Mc": (7, 15), "Lv": (7, 16), "Ts": (7, 17), "Og": (7, 18),
}

LANTHANIDES = ["La", "Ce", "Pr", "Nd", "Pm", "Sm", "Eu", "Gd", "Tb", "Dy", "Ho", "Er", "Tm", "Yb", "Lu"]
ACTINIDES = ["Ac", "Th", "Pa", "U", "Np", "Pu", "Am", "Cm", "Bk", "Cf", "Es", "Fm", "Md", "No", "Lr"]

ALKALI = {"Li", "Na", "K", "Rb", "Cs", "Fr"}
ALKALINE = {"Be", "Mg", "Ca", "Sr", "Ba", "Ra"}
HALOGENS = {"F", "Cl", "Br", "I", "At", "Ts"}
NOBLE = {"He", "Ne", "Ar", "Kr", "Xe", "Rn", "Og"}
METALLOIDS = {"B", "Si", "Ge", "As", "Sb", "Te", "Po"}
NONMETALS = {"H", "C", "N", "O", "P", "S", "Se"}
POST_TRANSITION = {"Al", "Ga", "In", "Sn", "Tl", "Pb", "Bi", "Nh", "Fl", "Mc", "Lv"}
TRANSITION = {
    "Sc", "Ti", "V", "Cr", "Mn", "Fe", "Co", "Ni", "Cu", "Zn",
    "Y", "Zr", "Nb", "Mo", "Tc", "Ru", "Rh", "Pd", "Ag", "Cd",
    "Hf", "Ta", "W", "Re", "Os", "Ir", "Pt", "Au", "Hg",
    "Rf", "Db", "Sg", "Bh", "Hs", "Mt", "Ds", "Rg", "Cn",
}

CATEGORY_COLORS = {
    "alkali": "#ff7675",
    "alkaline": "#fdcb6e",
    "transition": "#74b9ff",
    "post-transition": "#81ecec",
    "metalloid": "#55efc4",
    "nonmetal": "#a29bfe",
    "halogen": "#e17055",
    "noble": "#fab1a0",
    "lanthanide": "#ffeaa7",
    "actinide": "#fd79a8",
    "unknown": "#b2bec3",
}

# Approximate covalent radii in Å, used only to propose editable starting cell
# parameters. Missing values deliberately fall back to a conservative 1.40 Å.
COVALENT_RADII = {
    "H": 0.31, "He": 0.28, "Li": 1.28, "Be": 0.96, "B": 0.84,
    "C": 0.76, "N": 0.71, "O": 0.66, "F": 0.57, "Ne": 0.58,
    "Na": 1.66, "Mg": 1.41, "Al": 1.21, "Si": 1.11, "P": 1.07,
    "S": 1.05, "Cl": 1.02, "Ar": 1.06, "K": 2.03, "Ca": 1.76,
    "Sc": 1.70, "Ti": 1.60, "V": 1.53, "Cr": 1.39, "Mn": 1.39,
    "Fe": 1.32, "Co": 1.26, "Ni": 1.24, "Cu": 1.32, "Zn": 1.22,
    "Ga": 1.22, "Ge": 1.20, "As": 1.19, "Se": 1.20, "Br": 1.20,
    "Kr": 1.16, "Rb": 2.20, "Sr": 1.95, "Y": 1.90, "Zr": 1.75,
    "Nb": 1.64, "Mo": 1.54, "Tc": 1.47, "Ru": 1.46, "Rh": 1.42,
    "Pd": 1.39, "Ag": 1.45, "Cd": 1.44, "In": 1.42, "Sn": 1.39,
    "Sb": 1.39, "Te": 1.38, "I": 1.39, "Xe": 1.40, "Cs": 2.44,
    "Ba": 2.15, "La": 2.07, "Ce": 2.04, "Pr": 2.03, "Nd": 2.01,
    "Hf": 1.75, "Ta": 1.70, "W": 1.62, "Re": 1.51, "Os": 1.44,
    "Ir": 1.41, "Pt": 1.36, "Au": 1.36, "Hg": 1.32, "Tl": 1.45,
    "Pb": 1.46, "Bi": 1.48, "U": 1.96,
}


@dataclass(frozen=True, slots=True)
class Prototype:
    key: str
    name: str
    stoichiometry: str
    roles: tuple[str, ...]
    crystal_system: str
    space_group: str
    description: str


PROTOTYPES: tuple[Prototype, ...] = (
    Prototype("sc", "Simple cubic", "A", ("A",), "cubic", "Pm-3m (221)", "One atom per primitive cubic cell."),
    Prototype("bcc", "Body-centred cubic", "A", ("A",), "cubic", "Im-3m (229)", "Conventional two-atom BCC cell."),
    Prototype("fcc", "Face-centred cubic", "A", ("A",), "cubic", "Fm-3m (225)", "Conventional four-atom FCC cell."),
    Prototype("hcp", "Hexagonal close packed", "A", ("A",), "hexagonal", "P63/mmc (194)", "Two-atom HCP cell."),
    Prototype("diamond", "Diamond", "A", ("A",), "cubic", "Fd-3m (227)", "Conventional diamond cubic cell."),
    Prototype("rocksalt", "Rock salt", "AB", ("A", "B"), "cubic", "Fm-3m (225)", "Octahedrally coordinated binary crystal."),
    Prototype("cscl", "CsCl", "AB", ("A", "B"), "cubic", "Pm-3m (221)", "Eightfold-coordinated binary crystal."),
    Prototype("zincblende", "Zinc blende", "AB", ("A", "B"), "cubic", "F-43m (216)", "Tetrahedrally coordinated cubic binary crystal."),
    Prototype("wurtzite", "Wurtzite", "AB", ("A", "B"), "hexagonal", "P63mc (186)", "Tetrahedrally coordinated hexagonal binary crystal."),
    Prototype("nias", "NiAs type", "AB", ("A", "B"), "hexagonal", "P63/mmc (194)", "Hexagonal NiAs prototype, including MnAs."),
    Prototype("rutile", "Rutile", "AB2", ("A", "B"), "tetragonal", "P42/mnm (136)", "Six-atom rutile conventional cell."),
    Prototype("fluorite", "Fluorite", "AB2", ("A", "B"), "cubic", "Fm-3m (225)", "Fluorite AB2 conventional cell."),
    Prototype("perovskite", "Cubic perovskite", "ABX3", ("A", "B", "X"), "cubic", "Pm-3m (221)", "Five-atom cubic perovskite cell, including SrTiO3."),
)


def element_category(symbol: str) -> str:
    if symbol in LANTHANIDES:
        return "lanthanide"
    if symbol in ACTINIDES:
        return "actinide"
    if symbol in ALKALI:
        return "alkali"
    if symbol in ALKALINE:
        return "alkaline"
    if symbol in HALOGENS:
        return "halogen"
    if symbol in NOBLE:
        return "noble"
    if symbol in METALLOIDS:
        return "metalloid"
    if symbol in NONMETALS:
        return "nonmetal"
    if symbol in POST_TRANSITION:
        return "post-transition"
    if symbol in TRANSITION:
        return "transition"
    return "unknown"


def periodic_rows() -> list[list[str | None]]:
    rows: list[list[str | None]] = []
    for period in range(1, 8):
        row: list[str | None] = [None] * 18
        for symbol, (p, group) in PERIODIC_POSITIONS.items():
            if p == period:
                row[group - 1] = symbol
        rows.append(row)
    return rows


def available_prototypes(element_count: int) -> list[Prototype]:
    return [item for item in PROTOTYPES if len(item.roles) <= element_count]


def prototype_by_key(key: str) -> Prototype:
    for item in PROTOTYPES:
        if item.key == key:
            return item
    raise KeyError(key)


def _radius(symbol: str) -> float:
    return COVALENT_RADII.get(symbol, 1.40)


def suggested_lattice(prototype_key: str, role_symbols: dict[str, str]) -> dict[str, float]:
    a_symbol = role_symbols.get("A", "Si")
    b_symbol = role_symbols.get("B", a_symbol)
    x_symbol = role_symbols.get("X", "O")
    ra, rb, rx = _radius(a_symbol), _radius(b_symbol), _radius(x_symbol)
    if prototype_key == "sc":
        a = 2.15 * ra
        return {"a": a, "c": a}
    if prototype_key == "bcc":
        a = 4.0 * ra / math.sqrt(3.0)
        return {"a": a, "c": a}
    if prototype_key == "fcc":
        a = 2.0 * math.sqrt(2.0) * ra
        return {"a": a, "c": a}
    if prototype_key == "hcp":
        a = 2.0 * ra
        return {"a": a, "c": 1.633 * a}
    if prototype_key == "diamond":
        a = 8.0 * ra / math.sqrt(3.0)
        return {"a": a, "c": a}
    if prototype_key == "rocksalt":
        a = 2.0 * (ra + rb)
        return {"a": a, "c": a}
    if prototype_key == "cscl":
        a = 2.0 * (ra + rb) / math.sqrt(3.0)
        return {"a": a, "c": a}
    if prototype_key == "zincblende":
        a = 4.0 * (ra + rb) / math.sqrt(3.0)
        return {"a": a, "c": a}
    if prototype_key == "wurtzite":
        a = 1.62 * (ra + rb)
        return {"a": a, "c": 1.633 * a}
    if prototype_key == "nias":
        a = 1.45 * (ra + rb)
        return {"a": a, "c": 1.54 * a}
    if prototype_key == "rutile":
        a = 1.55 * (ra + rb)
        return {"a": a, "c": 0.645 * a}
    if prototype_key == "fluorite":
        a = 2.30 * (ra + rb)
        return {"a": a, "c": a}
    if prototype_key == "perovskite":
        a = 2.0 * (rb + rx)
        return {"a": a, "c": a}
    return {"a": 4.0, "c": 4.0}


def _cell_cubic(a: float) -> np.ndarray:
    return np.diag([a, a, a])


def _cell_hexagonal(a: float, c: float) -> np.ndarray:
    return np.asarray([
        [a, 0.0, 0.0],
        [-0.5 * a, math.sqrt(3.0) * 0.5 * a, 0.0],
        [0.0, 0.0, c],
    ])


def _cell_tetragonal(a: float, c: float) -> np.ndarray:
    return np.diag([a, a, c])


def _fcc_positions() -> list[tuple[float, float, float]]:
    return [(0, 0, 0), (0, 0.5, 0.5), (0.5, 0, 0.5), (0.5, 0.5, 0)]


def build_structure(
    prototype_key: str,
    role_symbols: dict[str, str],
    a: float,
    c: float | None = None,
    source: str = "generated.cif",
) -> StructureData:
    prototype = prototype_by_key(prototype_key)
    c = float(c if c is not None else a)
    symbols: list[str] = []
    frac: list[tuple[float, float, float]] = []

    A = role_symbols.get("A", "Si")
    B = role_symbols.get("B", A)
    X = role_symbols.get("X", "O")

    if prototype.crystal_system == "hexagonal":
        cell = _cell_hexagonal(a, c)
    elif prototype.crystal_system == "tetragonal":
        cell = _cell_tetragonal(a, c)
    else:
        cell = _cell_cubic(a)

    if prototype_key == "sc":
        symbols, frac = [A], [(0, 0, 0)]
    elif prototype_key == "bcc":
        symbols, frac = [A, A], [(0, 0, 0), (0.5, 0.5, 0.5)]
    elif prototype_key == "fcc":
        frac = _fcc_positions()
        symbols = [A] * len(frac)
    elif prototype_key == "hcp":
        symbols, frac = [A, A], [(0, 0, 0), (2/3, 1/3, 0.5)]
    elif prototype_key == "diamond":
        base = _fcc_positions()
        frac = base + [tuple((np.asarray(p) + 0.25) % 1.0) for p in base]
        symbols = [A] * len(frac)
    elif prototype_key == "rocksalt":
        base = _fcc_positions()
        frac = base + [tuple((np.asarray(p) + np.asarray([0.5, 0.0, 0.0])) % 1.0) for p in base]
        symbols = [A] * 4 + [B] * 4
    elif prototype_key == "cscl":
        symbols, frac = [A, B], [(0, 0, 0), (0.5, 0.5, 0.5)]
    elif prototype_key == "zincblende":
        base = _fcc_positions()
        frac = base + [tuple((np.asarray(p) + 0.25) % 1.0) for p in base]
        symbols = [A] * 4 + [B] * 4
    elif prototype_key == "wurtzite":
        u = 3.0 / 8.0
        symbols = [A, A, B, B]
        frac = [(0, 0, 0), (2/3, 1/3, 0.5), (0, 0, u), (2/3, 1/3, (0.5 + u) % 1.0)]
    elif prototype_key == "nias":
        symbols = [A, A, B, B]
        frac = [(0, 0, 0), (0, 0, 0.5), (1/3, 2/3, 0.25), (2/3, 1/3, 0.75)]
    elif prototype_key == "rutile":
        u = 0.305
        symbols = [A, A, B, B, B, B]
        frac = [
            (0, 0, 0), (0.5, 0.5, 0.5),
            (u, u, 0), ((1-u) % 1, (1-u) % 1, 0),
            ((0.5+u) % 1, (0.5-u) % 1, 0.5),
            ((0.5-u) % 1, (0.5+u) % 1, 0.5),
        ]
    elif prototype_key == "fluorite":
        cations = _fcc_positions()
        anions = [(x, y, z) for x in (0.25, 0.75) for y in (0.25, 0.75) for z in (0.25, 0.75)]
        symbols = [A] * 4 + [B] * 8
        frac = cations + anions
    elif prototype_key == "perovskite":
        symbols = [A, B, X, X, X]
        frac = [(0, 0, 0), (0.5, 0.5, 0.5), (0.5, 0.5, 0), (0.5, 0, 0.5), (0, 0.5, 0.5)]
    else:
        raise ValueError(f"Unsupported prototype: {prototype_key}")

    frac_array = np.mod(np.asarray(frac, dtype=float), 1.0)
    cart = frac_array @ cell
    return StructureData(
        source=source,
        format="cif",
        parser="quantumforge-material-builder",
        symbols=symbols,
        positions_angstrom=cart.tolist(),
        cell_angstrom=cell.tolist(),
        fractional_positions=frac_array.tolist(),
        pbc=(True, True, True),
        space_group=prototype.space_group,
        occupancies=[1.0] * len(symbols),
        warnings=["Lattice parameters are editable starting estimates; converge or obtain them from experiment before publication."],
    )



def _site_roles_for_prototype(prototype_key: str) -> list[str]:
    """Return the crystallographic role for each generated atomic site.

    The ordering exactly follows :func:`build_structure`, so the UI can show
    every atom (not only the distinct A/B/X role selectors) with editable
    fractional coordinates.
    """
    mapping: dict[str, list[str]] = {
        "sc": ["A"],
        "bcc": ["A", "A"],
        "fcc": ["A"] * 4,
        "hcp": ["A"] * 2,
        "diamond": ["A"] * 8,
        "rocksalt": ["A"] * 4 + ["B"] * 4,
        "cscl": ["A", "B"],
        "zincblende": ["A"] * 4 + ["B"] * 4,
        "wurtzite": ["A", "A", "B", "B"],
        "nias": ["A", "A", "B", "B"],
        "rutile": ["A", "A"] + ["B"] * 4,
        "fluorite": ["A"] * 4 + ["B"] * 8,
        "perovskite": ["A", "B", "X", "X", "X"],
    }
    try:
        return list(mapping[prototype_key])
    except KeyError as exc:
        raise ValueError(f"Unsupported prototype: {prototype_key}") from exc


def editable_site_rows(
    prototype_key: str,
    role_symbols: dict[str, str],
    a: float,
    c: float | None = None,
) -> list[dict[str, object]]:
    """Return one editable row for every atom in a prototype cell."""
    structure = build_structure(prototype_key, role_symbols, a=a, c=c)
    if structure.fractional_positions is None:
        raise ValueError("Prototype structure has no fractional coordinates")
    roles = _site_roles_for_prototype(prototype_key)
    if len(roles) != structure.atom_count:
        raise RuntimeError("Prototype role metadata does not match generated sites")

    counters: Counter[str] = Counter()
    rows: list[dict[str, object]] = []
    for index, (role, symbol, point, occ) in enumerate(
        zip(
            roles,
            structure.symbols,
            structure.fractional_positions,
            structure.occupancies,
            strict=True,
        ),
        start=1,
    ):
        counters[role] += 1
        rows.append(
            {
                "site": f"{role}{counters[role]}",
                "role": role,
                "element": symbol,
                "x": float(point[0]),
                "y": float(point[1]),
                "z": float(point[2]),
                "occupancy": float(occ),
            }
        )
    return rows


def build_structure_from_sites(
    prototype_key: str,
    role_symbols: dict[str, str],
    a: float,
    c: float | None,
    site_rows: Iterable[dict[str, object]],
    source: str = "generated.cif",
) -> StructureData:
    """Build a prototype cell from an explicit editable site table.

    Fractional coordinates are wrapped into [0, 1). Occupancies must be in
    (0, 1]. Site labels and roles are metadata only; the element and x/y/z
    values determine the generated structure.
    """
    base = build_structure(prototype_key, role_symbols, a=a, c=c, source=source)
    if base.cell_angstrom is None:
        raise ValueError("A periodic cell is required")

    symbols: list[str] = []
    frac: list[list[float]] = []
    occupancies: list[float] = []
    for row_number, row in enumerate(site_rows, start=1):
        symbol = str(row.get("element", "")).strip()
        if symbol not in ATOMIC_NUMBERS:
            raise ValueError(f"Row {row_number}: unknown element '{symbol}'")
        try:
            point = [float(row[name]) for name in ("x", "y", "z")]
            occupancy = float(row.get("occupancy", 1.0))
        except (TypeError, ValueError, KeyError) as exc:
            raise ValueError(f"Row {row_number}: invalid coordinate or occupancy") from exc
        if not all(math.isfinite(value) for value in point):
            raise ValueError(f"Row {row_number}: coordinates must be finite")
        if not (0.0 < occupancy <= 1.0):
            raise ValueError(f"Row {row_number}: occupancy must satisfy 0 < occupancy <= 1")
        symbols.append(symbol)
        frac.append(point)
        occupancies.append(occupancy)

    if not symbols:
        raise ValueError("At least one crystallographic site is required")

    frac_array = np.mod(np.asarray(frac, dtype=float), 1.0)
    cell = np.asarray(base.cell_angstrom, dtype=float)
    cart = frac_array @ cell
    warnings = list(base.warnings)
    warnings.append(
        "Atomic fractional coordinates were edited in Material Studio; verify symmetry and Wyckoff constraints before scientific use."
    )
    return StructureData(
        source=source,
        format="cif",
        parser="quantumforge-material-builder-site-editor",
        symbols=symbols,
        positions_angstrom=cart.tolist(),
        cell_angstrom=cell.tolist(),
        fractional_positions=frac_array.tolist(),
        pbc=(True, True, True),
        space_group=base.space_group,
        occupancies=occupancies,
        warnings=warnings,
    )

def formula(structure: StructureData) -> str:
    counts = Counter(structure.symbols)
    order: list[str] = []
    for symbol in structure.symbols:
        if symbol not in order:
            order.append(symbol)
    return "".join(symbol + (str(counts[symbol]) if counts[symbol] != 1 else "") for symbol in order)


def structure_to_cif(structure: StructureData, data_name: str | None = None) -> str:
    if structure.cell_angstrom is None or structure.fractional_positions is None:
        raise ValueError("CIF export requires a periodic cell and fractional coordinates")
    cell = np.asarray(structure.cell_angstrom, dtype=float)
    lengths = [float(np.linalg.norm(v)) for v in cell]

    def angle(v1: np.ndarray, v2: np.ndarray) -> float:
        cosine = np.dot(v1, v2) / max(np.linalg.norm(v1) * np.linalg.norm(v2), 1e-14)
        return math.degrees(math.acos(float(np.clip(cosine, -1.0, 1.0))))

    alpha = angle(cell[1], cell[2])
    beta = angle(cell[0], cell[2])
    gamma = angle(cell[0], cell[1])
    name = data_name or formula(structure)
    lines = [
        f"data_{name}",
        "_audit_creation_method 'QuantumForge Material Builder'",
        f"_chemical_formula_sum '{formula(structure)}'",
        f"_cell_length_a {lengths[0]:.8f}",
        f"_cell_length_b {lengths[1]:.8f}",
        f"_cell_length_c {lengths[2]:.8f}",
        f"_cell_angle_alpha {alpha:.8f}",
        f"_cell_angle_beta {beta:.8f}",
        f"_cell_angle_gamma {gamma:.8f}",
    ]
    if structure.space_group:
        symbol = structure.space_group.split("(")[0].strip()
        lines.append(f"_space_group_name_H-M_alt '{symbol}'")
    lines += [
        "loop_",
        "_atom_site_label",
        "_atom_site_type_symbol",
        "_atom_site_fract_x",
        "_atom_site_fract_y",
        "_atom_site_fract_z",
        "_atom_site_occupancy",
    ]
    counters: Counter[str] = Counter()
    for symbol, point, occ in zip(structure.symbols, structure.fractional_positions, structure.occupancies, strict=True):
        counters[symbol] += 1
        lines.append(
            f"{symbol}{counters[symbol]} {symbol} {point[0]:.10f} {point[1]:.10f} {point[2]:.10f} {occ:.6f}"
        )
    return "\n".join(lines) + "\n"


def structure_from_upload(filename: str, payload: bytes) -> StructureData:
    from quantumforge.study.parsers import read_structure
    import tempfile

    suffix = Path(filename).suffix or ".cif"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as handle:
        handle.write(payload)
        temp_path = Path(handle.name)
    try:
        structure = read_structure(temp_path)
        structure.source = filename
        return structure
    finally:
        temp_path.unlink(missing_ok=True)


def write_structure_temp(structure: StructureData, directory: str | Path) -> Path:
    target_dir = Path(directory)
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / f"{formula(structure)}.cif"
    target.write_text(structure_to_cif(structure), encoding="utf-8")
    structure.source = str(target)
    return target


def structure_figure(structure: StructureData):
    positions = np.asarray(structure.positions_angstrom, dtype=float)
    cell = np.asarray(structure.cell_angstrom, dtype=float) if structure.cell_angstrom is not None else None
    fig = plt.figure(figsize=(7.0, 5.8))
    ax = fig.add_subplot(111, projection="3d")
    unique = list(dict.fromkeys(structure.symbols))
    cmap = plt.get_cmap("tab20")
    for index, symbol in enumerate(unique):
        mask = np.asarray([item == symbol for item in structure.symbols])
        pts = positions[mask]
        ax.scatter(pts[:, 0], pts[:, 1], pts[:, 2], s=120, label=symbol, color=cmap(index % 20), edgecolors="black", linewidths=0.5)

    if cell is not None:
        origin = np.zeros(3)
        vertices = [origin, cell[0], cell[1], cell[2], cell[0] + cell[1], cell[0] + cell[2], cell[1] + cell[2], cell.sum(axis=0)]
        edges = [(0,1),(0,2),(0,3),(1,4),(1,5),(2,4),(2,6),(3,5),(3,6),(4,7),(5,7),(6,7)]
        for i, j in edges:
            p, q = vertices[i], vertices[j]
            ax.plot([p[0], q[0]], [p[1], q[1]], [p[2], q[2]], color="gray", linewidth=0.8)

    ax.set_xlabel("x (Å)")
    ax.set_ylabel("y (Å)")
    ax.set_zlabel("z (Å)")
    ax.set_title(f"{formula(structure)} — {structure.space_group or 'uploaded structure'}")
    ax.legend(loc="upper right")
    ax.set_box_aspect((1, 1, 1))
    fig.tight_layout()
    return fig


def periodic_table_html(selected: Iterable[str]) -> str:
    selected_set = set(selected)
    cells: list[str] = []
    rows = periodic_rows()
    for row_index, row in enumerate(rows, start=1):
        for group, symbol in enumerate(row, start=1):
            if symbol is None:
                continue
            category = element_category(symbol)
            color = CATEGORY_COLORS[category]
            active = "selected" if symbol in selected_set else ""
            cells.append(
                f'<div class="qf-element {active}" style="grid-row:{row_index};grid-column:{group};border-color:{color};" title="{symbol} — Z={ATOMIC_NUMBERS[symbol]}"><b>{symbol}</b><small>{ATOMIC_NUMBERS[symbol]}</small></div>'
            )
    for offset, symbol in enumerate(LANTHANIDES, start=3):
        active = "selected" if symbol in selected_set else ""
        cells.append(f'<div class="qf-element {active}" style="grid-row:9;grid-column:{offset};border-color:{CATEGORY_COLORS["lanthanide"]};"><b>{symbol}</b><small>{ATOMIC_NUMBERS[symbol]}</small></div>')
    for offset, symbol in enumerate(ACTINIDES, start=3):
        active = "selected" if symbol in selected_set else ""
        cells.append(f'<div class="qf-element {active}" style="grid-row:10;grid-column:{offset};border-color:{CATEGORY_COLORS["actinide"]};"><b>{symbol}</b><small>{ATOMIC_NUMBERS[symbol]}</small></div>')
    return """
    <style>
    .qf-periodic {display:grid;grid-template-columns:repeat(18,minmax(28px,1fr));grid-template-rows:repeat(10,44px);gap:4px;margin:.4rem 0 1rem 0;}
    .qf-element {border:2px solid;border-radius:7px;padding:3px;text-align:center;background:rgba(30,41,59,.72);color:#f8fafc;line-height:1.0;box-shadow:0 1px 3px rgba(0,0,0,.22);}
    .qf-element small {display:block;font-size:9px;opacity:.75;margin-top:3px;}
    .qf-element.selected {background:linear-gradient(135deg,#06b6d4,#2563eb);border-color:#fff!important;box-shadow:0 0 12px rgba(34,211,238,.75);transform:translateY(-1px);}
    @media(max-width:900px){.qf-periodic{grid-template-columns:repeat(18,32px);overflow-x:auto;}.qf-element{font-size:10px;}}
    </style>
    <div class="qf-periodic">""" + "".join(cells) + "</div>"



EMT_SUPPORTED_ELEMENTS = {"H", "C", "N", "O", "Al", "Ni", "Cu", "Pd", "Ag", "Pt", "Au"}


def emt_unsupported_elements(structure: StructureData) -> list[str]:
    """Return selected elements that ASE EMT cannot represent."""
    return sorted(set(structure.symbols) - EMT_SUPPORTED_ELEMENTS)

def atoms_from_structure(structure: StructureData):
    try:
        from ase import Atoms  # type: ignore
    except Exception as exc:
        raise RuntimeError("ASE is required for backend execution: pip install 'quantumforge-laptop[atoms]'") from exc
    return Atoms(
        symbols=structure.symbols,
        positions=structure.positions_angstrom,
        cell=structure.cell_angstrom,
        pbc=structure.pbc,
    )


def run_emt_preview(structure: StructureData) -> dict[str, object]:
    """Run ASE EMT only where the calculator declares support.

    EMT is exposed as a clearly labelled numerical smoke test. It is not a
    general-purpose electronic-structure method and must never be used as a
    publication reference for arbitrary compounds.
    """
    try:
        from ase.calculators.emt import EMT  # type: ignore
    except Exception as exc:
        raise RuntimeError("ASE is required for EMT preview: pip install 'quantumforge-laptop[atoms]'") from exc
    unsupported = emt_unsupported_elements(structure)
    if unsupported:
        raise ValueError("ASE EMT does not support these selected elements: " + ", ".join(unsupported))
    atoms = atoms_from_structure(structure)
    atoms.calc = EMT()
    energy = float(atoms.get_potential_energy())
    forces = np.asarray(atoms.get_forces(), dtype=float)
    return {
        "result_class": "backend demonstration",
        "backend": "ASE EMT",
        "energy_eV_cell": energy,
        "energy_eV_atom": energy / max(len(atoms), 1),
        "max_force_eV_A": float(np.max(np.linalg.norm(forces, axis=1))) if len(forces) else 0.0,
        "warning": "EMT is a limited empirical calculator used here only to verify the structure-to-calculator pipeline.",
    }


def run_gpaw_pilot(
    structure: StructureData,
    output_directory: str | Path,
    xc: str = "PBE",
    kmesh: tuple[int, int, int] = (2, 2, 2),
    spin_polarized: bool = False,
    initial_magmoms: dict[str, float] | None = None,
) -> dict[str, object]:
    try:
        from gpaw import GPAW, FermiDirac  # type: ignore
    except Exception as exc:
        raise RuntimeError("GPAW is not installed or configured. Follow the GPAW installation guide or use WSL/Linux.") from exc
    atoms = atoms_from_structure(structure)
    if spin_polarized:
        moments = [float((initial_magmoms or {}).get(symbol, 1.0)) for symbol in structure.symbols]
        atoms.set_initial_magnetic_moments(moments)
    output = Path(output_directory)
    output.mkdir(parents=True, exist_ok=True)
    txt = output / "gpaw-pilot.txt"
    calc = GPAW(
        mode="lcao",
        basis="sz(dzp)",
        xc=xc,
        kpts={"size": tuple(int(v) for v in kmesh), "gamma": True},
        occupations=FermiDirac(0.10),
        spinpol=bool(spin_polarized),
        convergence={"energy": 0.005},
        maxiter=100,
        txt=str(txt),
    )
    atoms.calc = calc
    energy = float(atoms.get_potential_energy())
    forces = np.asarray(atoms.get_forces(), dtype=float)
    moments = atoms.get_magnetic_moments().tolist() if spin_polarized else []
    calc.write(str(output / "ground_state.gpw"), mode="all")
    result: dict[str, object] = {
        "result_class": "pilot backend calculation",
        "backend": "GPAW PAW-PBE LCAO",
        "energy_eV_cell": energy,
        "energy_eV_atom": energy / max(len(atoms), 1),
        "max_force_eV_A": float(np.max(np.linalg.norm(forces, axis=1))) if len(forces) else 0.0,
        "kmesh": list(kmesh),
        "xc": xc,
        "spin_polarized": bool(spin_polarized),
        "magnetic_moments_muB": moments,
        "output_directory": str(output),
        "warning": "This is a coarse pilot calculation. Converge basis, k-points, smearing, cell, and magnetic order before scientific use.",
    }
    try:
        result["fermi_level_eV"] = float(calc.get_fermi_level())
    except Exception:
        pass
    return result


def execution_bundle(structure: StructureData, plan_payload: dict[str, object] | None = None) -> bytes:
    import json
    import zipfile
    import yaml

    cif_text = structure_to_cif(structure)
    config = {
        "material": {"formula": formula(structure), "structure": "material.cif"},
        "calculator": {
            "backend": "gpaw",
            "mode": "lcao",
            "basis": "dzp",
            "xc": "PBE",
            "kmesh": [2, 2, 2],
            "smearing_eV": 0.1,
        },
        "scientific_review": {
            "lattice_parameters_confirmed": False,
            "magnetic_order_confirmed": False,
            "hubbard_u_eV": "REVIEW",
        },
    }
    runner = '''from pathlib import Path
from ase.io import read
from gpaw import GPAW, FermiDirac

atoms = read("material.cif")
calc = GPAW(
    mode="lcao",
    basis="dzp",
    xc="PBE",
    kpts={"size": (2, 2, 2), "gamma": True},
    occupations=FermiDirac(0.1),
    txt="gpaw.txt",
)
atoms.calc = calc
energy = atoms.get_potential_energy()
calc.write("ground_state.gpw", mode="all")
print(f"Total energy: {energy:.8f} eV")
print("WARNING: converge all numerical settings before publication.")
'''
    readme = f'''# QuantumForge execution bundle: {formula(structure)}

1. Review `study.yaml` and `calculation.yaml`.
2. Install the research backend in Linux/WSL according to GPAW documentation.
3. Start with `python run_gpaw.py`.
4. Treat the output as a pilot until cutoff/basis, k-point, smearing, structure, and magnetic-order convergence are demonstrated.
'''
    memory = io.BytesIO()
    with zipfile.ZipFile(memory, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("material.cif", cif_text)
        archive.writestr("calculation.yaml", yaml.safe_dump(config, sort_keys=False))
        archive.writestr("run_gpaw.py", runner)
        archive.writestr("README.md", readme)
        if plan_payload is not None:
            archive.writestr("study.yaml", yaml.safe_dump(plan_payload, sort_keys=False, allow_unicode=True))
            archive.writestr("study.json", json.dumps(plan_payload, indent=2))
    return memory.getvalue()
