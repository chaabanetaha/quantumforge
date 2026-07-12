from __future__ import annotations

from pathlib import Path

from quantumforge.study import build_study_plan, inspect_structure, read_structure, write_study


SRTIO3 = """data_SrTiO3
_cell_length_a 3.905
_cell_length_b 3.905
_cell_length_c 3.905
_cell_angle_alpha 90
_cell_angle_beta 90
_cell_angle_gamma 90
_symmetry_space_group_name_H-M 'P m -3 m'
loop_
_atom_site_label
_atom_site_type_symbol
_atom_site_fract_x
_atom_site_fract_y
_atom_site_fract_z
Sr1 Sr 0 0 0
Ti1 Ti 0.5 0.5 0.5
O1 O 0.5 0.5 0
O2 O 0.5 0 0.5
O3 O 0 0.5 0.5
"""


def _write(tmp_path: Path, name: str, content: str) -> Path:
    path = tmp_path / name
    path.write_text(content, encoding="utf-8")
    return path


def test_srtio3_study_is_perovskite_and_review_gated(tmp_path: Path):
    path = _write(tmp_path, "SrTiO3.cif", SRTIO3)
    structure = read_structure(path, prefer_ase=False)
    report = inspect_structure(structure)
    assert report.formula == "SrTiO3"
    assert report.periodic_dimensions == 3
    assert "ABO3 perovskite candidate" in report.material_family_hints
    assert report.backend_recommendation == "GPAW + ASE"
    assert report.estimated_kmesh is not None
    assert report.likely_magnetic is False
    assert "Ti" in report.correlated_elements

    plan = build_study_plan(structure, goal="auto", output_directory=tmp_path / "study")
    ids = {step.id for step in plan.workflow}
    assert {"pilot_ground_state", "dos_pdos", "band_structure", "correlation_sensitivity"} <= ids
    assert "magnetic_order_scan" not in ids
    assert any("Hubbard U" in item for item in report.review_required)


def test_goal_changes_periodic_workflow(tmp_path: Path):
    path = _write(tmp_path, "SrTiO3.cif", SRTIO3)
    structure = read_structure(path, prefer_ase=False)
    structural = build_study_plan(structure, goal="structural")
    electronic = build_study_plan(structure, goal="electronic")
    assert "lattice_stability" in {step.id for step in structural.workflow}
    assert "dos_pdos" not in {step.id for step in structural.workflow}
    assert "dos_pdos" in {step.id for step in electronic.workflow}
    assert "lattice_stability" not in {step.id for step in electronic.workflow}


def test_magnetic_goal_adds_exchange_gate(tmp_path: Path):
    fe = """data_Fe
_cell_length_a 2.866
_cell_length_b 2.866
_cell_length_c 2.866
_cell_angle_alpha 90
_cell_angle_beta 90
_cell_angle_gamma 90
loop_
_atom_site_type_symbol
_atom_site_fract_x
_atom_site_fract_y
_atom_site_fract_z
Fe 0 0 0
Fe 0.5 0.5 0.5
"""
    structure = read_structure(_write(tmp_path, "Fe.cif", fe), prefer_ase=False)
    plan = build_study_plan(structure, goal="magnetic")
    ids = {step.id for step in plan.workflow}
    assert plan.inspection.likely_magnetic
    assert {"magnetic_order_scan", "exchange_model_gate"} <= ids
    assert "dos_pdos" not in ids


def test_xyz_routes_to_molecular_workflow(tmp_path: Path):
    xyz = """3
water
O 0 0 0
H 0.757 0.586 0
H -0.757 0.586 0
"""
    structure = read_structure(_write(tmp_path, "water.xyz", xyz), prefer_ase=False)
    report = inspect_structure(structure)
    assert report.periodic_dimensions == 0
    assert report.backend_recommendation == "PySCF"
    plan = build_study_plan(structure, goal="electronic")
    ids = {step.id for step in plan.workflow}
    assert "electronic_structure" in ids
    assert "band_structure" not in ids


def test_symmetry_operations_expand_cif(tmp_path: Path):
    cif = """data_test
_cell_length_a 5
_cell_length_b 5
_cell_length_c 5
_cell_angle_alpha 90
_cell_angle_beta 90
_cell_angle_gamma 90
loop_
_symmetry_equiv_pos_as_xyz
'x,y,z'
'-x,-y,-z'
loop_
_atom_site_type_symbol
_atom_site_fract_x
_atom_site_fract_y
_atom_site_fract_z
Si 0.1 0.2 0.3
"""
    structure = read_structure(_write(tmp_path, "symmetry.cif", cif), prefer_ase=False)
    assert structure.atom_count == 2


def test_slab_vacuum_is_detected(tmp_path: Path):
    cif = """data_slab
_cell_length_a 3
_cell_length_b 3
_cell_length_c 20
_cell_angle_alpha 90
_cell_angle_beta 90
_cell_angle_gamma 90
loop_
_atom_site_type_symbol
_atom_site_fract_x
_atom_site_fract_y
_atom_site_fract_z
C 0 0 0.45
C 0.5 0.5 0.55
"""
    structure = read_structure(_write(tmp_path, "slab.cif", cif), prefer_ase=False)
    report = inspect_structure(structure)
    assert report.periodic_dimensions == 2
    assert report.estimated_kmesh[2] == 1
    assert any("vacuum" in item.lower() for item in report.validation_warnings)


def test_partial_occupancy_is_not_silently_accepted(tmp_path: Path):
    cif = """data_partial
_cell_length_a 4
_cell_length_b 4
_cell_length_c 4
_cell_angle_alpha 90
_cell_angle_beta 90
_cell_angle_gamma 90
loop_
_atom_site_type_symbol
_atom_site_fract_x
_atom_site_fract_y
_atom_site_fract_z
_atom_site_occupancy
Na 0 0 0 0.5
Cl 0.5 0.5 0.5 1.0
"""
    structure = read_structure(_write(tmp_path, "partial.cif", cif), prefer_ase=False)
    report = inspect_structure(structure)
    assert any("partial occupancies" in item.lower() for item in report.review_required)


def test_writer_creates_reproducible_bundle(tmp_path: Path):
    path = _write(tmp_path, "SrTiO3.cif", SRTIO3)
    structure = read_structure(path, prefer_ase=False)
    output = tmp_path / "generated"
    plan = build_study_plan(structure, output_directory=output)
    write_study(plan, structure, output)
    for name in ["study.yaml", "inspection.json", "PLAN.md", "run_study.py", "provenance.json", "SrTiO3.cif"]:
        assert (output / name).exists()
