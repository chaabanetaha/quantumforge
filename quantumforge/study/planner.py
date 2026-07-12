from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from quantumforge import __version__
from quantumforge.study.inspector import inspect_structure
from quantumforge.study.models import PlanStep, StudyPlan, StructureData
from quantumforge.study.periodic import INITIAL_MAGMOMS


def _step(
    step_id: str,
    title: str,
    purpose: str,
    backend: str,
    dependencies: list[str],
    parameters: dict[str, Any],
    outputs: list[str],
    validation: list[str],
    review_gate: str | None = None,
) -> PlanStep:
    return PlanStep(step_id, title, purpose, backend, dependencies, parameters, outputs, validation, review_gate=review_gate)


def _goal_flags(goal: str, likely_magnetic: bool) -> tuple[bool, bool, bool]:
    if goal == "auto":
        return True, True, likely_magnetic
    if goal == "full":
        return True, True, True
    return goal == "structural", goal == "electronic", goal == "magnetic"


def build_study_plan(
    structure: StructureData,
    goal: str = "auto",
    profile: str = "laptop",
    backend: str = "auto",
    output_directory: str | Path = "study",
) -> StudyPlan:
    inspection = inspect_structure(structure, profile=profile)
    selected_backend = inspection.backend_recommendation if backend == "auto" else backend
    source_hash = hashlib.sha256(Path(structure.source).read_bytes()).hexdigest()[:10]
    study_id = f"{inspection.reduced_formula.lower()}-{source_hash}"
    workflow: list[PlanStep] = []
    wants_structural, wants_electronic, wants_magnetic = _goal_flags(goal, inspection.likely_magnetic)
    assumptions = [
        "PBE is a starting functional, not a universal accuracy guarantee.",
        "The first calculation classifies metallicity; composition alone does not.",
        "All publication claims require numerical convergence and comparison with experiment or literature.",
        "Automatic decisions are starting hypotheses; review gates remain authoritative.",
    ]

    workflow.append(_step(
        "validate_structure", "Validate and standardize the structure",
        "Check cell, coordinates, overlaps, occupancies, composition, and dimensionality before expensive calculations.",
        "QuantumForge core", [],
        {"source": structure.source, "parser": structure.parser, "space_group_reported": structure.space_group},
        ["inspection.json", "standardized_structure.cif" if inspection.periodic_dimensions else "standardized.xyz"],
        ["no validation errors", "minimum distance is physically plausible", "occupancies are explicitly resolved"],
        review_gate="Resolve every item in inspection.review_required before publication.",
    ))

    if inspection.periodic_dimensions == 0:
        workflow.append(_step(
            "molecular_identity", "Confirm charge, multiplicity, and molecular identity",
            "Prevent silent use of an incorrect electron count or spin state.", selected_backend,
            ["validate_structure"],
            {"charge": "REVIEW", "spin_multiplicity": "REVIEW", "basis": "def2-SVP" if profile != "research" else "def2-TZVP"},
            ["molecule.yaml"],
            ["charge justified", "multiplicity justified", "geometry has no fragments unless intended"],
            review_gate="Student approval required for charge and multiplicity.",
        ))
        workflow.append(_step(
            "basis_convergence", "Converge basis and numerical thresholds",
            "Measure sensitivity of total energy, orbital gap, and forces to basis quality.", selected_backend,
            ["molecular_identity"],
            {"basis_sequence": ["def2-SVP", "def2-TZVP"], "xc": ["PBE", "PBE0"] if profile == "research" else ["PBE"]},
            ["basis_convergence.csv", "basis_convergence.png"],
            ["energy and geometry changes meet declared thresholds"],
        ))
        parent = "basis_convergence"
        if wants_structural or goal in {"auto", "full"}:
            workflow.append(_step(
                "geometry_optimization", "Optimize molecular geometry",
                "Obtain a stationary structure with the selected method.", selected_backend,
                [parent], {"force_threshold_eV_A": 0.03},
                ["optimized.xyz", "optimization.log"],
                ["maximum force below threshold", "no unintended bond breaking"],
            ))
            parent = "geometry_optimization"
        if wants_electronic or goal in {"auto", "full"}:
            workflow.append(_step(
                "electronic_structure", "Calculate orbitals, gap, and population analysis",
                "Characterize the converged molecular electronic state.", selected_backend,
                [parent], {"properties": ["HOMO", "LUMO", "gap", "dipole", "populations"]},
                ["electronic.json", "orbital_energies.csv"],
                ["SCF converged", "spin state stable"],
            ))
        if wants_magnetic:
            workflow.append(_step(
                "spin_state_scan", "Compare molecular spin states",
                "Avoid assuming a multiplicity from elemental composition alone.", selected_backend,
                [parent], {"multiplicities": "REVIEW", "same_geometry_for_vertical_comparison": True},
                ["spin_states.csv"], ["all states converged", "spin contamination reported"],
                review_gate="Choose chemically plausible multiplicities and distinguish vertical from adiabatic comparisons.",
            ))
        install_hint = "pip install 'quantumforge-laptop[chemistry]'"
    else:
        kmesh = inspection.estimated_kmesh or [1, 1, 1]
        magmoms = {element: INITIAL_MAGMOMS.get(element, 1.0) for element in inspection.magnetic_elements} if inspection.likely_magnetic else {}
        spin_pilot = inspection.likely_magnetic or wants_magnetic
        workflow.append(_step(
            "pilot_ground_state", "Run a low-cost ground-state classification",
            "Determine whether the material is metallic, insulating, magnetic, or electronically unstable before selecting downstream tasks.",
            selected_backend, ["validate_structure"],
            {
                "representation": "LCAO", "basis": "dzp", "xc": "PBE", "kmesh": kmesh,
                "spin_polarized": spin_pilot, "initial_magmoms_muB": magmoms or "REVIEW if spin-polarized",
                "smearing_eV": 0.10,
            },
            ["pilot.gpw", "pilot_summary.json", "pilot_dos.csv"],
            ["SCF converged", "electron count consistent", "magnetic solutions compared when applicable"],
            review_gate="Approve magnetic seeds and charge state before execution." if spin_pilot else None,
        ))
        workflow.append(_step(
            "numerical_convergence", "Converge basis, k-points, and smearing",
            "Separate numerical error from functional error.", selected_backend,
            ["pilot_ground_state"],
            {
                "kmesh_sequence": [
                    [max(1, value - 2) if value > 1 else 1 for value in kmesh],
                    kmesh,
                    [min(14, value + 2) if value > 1 else 1 for value in kmesh],
                ],
                "representations": ["LCAO-dzp", "PW-500eV"] if profile == "research" else ["LCAO-sz(dzp)", "LCAO-dzp"],
                "smearing_eV": [0.05, 0.10, 0.20],
                "energy_threshold_meV_atom": 2.0,
            },
            ["convergence.csv", "convergence.png", "selected_numerics.yaml"],
            ["energy converged", "forces converged", "gap or Fermi-level DOS converged"],
        ))
        workflow.append(_step(
            "relax_structure", "Relax internal coordinates and, when justified, the cell",
            "Remove large residual forces while preserving the intended phase and symmetry comparison.", selected_backend,
            ["numerical_convergence"],
            {"force_threshold_eV_A": 0.03, "cell_relaxation": "REVIEW", "symmetry_constraint": "REVIEW"},
            ["relaxed.cif", "relaxation.log"],
            ["forces below threshold", "stress reported", "phase identity retained or transition documented"],
            review_gate="Choose fixed-cell versus variable-cell relaxation based on the scientific question.",
        ))
        workflow.append(_step(
            "production_ground_state", "Calculate the production ground state",
            "Create the wavefunction-preserving restart used by all downstream analyses.", selected_backend,
            ["relax_structure"],
            {"xc": "PBE", "save_wavefunctions": True, "kmesh": kmesh},
            ["ground_state.gpw", "ground_state.json"],
            ["SCF convergence tighter than pilot", "restart reproducible", "total magnetic moment recorded"],
        ))

        if wants_electronic or goal in {"auto", "full"}:
            workflow.extend([
                _step(
                    "dos_pdos", "Calculate total and projected density of states",
                    "Resolve orbital contributions and classify the states at the band edges or Fermi level.", selected_backend,
                    ["production_ground_state"],
                    {"dense_kmesh_scale": 1.5, "broadening_eV": 0.08, "projections": "all chemically relevant shells"},
                    ["dos.csv", "pdos.csv", "dos_pdos.png"],
                    ["DOS normalization checked", "projection sum interpreted as approximate"],
                ),
                _step(
                    "band_structure", "Calculate a symmetry-aware band structure",
                    "Locate extrema and analyze dispersion along a standardized reciprocal-space path.", selected_backend,
                    ["production_ground_state"],
                    {"path": "auto from standardized cell", "fixed_density": True},
                    ["bands.csv", "band_structure.png"],
                    ["path labels verified", "metal/gap classification agrees with DOS"],
                ),
            ])

        if wants_structural or goal == "full":
            workflow.append(_step(
                "lattice_stability", "Assess lattice stability",
                "Check whether the relaxed phase is dynamically stable and identify soft structural modes.",
                "ASE phonons + selected backend", ["production_ground_state"],
                {"supercell": "REVIEW", "displacement_A": 0.01, "gamma_only_pilot": profile != "research"},
                ["phonons.json", "phonon_dispersion.png"],
                ["supercell convergence assessed", "imaginary modes distinguished from numerical noise"],
                review_gate="Full phonon dispersions may exceed laptop limits; approve the supercell and sampling strategy.",
            ))

        if wants_magnetic:
            workflow.extend([
                _step(
                    "magnetic_order_scan", "Enumerate and compare magnetic orderings",
                    "Avoid accepting the first converged magnetic state as the ground state.", selected_backend,
                    ["numerical_convergence"],
                    {"orderings": ["FM", "candidate AFM states"], "initial_magmoms_muB": magmoms or "REVIEW"},
                    ["magnetic_states.csv", "spin_density.cube"],
                    ["same numerical settings for all states", "metastable solutions documented"],
                    review_gate="Candidate AFM supercells must be chosen from crystal connectivity and literature.",
                ),
                _step(
                    "exchange_model_gate", "Parameterize a spin model only if justified",
                    "Map overdetermined magnetic energies or linear-response exchange constants to an Ising/Heisenberg model with uncertainty.",
                    "QuantumForge + research backend", ["magnetic_order_scan"],
                    {"minimum_configurations": "more than fitted parameters", "models": ["Ising", "Heisenberg"], "cross_validation": True},
                    ["exchange_parameters.json", "mapping_residuals.csv"],
                    ["fit residuals reported", "uncertainty propagated", "rigid-spin assumption tested"],
                    review_gate="Monte Carlo is blocked until exchange mapping passes validation.",
                ),
            ])

        if inspection.correlated_elements and (wants_electronic or wants_magnetic or goal in {"auto", "full"}):
            workflow.append(_step(
                "correlation_sensitivity", "Test correlation treatments",
                "Quantify whether PBE conclusions depend on DFT+U or a higher-level functional.", selected_backend,
                ["production_ground_state"],
                {"methods": ["PBE", "DFT+U scan"], "U_eV": "REVIEW", "double_counting": "document"},
                ["correlation_scan.csv", "correlation_comparison.png"],
                ["U values sourced or calculated", "no single fitted U presented as universal"],
                review_gate="Hubbard U cannot be inferred from the structure file and requires scientific approval.",
            ))
        if inspection.soc_recommended and (wants_electronic or wants_magnetic or goal in {"auto", "full"}):
            workflow.append(_step(
                "spin_orbit_coupling", "Assess spin–orbit coupling",
                "Measure SOC effects on bands, gaps, moments, and anisotropy.", selected_backend,
                ["production_ground_state"],
                {"soc": True, "noncollinear": "review", "magnetization_directions": ["x", "z"]},
                ["soc_comparison.csv", "anisotropy.json"],
                ["same converged basis and k-mesh", "energy differences resolved below target scale"],
                review_gate="Select physically meaningful magnetization directions.",
            ))
        install_hint = "pip install 'quantumforge-laptop[atoms]'  # add GPAW separately or use the perovskite/magnetism extra"

    return StudyPlan(
        schema_version="1.0",
        study_id=study_id,
        created_by=f"QuantumForge {__version__}",
        source_structure=structure.source,
        goal=goal,
        profile=profile,
        inspection=inspection,
        assumptions=assumptions,
        workflow=workflow,
        install_hint=install_hint,
        output_directory=str(output_directory),
    )
