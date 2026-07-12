from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class StructureData:
    source: str
    format: str
    parser: str
    symbols: list[str]
    positions_angstrom: list[list[float]]
    cell_angstrom: list[list[float]] | None
    fractional_positions: list[list[float]] | None
    pbc: tuple[bool, bool, bool]
    space_group: str | None = None
    occupancies: list[float] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def atom_count(self) -> int:
        return len(self.symbols)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class InspectionReport:
    formula: str
    reduced_formula: str
    composition: dict[str, int]
    atom_count: int
    periodic_dimensions: int
    dimensionality_label: str
    cell_volume_angstrom3: float | None
    minimum_distance_angstrom: float | None
    likely_magnetic: bool
    magnetic_elements: list[str]
    correlated_elements: list[str]
    soc_recommended: bool
    soc_elements: list[str]
    material_family_hints: list[str]
    electron_count_neutral: int | None
    estimated_kmesh: list[int] | None
    laptop_profile: str
    laptop_feasible: bool
    backend_recommendation: str
    validation_errors: list[str]
    validation_warnings: list[str]
    review_required: list[str]
    confidence: dict[str, float]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class PlanStep:
    id: str
    title: str
    purpose: str
    backend: str
    dependencies: list[str]
    parameters: dict[str, Any]
    outputs: list[str]
    validation: list[str]
    execution: str = "planned"
    review_gate: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class StudyPlan:
    schema_version: str
    study_id: str
    created_by: str
    source_structure: str
    goal: str
    profile: str
    inspection: InspectionReport
    assumptions: list[str]
    workflow: list[PlanStep]
    install_hint: str
    output_directory: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "study_id": self.study_id,
            "created_by": self.created_by,
            "source_structure": self.source_structure,
            "goal": self.goal,
            "profile": self.profile,
            "inspection": self.inspection.to_dict(),
            "assumptions": self.assumptions,
            "workflow": [step.to_dict() for step in self.workflow],
            "install_hint": self.install_hint,
            "output_directory": self.output_directory,
        }

    @property
    def path(self) -> Path:
        return Path(self.output_directory)
