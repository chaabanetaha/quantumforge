from __future__ import annotations

import io
import zipfile
from pathlib import Path

from quantumforge.study.parsers import parse_cif
from quantumforge.ui.material_builder import (
    available_prototypes,
    build_structure,
    build_structure_from_sites,
    editable_site_rows,
    execution_bundle,
    formula,
    structure_to_cif,
    suggested_lattice,
)


def test_periodic_prototype_filtering() -> None:
    assert any(item.key == "fcc" for item in available_prototypes(1))
    assert any(item.key == "nias" for item in available_prototypes(2))
    assert any(item.key == "perovskite" for item in available_prototypes(3))
    assert not any(item.key == "perovskite" for item in available_prototypes(2))


def test_build_srtio3_and_cif_roundtrip(tmp_path: Path) -> None:
    structure = build_structure(
        "perovskite",
        {"A": "Sr", "B": "Ti", "X": "O"},
        a=3.905,
        c=3.905,
    )
    assert formula(structure) == "SrTiO3"
    assert structure.atom_count == 5
    target = tmp_path / "SrTiO3.cif"
    target.write_text(structure_to_cif(structure), encoding="utf-8")
    parsed = parse_cif(target)
    assert parsed.symbols.count("O") == 3
    assert len(parsed.symbols) == 5


def test_build_mnas_nias() -> None:
    structure = build_structure("nias", {"A": "Mn", "B": "As"}, a=3.724, c=5.713)
    assert formula(structure) == "Mn2As2"
    assert structure.atom_count == 4
    assert structure.space_group.startswith("P63/mmc")


def test_suggested_lattice_is_positive() -> None:
    values = suggested_lattice("perovskite", {"A": "Sr", "B": "Ti", "X": "O"})
    assert values["a"] > 2.0
    assert values["c"] > 2.0


def test_execution_bundle_contains_reproducible_inputs() -> None:
    structure = build_structure("bcc", {"A": "Fe"}, a=2.87, c=2.87)
    payload = execution_bundle(structure, {"study_id": "fe-test", "workflow": []})
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        names = set(archive.namelist())
    assert {"material.cif", "calculation.yaml", "run_gpaw.py", "README.md", "study.yaml"} <= names


def test_perovskite_editor_exposes_every_component() -> None:
    rows = editable_site_rows(
        "perovskite",
        {"A": "Sr", "B": "Ti", "X": "O"},
        a=3.905,
        c=3.905,
    )
    assert [row["site"] for row in rows] == ["A1", "B1", "X1", "X2", "X3"]
    assert [row["element"] for row in rows] == ["Sr", "Ti", "O", "O", "O"]
    assert rows[1]["x"] == 0.5
    assert rows[2]["z"] == 0.0


def test_build_structure_from_edited_sites() -> None:
    rows = editable_site_rows(
        "nias", {"A": "Mn", "B": "As"}, a=3.724, c=5.713
    )
    rows[2]["z"] = 0.30
    structure = build_structure_from_sites(
        "nias",
        {"A": "Mn", "B": "As"},
        a=3.724,
        c=5.713,
        site_rows=rows,
    )
    assert structure.atom_count == 4
    assert structure.fractional_positions is not None
    assert abs(structure.fractional_positions[2][2] - 0.30) < 1e-12
    assert structure.parser.endswith("site-editor")


def test_emt_preflight_rejects_mnas_before_execution() -> None:
    from quantumforge.ui.material_builder import emt_unsupported_elements

    structure = build_structure("nias", {"A": "Mn", "B": "As"}, a=3.724, c=5.713)
    assert emt_unsupported_elements(structure) == ["As", "Mn"]
