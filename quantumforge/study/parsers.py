from __future__ import annotations

import ast
import math
import re
import shlex
from pathlib import Path
from typing import Callable

import numpy as np

from quantumforge.study.models import StructureData
from quantumforge.study.periodic import normalize_symbol


class StructureParseError(ValueError):
    pass


def _number(value: str) -> float:
    cleaned = value.strip().strip("'\"")
    cleaned = re.sub(r"\([^)]*\)$", "", cleaned)
    if cleaned in {".", "?", ""}:
        raise StructureParseError(f"Missing numeric value: {value!r}")
    return float(cleaned)


def _cell_from_parameters(a: float, b: float, c: float, alpha: float, beta: float, gamma: float) -> np.ndarray:
    ar, br, gr = map(math.radians, (alpha, beta, gamma))
    va = np.array([a, 0.0, 0.0])
    vb = np.array([b * math.cos(gr), b * math.sin(gr), 0.0])
    cx = c * math.cos(br)
    cy = c * (math.cos(ar) - math.cos(br) * math.cos(gr)) / max(math.sin(gr), 1e-14)
    cz2 = c * c - cx * cx - cy * cy
    vc = np.array([cx, cy, math.sqrt(max(cz2, 0.0))])
    return np.vstack([va, vb, vc])


def _safe_eval_expr(expr: str, x: float, y: float, z: float) -> float:
    tree = ast.parse(expr.replace(" ", ""), mode="eval")
    values = {"x": x, "y": y, "z": z}

    def visit(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return visit(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.Name) and node.id in values:
            return values[node.id]
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            val = visit(node.operand)
            return val if isinstance(node.op, ast.UAdd) else -val
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
            left, right = visit(node.left), visit(node.right)
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            return left / right
        raise StructureParseError(f"Unsupported symmetry expression: {expr!r}")

    return visit(tree)


def _apply_symmetry(symbols: list[str], frac: np.ndarray, occupancies: list[float], operations: list[str]) -> tuple[list[str], np.ndarray, list[float]]:
    if not operations:
        return symbols, frac, occupancies
    out_symbols: list[str] = []
    out_frac: list[list[float]] = []
    out_occ: list[float] = []
    seen: set[tuple[str, int, int, int]] = set()
    for symbol, point, occ in zip(symbols, frac, occupancies, strict=True):
        for operation in operations:
            parts = [part.strip() for part in operation.strip().strip("'\"").split(",")]
            if len(parts) != 3:
                continue
            transformed = np.mod([
                _safe_eval_expr(parts[0], *point),
                _safe_eval_expr(parts[1], *point),
                _safe_eval_expr(parts[2], *point),
            ], 1.0)
            key = (symbol, *(int(round(float(v) * 100000)) % 100000 for v in transformed))
            if key not in seen:
                seen.add(key)
                out_symbols.append(symbol)
                out_frac.append([float(v) for v in transformed])
                out_occ.append(float(occ))
    return out_symbols, np.asarray(out_frac, dtype=float), out_occ


def parse_cif(path: Path) -> StructureData:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    scalars: dict[str, str] = {}
    loops: list[tuple[list[str], list[list[str]]]] = []
    index = 0
    while index < len(lines):
        raw = lines[index].strip()
        if not raw or raw.startswith("#"):
            index += 1
            continue
        low = raw.lower()
        if low == "loop_":
            index += 1
            headers: list[str] = []
            while index < len(lines) and lines[index].strip().startswith("_"):
                headers.append(lines[index].strip().split()[0].lower())
                index += 1
            tokens: list[str] = []
            while index < len(lines):
                candidate = lines[index].strip()
                if not candidate or candidate.startswith("#"):
                    index += 1
                    continue
                candidate_low = candidate.lower()
                if candidate_low == "loop_" or candidate.startswith("_") or candidate_low.startswith("data_"):
                    break
                tokens.extend(shlex.split(candidate, comments=True, posix=True))
                index += 1
            if headers:
                width = len(headers)
                rows = [tokens[i:i + width] for i in range(0, len(tokens), width) if len(tokens[i:i + width]) == width]
                loops.append((headers, rows))
            continue
        if raw.startswith("_"):
            parts = shlex.split(raw, comments=True, posix=True)
            if len(parts) >= 2:
                scalars[parts[0].lower()] = " ".join(parts[1:])
            index += 1
            continue
        index += 1

    required = ["_cell_length_a", "_cell_length_b", "_cell_length_c"]
    if any(key not in scalars for key in required):
        raise StructureParseError("CIF is missing one or more cell lengths")
    cell = _cell_from_parameters(
        _number(scalars["_cell_length_a"]),
        _number(scalars["_cell_length_b"]),
        _number(scalars["_cell_length_c"]),
        _number(scalars.get("_cell_angle_alpha", "90")),
        _number(scalars.get("_cell_angle_beta", "90")),
        _number(scalars.get("_cell_angle_gamma", "90")),
    )

    symbols: list[str] = []
    frac_rows: list[list[float]] = []
    occupancies: list[float] = []
    symmetry_ops: list[str] = []
    for headers, rows in loops:
        header_map = {header: idx for idx, header in enumerate(headers)}
        sym_key = next((key for key in ("_space_group_symop_operation_xyz", "_symmetry_equiv_pos_as_xyz") if key in header_map), None)
        if sym_key:
            symmetry_ops.extend(row[header_map[sym_key]] for row in rows)
    for headers, rows in loops:
        header_map = {header: idx for idx, header in enumerate(headers)}
        x_key = "_atom_site_fract_x"
        y_key = "_atom_site_fract_y"
        z_key = "_atom_site_fract_z"
        if all(key in header_map for key in (x_key, y_key, z_key)):
            symbol_key = "_atom_site_type_symbol" if "_atom_site_type_symbol" in header_map else "_atom_site_label"
            if symbol_key not in header_map:
                continue
            for row in rows:
                symbols.append(normalize_symbol(row[header_map[symbol_key]]))
                frac_rows.append([
                    _number(row[header_map[x_key]]),
                    _number(row[header_map[y_key]]),
                    _number(row[header_map[z_key]]),
                ])
                occ_key = "_atom_site_occupancy"
                occupancies.append(_number(row[header_map[occ_key]]) if occ_key in header_map else 1.0)
            break
    if not symbols:
        raise StructureParseError("CIF contains no fractional atom-site loop")

    frac = np.mod(np.asarray(frac_rows, dtype=float), 1.0)
    symbols, frac, occupancies = _apply_symmetry(symbols, frac, occupancies, symmetry_ops)
    cart = frac @ cell
    warnings: list[str] = []
    if not symmetry_ops:
        warnings.append("No explicit symmetry-operation loop was found; atom sites were treated as a full unit cell.")
    if any(abs(value - 1.0) > 1e-6 for value in occupancies):
        warnings.append("Partial occupancies are present and require an explicit disorder or supercell model.")
    space_group = scalars.get("_space_group_name_h-m_alt") or scalars.get("_symmetry_space_group_name_h-m")
    return StructureData(
        source=str(path),
        format="cif",
        parser="quantumforge-cif",
        symbols=symbols,
        positions_angstrom=cart.tolist(),
        cell_angstrom=cell.tolist(),
        fractional_positions=frac.tolist(),
        pbc=(True, True, True),
        space_group=space_group,
        occupancies=occupancies,
        warnings=warnings,
    )


def parse_xyz(path: Path) -> StructureData:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    if not lines:
        raise StructureParseError("XYZ file is empty")
    try:
        count = int(lines[0].strip())
    except ValueError as exc:
        raise StructureParseError("XYZ first line must be an atom count") from exc
    records = lines[2:2 + count]
    if len(records) != count:
        raise StructureParseError("XYZ atom count does not match file contents")
    symbols: list[str] = []
    positions: list[list[float]] = []
    for record in records:
        fields = record.split()
        if len(fields) < 4:
            raise StructureParseError(f"Invalid XYZ atom line: {record!r}")
        symbols.append(normalize_symbol(fields[0]))
        positions.append([float(fields[1]), float(fields[2]), float(fields[3])])
    return StructureData(
        source=str(path),
        format="xyz",
        parser="quantumforge-xyz",
        symbols=symbols,
        positions_angstrom=positions,
        cell_angstrom=None,
        fractional_positions=None,
        pbc=(False, False, False),
        occupancies=[1.0] * count,
    )


def parse_poscar(path: Path) -> StructureData:
    lines = [line.strip() for line in path.read_text(encoding="utf-8", errors="replace").splitlines() if line.strip()]
    if len(lines) < 8:
        raise StructureParseError("POSCAR is too short")
    scale = float(lines[1])
    cell = np.asarray([[float(value) for value in lines[i].split()[:3]] for i in range(2, 5)], dtype=float) * scale
    symbols_line = lines[5].split()
    has_symbols = all(not token.replace("-", "").isdigit() for token in symbols_line)
    if has_symbols:
        symbols_unique = [normalize_symbol(token) for token in symbols_line]
        counts = [int(token) for token in lines[6].split()]
        cursor = 7
    else:
        counts = [int(token) for token in symbols_line]
        symbols_unique = [f"X{i + 1}" for i in range(len(counts))]
        cursor = 6
    if lines[cursor].lower().startswith("s"):
        cursor += 1
    coordinate_mode = lines[cursor].lower()
    cursor += 1
    total = sum(counts)
    records = lines[cursor:cursor + total]
    if len(records) != total:
        raise StructureParseError("POSCAR coordinate count does not match species counts")
    coords = np.asarray([[float(value) for value in record.split()[:3]] for record in records], dtype=float)
    if coordinate_mode.startswith("d"):
        frac = coords
        cart = frac @ cell
    else:
        cart = coords * scale
        frac = cart @ np.linalg.inv(cell)
    symbols = [symbol for symbol, count in zip(symbols_unique, counts, strict=True) for _ in range(count)]
    warnings = []
    if any(symbol.startswith("X") for symbol in symbols_unique):
        warnings.append("This VASP4-style POSCAR has no element symbols; chemistry-dependent inference is disabled.")
    return StructureData(
        source=str(path),
        format="poscar",
        parser="quantumforge-poscar",
        symbols=symbols,
        positions_angstrom=cart.tolist(),
        cell_angstrom=cell.tolist(),
        fractional_positions=np.mod(frac, 1.0).tolist(),
        pbc=(True, True, True),
        occupancies=[1.0] * total,
        warnings=warnings,
    )


def _parse_with_ase(path: Path) -> StructureData | None:
    try:
        from ase.io import read  # type: ignore
    except Exception:
        return None
    try:
        atoms = read(path)
    except Exception:
        return None
    cell = atoms.cell.array if atoms.cell.rank else None
    pbc = tuple(bool(value) for value in atoms.pbc)
    frac = atoms.get_scaled_positions(wrap=True).tolist() if cell is not None and any(pbc) else None
    return StructureData(
        source=str(path),
        format=path.suffix.lower().lstrip(".") or path.name.lower(),
        parser="ase",
        symbols=atoms.get_chemical_symbols(),
        positions_angstrom=atoms.get_positions().tolist(),
        cell_angstrom=cell.tolist() if cell is not None else None,
        fractional_positions=frac,
        pbc=pbc,
        occupancies=[1.0] * len(atoms),
    )


def read_structure(path: str | Path, prefer_ase: bool = True) -> StructureData:
    source = Path(path)
    if not source.exists():
        raise FileNotFoundError(source)
    if prefer_ase:
        parsed = _parse_with_ase(source)
        if parsed is not None:
            return parsed
    suffix = source.suffix.lower()
    name = source.name.lower()
    parsers: dict[str, Callable[[Path], StructureData]] = {
        ".cif": parse_cif,
        ".xyz": parse_xyz,
        ".extxyz": parse_xyz,
        ".vasp": parse_poscar,
        ".poscar": parse_poscar,
    }
    if name in {"poscar", "contcar"}:
        return parse_poscar(source)
    if suffix in parsers:
        return parsers[suffix](source)
    raise StructureParseError(
        f"Unsupported structure format for {source.name!r}. Install ASE for broader support or use CIF, XYZ, POSCAR, or .vasp."
    )
