from __future__ import annotations

from pathlib import Path
from time import sleep
from typing import Optional

import typer
import yaml

from quantumforge import __version__
from quantumforge.backend_manager import reports as backend_reports
from quantumforge.doctor import run_doctor
from quantumforge.projectdb import ProjectDatabase, project_database_path
from quantumforge.lessons import LESSONS
from quantumforge.registry import METHODS, get_method
from quantumforge.runstore import save_run, verify_run
from quantumforge.terminal import ui

app = typer.Typer(
    help="QuantumForge Laptop command-line interface",
    no_args_is_help=True,
    rich_markup_mode="rich",
)


@app.callback()
def configure_terminal(
    ctx: typer.Context,
    no_color: bool = typer.Option(False, "--no-color", help="Disable ANSI colors."),
    plain: bool = typer.Option(False, "--plain", help="Disable branded panels, animation, and progress UI."),
    force_color: bool = typer.Option(False, "--force-color", help="Force colors even when output is redirected."),
    no_banner: bool = typer.Option(False, "--no-banner", help="Hide the QuantumForge startup banner."),
    quiet: bool = typer.Option(False, "--quiet", "-q", help="Print only essential machine-facing output."),
) -> None:
    """Configure the terminal presentation shared by all commands."""
    ui.configure(
        no_color=no_color,
        plain=plain,
        force_color=force_color,
        quiet=quiet,
        show_banner=not no_banner,
    )
    if ctx.invoked_subcommand and ctx.invoked_subcommand != "demo-ui":
        ui.banner(__version__)


@app.command("version")
def version_command() -> None:
    """Print the installed QuantumForge version."""
    if ui.options.quiet:
        ui.console.print(__version__)
    else:
        ui.mapping("QuantumForge", {"Version": __version__, "API series": "1.x", "Run schema": "1.0", "Workflow schema": "1.0"})


@app.command("list")
def list_methods() -> None:
    rows = [
        (method.slug, method.title, method.category, method.laptop_note)
        for method in METHODS.values()
    ]
    ui.table(
        "Built-in laptop experiments",
        [
            ("Slug", "cyan"),
            ("Title", "white"),
            ("Category", "magenta"),
            ("Laptop profile", "green"),
        ],
        rows,
    )


@app.command()
def describe(method: str) -> None:
    selected = get_method(method)
    ui.heading(selected.title, selected.laptop_note)
    ui.mapping("Default parameters", selected.default_parameters)
    if not ui.options.quiet:
        ui.console.print(LESSONS.get(method, "No lesson text found."))


@app.command()
def run(
    method: str,
    params: Optional[Path] = typer.Option(None, "--params", "-p", help="YAML file containing parameters or {method, parameters}"),
    output: Optional[str] = typer.Option(None, "--output", "-o", help="Run directory name"),
    runs_root: Path = typer.Option(Path("runs"), help="Root directory for saved runs"),
    no_save: bool = typer.Option(False, help="Print only; do not save a run directory"),
    raw_json: bool = typer.Option(False, "--json", help="Print the complete result as JSON."),
    project_root: Optional[Path] = typer.Option(None, "--project-root", help="Register the run in this QuantumForge project."),
) -> None:
    selected = get_method(method)
    values = {}
    if params:
        payload = yaml.safe_load(params.read_text(encoding="utf-8")) or {}
        values = payload.get("parameters", payload)
    merged = selected.merged_parameters(values)

    ui.mapping(
        "Run configuration",
        {
            "Method": selected.title,
            "Slug": selected.slug,
            "Category": selected.category,
            "Output": "not saved" if no_save else output or "automatic run id",
        },
    )
    with ui.status(f"Running {selected.title}"):
        result = selected.run(merged).to_dict()

    if raw_json or ui.options.quiet:
        ui.json(result)
    else:
        ui.method_result(result)

    if not no_save:
        path = save_run(method, merged, result, root=runs_root, name=output, project_root=project_root)
        ui.success(
            "Calculation completed",
            details={"Saved run": path, "Method": selected.slug},
        )
    else:
        ui.success("Calculation completed", details={"Saved": False})


@app.command()
def backends() -> None:
    rows = []
    for backend in backend_reports():
        failed = [check.message for check in backend.checks if not check.ok]
        rows.append(
            (
                backend.name,
                "usable" if backend.usable else ("installed" if backend.installed else "not installed"),
                backend.version or "—",
                ", ".join(backend.capabilities),
                "; ".join(failed) if failed else "All required checks passed.",
            )
        )
    ui.table(
        "Research backend capability report",
        [
            ("Backend", "cyan"),
            ("Status", "green"),
            ("Version", "white"),
            ("Capabilities", "magenta"),
            ("Preflight", "dim"),
        ],
        rows,
    )


@app.command("doctor")
def doctor_command(
    path: Path = typer.Option(Path("."), "--path", help="Workspace to inspect."),
    raw_json: bool = typer.Option(False, "--json", help="Print the full diagnostic report as JSON."),
) -> None:
    """Diagnose Python, storage, WSL, and optional research backends."""
    report = run_doctor(path)
    if raw_json or ui.options.quiet:
        ui.json(report)
        return
    rows = [
        (item["status"].upper(), item["id"], item["message"], item.get("hint") or "")
        for item in report["diagnostics"]
    ]
    ui.table(
        "QuantumForge environment doctor",
        [("Status", "green"), ("Check", "cyan"), ("Message", "white"), ("Action", "yellow")],
        rows,
    )
    ui.mapping(
        "Readiness",
        {
            "Core workflows": report["ready_for_core"],
            "Periodic DFT": report["ready_for_periodic_dft"],
            "Workspace": report["workspace"],
        },
    )


@app.command("project-init")
def project_init(
    name: str = typer.Argument(..., help="Project name."),
    root: Path = typer.Option(Path("."), "--root", help="Project root directory."),
    description: str = typer.Option("", "--description", help="Short project description."),
) -> None:
    """Create a local QuantumForge project database."""
    root = root.resolve()
    root.mkdir(parents=True, exist_ok=True)
    database = ProjectDatabase(project_database_path(root))
    existing = database.project_for_root(root)
    if existing:
        ui.mapping("Existing project", existing.to_dict())
        return
    project = database.create_project(name, root, description)
    ui.success("Project initialized", details={"Project": project.name, "Root": root, "Database": database.path})


@app.command("project-list")
def project_list(
    root: Path = typer.Option(Path("."), "--root", help="Project root containing .quantumforge/project.db."),
) -> None:
    """List projects and registered runs in a local database."""
    database_path = project_database_path(root)
    if not database_path.exists():
        ui.error("No QuantumForge project database was found.", hint="Run qforge project-init NAME first.")
        raise typer.Exit(code=2)
    database = ProjectDatabase(database_path)
    projects = database.list_projects()
    ui.table(
        "QuantumForge projects",
        [("Name", "cyan"), ("Status", "green"), ("Root", "white"), ("Created", "dim")],
        [(item.name, item.status, item.root_path, item.created_utc) for item in projects],
    )
    for project in projects:
        runs = database.list_runs(project.id)
        if runs:
            ui.table(
                f"Runs · {project.name}",
                [("Run", "cyan"), ("Method", "white"), ("Class", "magenta"), ("State", "green"), ("Status", "yellow")],
                [(item["id"], item["method"], item["classification"], item["validation_state"], item["status"]) for item in runs],
            )


@app.command("review")
def review_gate(
    gate: str = typer.Argument(..., help="Scientific decision being reviewed, e.g. Hubbard U or magnetic order."),
    decision: str = typer.Option(..., "--decision", help="approved, rejected, or deferred"),
    reviewer: str = typer.Option(..., "--reviewer", help="Named reviewer."),
    rationale: str = typer.Option(..., "--rationale", help="Scientific justification."),
    root: Path = typer.Option(Path("."), "--root", help="Project root."),
    run_id: Optional[str] = typer.Option(None, "--run-id", help="Optional run identifier."),
) -> None:
    """Record an auditable human decision for a scientific review gate."""
    database = ProjectDatabase(project_database_path(root))
    project = database.project_for_root(root)
    if project is None:
        ui.error("Project not initialized.", hint="Run qforge project-init NAME first.")
        raise typer.Exit(code=2)
    identifier = database.add_review(
        project_id=project.id,
        run_id=run_id,
        gate=gate,
        decision=decision,
        reviewer=reviewer,
        rationale=rationale,
    )
    ui.success("Scientific review recorded", details={"Review id": identifier, "Decision": decision, "Reviewer": reviewer})


@app.command("benchmark-srtio3")
def benchmark_srtio3(
    profile: str = typer.Option("pilot", help="pilot, standard, or publication"),
    lattice_constant: float = typer.Option(3.905, help="Cubic lattice constant in angstrom"),
    xc: str = typer.Option("PBE", help="Exchange-correlation functional"),
    output: Path = typer.Option(Path("runs/srtio3-pilot"), help="Output directory"),
) -> None:
    from quantumforge.benchmarks.srtio3 import run_srtio3

    ui.mapping(
        "SrTiO₃ benchmark",
        {"Profile": profile, "Lattice constant (Å)": lattice_constant, "XC": xc, "Output": output},
    )
    with ui.status("Executing SrTiO₃ PAW benchmark"):
        result = run_srtio3(profile, lattice_constant, xc, output)
    ui.method_result({"summary": result})
    ui.success("SrTiO₃ benchmark completed", details={"Output": output})


@app.command("benchmark-mnas")
def benchmark_mnas(
    profile: str = typer.Option("pilot", help="pilot, standard, or publication"),
    output: Path = typer.Option(Path("runs/mnas"), help="Output directory"),
    skip_dft: bool = typer.Option(False, help="Run only the Ising and Heisenberg benchmark"),
) -> None:
    from quantumforge.benchmarks.mnas import run_mnas

    stages = ["Prepare MnAs workflow"]
    if not skip_dft:
        stages.append("Run spin-polarized DFT")
    stages.extend(["Run Ising Monte Carlo", "Run spherical Heisenberg Monte Carlo", "Write provenance"])
    with ui.workflow(stages, "MnAs benchmark") as progress:
        # The benchmark currently exposes one end-to-end call. Progress steps are
        # presented as the declared workflow; completion is confirmed after return.
        result = run_mnas(profile, output, skip_dft=skip_dft)
        for _ in stages:
            progress.complete()

    summary = {
        "DFT moment (μB/f.u.)": result["dft"]["total_moment_muB_formula"] if result["dft"] else None,
        "Ising Tc (K)": result["monte_carlo"]["ising"]["summary"]["estimated_transition_temperature_K"],
        "Heisenberg Tc (K)": result["monte_carlo"]["heisenberg"]["summary"]["estimated_transition_temperature_K"],
    }
    ui.mapping("MnAs benchmark summary", summary)
    ui.success("MnAs benchmark completed", details={"Output": output})


@app.command("benchmark-mnas-spin-lattice")
def benchmark_mnas_spin_lattice(
    profile: str = typer.Option("pilot", help="pilot, standard, or publication"),
    schedule: str = typer.Option("heating", help="heating or cooling"),
    seed: int = typer.Option(41, help="Random seed"),
    output: Path = typer.Option(Path("runs/mnas-spin-lattice"), help="Output directory"),
) -> None:
    from quantumforge.benchmarks.mnas_spin_lattice import run_mnas_spin_lattice

    ui.mapping(
        "MnAs spin–lattice benchmark",
        {"Profile": profile, "Schedule": schedule, "Seed": seed, "Output": output},
    )
    with ui.status("Sampling coupled spin–structure model"):
        result = run_mnas_spin_lattice(profile, output, schedule=schedule, seed=seed)
    ui.mapping("Spin–lattice summary", result["summary"])
    ui.success("Spin–lattice benchmark completed", details={"Output": output})


@app.command("benchmark-mnas-case-study")
def benchmark_mnas_case_study(
    profile: str = typer.Option("standard", help="pilot, standard, or publication"),
    seed: int = typer.Option(43, help="Random seed"),
    schedule: str = typer.Option("heating", help="heating or cooling"),
    output: Path = typer.Option(Path("runs/mnas-case-study"), help="Output directory"),
) -> None:
    """Run the student-facing MnAs paper-reproduction case study."""
    from quantumforge.benchmarks.mnas_case_study import write_case_study

    ui.mapping(
        "MnAs paper-reproduction case study",
        {"Profile": profile, "Schedule": schedule, "Seed": seed, "Output": output},
    )
    with ui.status("Running the coupled spin-structure benchmark"):
        summary = write_case_study(output, profile=profile, seed=seed, schedule=schedule)
    ui.mapping(
        "Case-study result",
        {
            "Phase crossing (K)": summary["spin_lattice_summary"]["phase_fraction_crossing_K"],
            "Paper transition T1 (K)": summary["paper_reference"]["alpha_beta_transition_K"],
            "Result class": "calibrated_reduced_model",
            "Benchmark table": output / "benchmark_table.csv",
        },
    )
    ui.success("MnAs case study completed", details={"Output": output})


@app.command("study")
def study_material(
    material: Path = typer.Argument(..., exists=True, dir_okay=False, readable=True, help="CIF, POSCAR, XYZ, or any ASE-readable structure"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Directory for the generated study plan"),
    goal: str = typer.Option("auto", help="auto, electronic, magnetic, structural, or full"),
    profile: str = typer.Option("laptop", help="pilot, laptop, or research"),
    backend: str = typer.Option("auto", help="auto, GPAW + ASE, or PySCF"),
    no_ase: bool = typer.Option(False, help="Use QuantumForge's lightweight parser even when ASE is installed"),
    strict: bool = typer.Option(False, help="Exit with an error when validation warnings or review gates remain"),
    overwrite: bool = typer.Option(False, help="Allow writing into a non-empty output directory"),
) -> None:
    """Inspect a material and generate a validated, review-gated calculation plan."""
    from quantumforge.study import StructureParseError, build_study_plan, read_structure, write_study

    if profile not in {"pilot", "laptop", "research"}:
        raise typer.BadParameter("profile must be pilot, laptop, or research")
    if goal not in {"auto", "electronic", "magnetic", "structural", "full"}:
        raise typer.BadParameter("goal must be auto, electronic, magnetic, structural, or full")

    stages = ["Inspect structure", "Classify physics", "Build calculation graph", "Write reproducible study"]
    destination = output or Path("studies") / material.stem
    try:
        with ui.workflow(stages, "Universal study planner") as progress:
            structure = read_structure(material, prefer_ase=not no_ase)
            progress.complete(structure.parser)
            plan = build_study_plan(
                structure,
                goal=goal,
                profile=profile,
                backend=backend,
                output_directory=destination,
            )
            progress.complete(plan.inspection.dimensionality_label)
            progress.complete(f"{len(plan.workflow)} stages")
            path = write_study(plan, structure, destination, overwrite=overwrite)
            progress.complete(str(path))
    except (StructureParseError, ValueError, FileNotFoundError, FileExistsError) as exc:
        ui.error(str(exc), hint="Inspect the structure file or use --overwrite for an existing study directory.")
        raise typer.Exit(code=2) from exc

    report = plan.inspection
    ui.study_overview(report, goal=goal, profile=profile, workflow_count=len(plan.workflow))
    if report.material_family_hints:
        ui.mapping("Material-family hints", {"Detected": report.material_family_hints})
    ui.workflow_plan(plan.workflow)
    ui.review_panel(
        errors=report.validation_errors,
        warnings=report.validation_warnings,
        review=report.review_required,
    )
    ui.success(
        "Study plan generated",
        details={
            "Directory": path,
            "Human-readable plan": path / "PLAN.md",
            "Machine manifest": path / "study.yaml",
        },
    )
    if strict and (report.validation_errors or report.review_required or report.validation_warnings):
        raise typer.Exit(code=3)


@app.command("demo-ui")
def demo_ui(
    animate: bool = typer.Option(True, "--animate/--no-animate", help="Show a short animated progress demonstration."),
) -> None:
    """Preview the QuantumForge terminal interface without running a calculation."""
    ui.banner(__version__, subtitle="Terminal UI preview • No scientific calculation is executed")
    ui.study_overview(
        type(
            "DemoReport",
            (),
            {
                "formula": "SrTiO3",
                "reduced_formula": "SrTiO3",
                "dimensionality_label": "3D periodic crystal",
                "atom_count": 5,
                "backend_recommendation": "GPAW + ASE",
                "estimated_kmesh": [7, 7, 7],
                "laptop_feasible": True,
            },
        )(),
        goal="electronic",
        profile="laptop",
        workflow_count=6,
    )
    stages = ["Inspect structure", "Converge numerical settings", "Ground state", "DOS and bands", "Write report"]
    with ui.workflow(stages, "Demonstration workflow") as progress:
        for label in stages:
            if animate:
                sleep(0.12)
            progress.complete(label)
    ui.review_panel(
        warnings=["PBE is expected to underestimate the experimental SrTiO₃ gap."],
        review=["Choose Hubbard U only from a documented protocol; QuantumForge will not invent it."],
    )
    ui.mapping(
        "Example scientific summary",
        {
            "Indirect gap (eV)": 1.81145,
            "Direct gap (eV)": 2.14180,
            "Peak memory (MB)": 265.5,
            "Execution mode": "1 CPU thread",
        },
    )
    ui.success(
        "Terminal UI is ready",
        details={"Try next": "qforge study examples/materials/SrTiO3.cif"},
    )


@app.command("verify-run")
def verify_saved_run(
    path: Path = typer.Argument(..., exists=True, file_okay=False, readable=True, help="Saved QuantumForge run directory."),
    raw_json: bool = typer.Option(False, "--json", help="Print the full verification record as JSON."),
) -> None:
    """Verify artifact checksums and the scientific record of a saved run."""
    report = verify_run(path)
    if raw_json or ui.options.quiet:
        ui.json(report)
    else:
        ui.mapping(
            "Run verification",
            {
                "Run": report.get("run_id") or path.name,
                "Method": report.get("method") or "unknown",
                "Integrity": "PASS" if report["ok"] else "FAIL",
                "Artifacts": len(report.get("artifacts", [])),
            },
        )
        if report["ok"]:
            ui.success("Run integrity verified", details={"Path": path.resolve()})
        else:
            ui.error("Run verification failed", hint="; ".join(report["errors"]))
    if not report["ok"]:
        raise typer.Exit(code=4)


@app.command("env-export")
def environment_export(
    output: Path = typer.Option(Path("quantumforge-environment.json"), "--output", "-o", help="Destination JSON file."),
) -> None:
    """Export an auditable software and platform environment record."""
    from quantumforge.environment import export_environment

    path = export_environment(output)
    ui.success("Environment record exported", details={"Path": path.resolve()})


@app.command("benchmarks-list")
def benchmarks_list() -> None:
    """List the frozen v1.0 scientific validation specifications."""
    from quantumforge.validation import BENCHMARKS

    rows = [
        (
            item.id,
            item.title,
            item.material_class,
            item.backend,
            item.status,
        )
        for item in BENCHMARKS.values()
    ]
    ui.table(
        "QuantumForge v1.0 validation registry",
        [("ID", "cyan"), ("Benchmark", "white"), ("Class", "magenta"), ("Backend", "green"), ("Status", "yellow")],
        rows,
    )


@app.command("benchmark-describe")
def benchmark_describe(identifier: str) -> None:
    """Describe one frozen validation benchmark and its tolerances."""
    from quantumforge.validation import get_benchmark

    spec = get_benchmark(identifier)
    ui.mapping(
        spec.title,
        {
            "ID": spec.id,
            "Material class": spec.material_class,
            "Structure": spec.structure_path,
            "Backend": spec.backend,
            "Purpose": spec.purpose,
            "Status": spec.status,
        },
    )
    rows = [
        (
            observable.name,
            observable.reference,
            observable.unit,
            observable.absolute_tolerance if observable.absolute_tolerance is not None else "—",
            observable.relative_tolerance if observable.relative_tolerance is not None else "—",
            observable.source,
        )
        for observable in spec.observables
    ]
    if rows:
        ui.table(
            "Reference observables",
            [("Observable", "cyan"), ("Reference", "white"), ("Unit", "green"), ("Abs tol", "yellow"), ("Rel tol", "yellow"), ("Source", "dim")],
            rows,
        )
    if spec.limitations:
        ui.review_panel(warnings=list(spec.limitations))


@app.command("workflow-submit")
def workflow_submit(
    specification: Path = typer.Argument(..., exists=True, dir_okay=False, readable=True, help="Workflow YAML specification."),
    root: Path = typer.Option(Path("."), "--root", help="Workspace containing .quantumforge/workflows.db."),
) -> None:
    """Submit a dependency-ordered workflow to the durable local queue."""
    from quantumforge.workflow.models import WorkflowSpec
    from quantumforge.workflow.store import WorkflowStore, workflow_database_path

    payload = yaml.safe_load(specification.read_text(encoding="utf-8")) or {}
    try:
        spec = WorkflowSpec.from_dict(payload)
        store = WorkflowStore(workflow_database_path(root))
        workflow_id = store.submit(spec)
    except (TypeError, ValueError, KeyError) as exc:
        ui.error(str(exc), hint="Validate task ids, dependencies, task type, and method parameters.")
        raise typer.Exit(code=2) from exc
    ui.success(
        "Workflow submitted",
        details={"Workflow id": workflow_id, "Name": spec.name, "Database": store.path},
    )


@app.command("workflow-run")
def workflow_run(
    workflow_id: str = typer.Argument(..., help="Workflow identifier."),
    root: Path = typer.Option(Path("."), "--root", help="Workspace containing the workflow database."),
    runs_root: Path = typer.Option(Path("runs/workflows"), "--runs-root", help="Root directory for task run records."),
    project_root: Optional[Path] = typer.Option(None, "--project-root", help="Optional QuantumForge project root."),
) -> None:
    """Execute or resume one queued workflow in the foreground."""
    from quantumforge.workflow import WorkflowExecutor, WorkflowStore, workflow_database_path

    store = WorkflowStore(workflow_database_path(root))

    def callback(task_id: str, event: str, detail: dict) -> None:
        if not ui.options.quiet and event in {"task_started", "task_completed", "task_failed", "task_blocked"}:
            ui.console.print(f"[cyan]{task_id}[/cyan] · {event.replace('_', ' ')}")

    executor = WorkflowExecutor(
        store,
        runs_root=runs_root,
        project_root=project_root,
        callback=callback,
    )
    try:
        final = executor.run(workflow_id)
    except KeyError as exc:
        ui.error(f"Unknown workflow id: {workflow_id}")
        raise typer.Exit(code=2) from exc
    ui.mapping(
        "Workflow result",
        {
            "Workflow": workflow_id,
            "Name": final["name"],
            "State": final["state"],
            "Tasks": len(final["tasks"]),
        },
    )
    if final["state"] != "completed":
        raise typer.Exit(code=5)


@app.command("workflow-list")
def workflow_list(
    root: Path = typer.Option(Path("."), "--root", help="Workspace containing the workflow database."),
    limit: int = typer.Option(50, "--limit", min=1, max=500),
) -> None:
    """List durable local workflows."""
    from quantumforge.workflow import WorkflowStore, workflow_database_path

    store = WorkflowStore(workflow_database_path(root))
    rows = [
        (
            item["id"],
            item["name"],
            item["state"],
            item["created_utc"],
            item.get("last_error") or "",
        )
        for item in store.list_workflows(limit)
    ]
    ui.table(
        "Local workflows",
        [("ID", "cyan"), ("Name", "white"), ("State", "green"), ("Created", "dim"), ("Error", "red")],
        rows,
    )


@app.command("workflow-show")
def workflow_show(
    workflow_id: str,
    root: Path = typer.Option(Path("."), "--root"),
    raw_json: bool = typer.Option(False, "--json"),
) -> None:
    """Show workflow state and individual task records."""
    from quantumforge.workflow import WorkflowStore, workflow_database_path

    store = WorkflowStore(workflow_database_path(root))
    workflow = store.workflow(workflow_id)
    if workflow is None:
        ui.error(f"Unknown workflow id: {workflow_id}")
        raise typer.Exit(code=2)
    if raw_json or ui.options.quiet:
        ui.json(workflow)
        return
    ui.mapping(
        workflow["name"],
        {"ID": workflow_id, "State": workflow["state"], "Created": workflow["created_utc"], "Error": workflow.get("last_error") or "—"},
    )
    ui.table(
        "Tasks",
        [("ID", "cyan"), ("Name", "white"), ("Type", "magenta"), ("State", "green"), ("Attempts", "yellow"), ("Output", "dim")],
        [(task["id"], task["name"], task["task_type"], task["state"], f"{task['attempts']}/{task['max_attempts']}", task.get("output_path") or "") for task in workflow["tasks"]],
    )


@app.command("workflow-cancel")
def workflow_cancel(
    workflow_id: str,
    root: Path = typer.Option(Path("."), "--root"),
) -> None:
    """Request cancellation; the foreground executor stops before the next task."""
    from quantumforge.workflow import WorkflowStore, workflow_database_path

    store = WorkflowStore(workflow_database_path(root))
    try:
        store.request_cancel(workflow_id)
    except KeyError as exc:
        ui.error(f"Unknown workflow id: {workflow_id}")
        raise typer.Exit(code=2) from exc
    ui.success("Cancellation requested", details={"Workflow": workflow_id})


@app.command("workflow-resume")
def workflow_resume(
    workflow_id: str,
    root: Path = typer.Option(Path("."), "--root"),
    runs_root: Path = typer.Option(Path("runs/workflows"), "--runs-root"),
) -> None:
    """Reset retryable failed/blocked tasks and continue the workflow."""
    from quantumforge.workflow import WorkflowExecutor, WorkflowStore, workflow_database_path

    store = WorkflowStore(workflow_database_path(root))
    try:
        reset = store.reset_failed(workflow_id)
    except KeyError as exc:
        ui.error(f"Unknown workflow id: {workflow_id}")
        raise typer.Exit(code=2) from exc
    ui.mapping("Workflow resume", {"Workflow": workflow_id, "Tasks reset": reset})
    final = WorkflowExecutor(store, runs_root=runs_root).run(workflow_id)
    ui.success("Workflow resume finished", details={"State": final["state"]})
    if final["state"] != "completed":
        raise typer.Exit(code=5)


if __name__ == "__main__":
    app()
