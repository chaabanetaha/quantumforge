from __future__ import annotations

import json
import shutil
from pathlib import Path

import yaml

from quantumforge.provenance import build_provenance
from quantumforge.study.models import StructureData, StudyPlan


def _markdown(plan: StudyPlan) -> str:
    report = plan.inspection
    lines = [
        f"# QuantumForge study plan: {report.formula}", "",
        f"**Study ID:** `{plan.study_id}`  ",
        f"**Goal:** {plan.goal}  ",
        f"**Profile:** {plan.profile}  ",
        f"**Recommended backend:** {report.backend_recommendation}  ",
        f"**Dimensionality:** {report.dimensionality_label}  ",
        f"**Laptop assessment:** {'feasible' if report.laptop_feasible else 'not laptop-safe by default'}", "",
        "## Automatic inspection", "",
        "| Field | Result |", "|---|---|",
        f"| Formula | {report.formula} |",
        f"| Reduced formula | {report.reduced_formula} |",
        f"| Atoms | {report.atom_count} |",
        f"| Cell volume | {report.cell_volume_angstrom3 if report.cell_volume_angstrom3 is not None else 'not applicable'} Å³ |",
        f"| Minimum distance | {report.minimum_distance_angstrom if report.minimum_distance_angstrom is not None else 'not applicable'} Å |",
        f"| Initial k-mesh | {report.estimated_kmesh or 'not applicable'} |",
        f"| Magnetic elements | {', '.join(report.magnetic_elements) or 'none detected'} |",
        f"| Correlated elements | {', '.join(report.correlated_elements) or 'none detected'} |",
        f"| SOC elements | {', '.join(report.soc_elements) or 'none detected'} |", "",
    ]
    if report.material_family_hints:
        lines += ["**Material-family hints:** " + "; ".join(report.material_family_hints), ""]
    if report.validation_errors:
        lines += ["## Blocking errors", ""] + [f"- [ ] {item}" for item in report.validation_errors] + [""]
    if report.review_required:
        lines += ["## Mandatory scientific review", ""] + [f"- [ ] {item}" for item in report.review_required] + [""]
    if report.validation_warnings:
        lines += ["## Warnings", ""] + [f"- {item}" for item in report.validation_warnings] + [""]
    lines += ["## Proposed workflow", ""]
    for index, step in enumerate(plan.workflow, start=1):
        lines += [
            f"### {index}. {step.title}", "",
            step.purpose, "",
            f"- **ID:** `{step.id}`",
            f"- **Backend:** {step.backend}",
            f"- **Depends on:** {', '.join(step.dependencies) or 'none'}",
            f"- **Outputs:** {', '.join(step.outputs)}",
            f"- **Validation:** {'; '.join(step.validation)}",
        ]
        if step.review_gate:
            lines.append(f"- **Review gate:** {step.review_gate}")
        lines += ["", "```yaml", yaml.safe_dump(step.parameters, sort_keys=False).rstrip(), "```", ""]
    lines += [
        "## Installation", "", f"```bash\n{plan.install_hint}\n```", "",
        "## Scientific contract", "",
        "This file is a proposed calculation plan, not a claim that the material is converged or that every inferred setting is physically correct. Resolve the review gates, run convergence studies, retain raw outputs, and compare against independent evidence before publication.", "",
    ]
    return "\n".join(lines)


def _runner_script() -> str:
    return '''#!/usr/bin/env python3
"""Plan-aware QuantumForge study launcher.

This v0.5 runner validates approval gates and prints the ordered workflow.
Backend execution remains explicit: scientific assumptions must be approved in
study.yaml before an external DFT or quantum-chemistry code is launched.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import yaml


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", default="study.yaml")
    parser.add_argument("--list", action="store_true", help="List workflow stages")
    args = parser.parse_args()
    payload = yaml.safe_load(Path(args.plan).read_text(encoding="utf-8"))
    errors = payload["inspection"].get("validation_errors", [])
    review = payload["inspection"].get("review_required", [])
    if errors:
        raise SystemExit("Blocking structure errors remain: " + "; ".join(errors))
    print(f"Study: {payload['study_id']}")
    for index, step in enumerate(payload["workflow"], start=1):
        gate = f" [REVIEW: {step['review_gate']}]" if step.get("review_gate") else ""
        print(f"{index:02d}. {step['id']}: {step['title']}{gate}")
    if review:
        print("\\nScientific approvals still required:")
        for item in review:
            print(f"- {item}")
        print("\\nEdit study.yaml only after documenting each decision.")


if __name__ == "__main__":
    main()
'''


def write_study(plan: StudyPlan, structure: StructureData, output: str | Path, overwrite: bool = False) -> Path:
    directory = Path(output)
    if directory.exists() and any(directory.iterdir()) and not overwrite:
        raise FileExistsError(f"Output directory is not empty: {directory}")
    directory.mkdir(parents=True, exist_ok=True)
    payload = plan.to_dict()
    (directory / "study.yaml").write_text(yaml.safe_dump(payload, sort_keys=False, allow_unicode=True), encoding="utf-8")
    (directory / "inspection.json").write_text(json.dumps(structure.to_dict() | {"inspection": plan.inspection.to_dict()}, indent=2), encoding="utf-8")
    (directory / "PLAN.md").write_text(_markdown(plan), encoding="utf-8")
    (directory / "run_study.py").write_text(_runner_script(), encoding="utf-8")
    shutil.copy2(structure.source, directory / Path(structure.source).name)
    provenance = build_provenance("study", {"study_id": plan.study_id, "source": structure.source, "profile": plan.profile, "goal": plan.goal})
    (directory / "provenance.json").write_text(json.dumps(provenance, indent=2), encoding="utf-8")
    return directory
