from __future__ import annotations

from typer.testing import CliRunner

from quantumforge.cli import app
from quantumforge.terminal import TerminalUI


runner = CliRunner()


def test_demo_ui_plain_mode_runs_without_animation():
    result = runner.invoke(app, ["--plain", "demo-ui", "--no-animate"])
    assert result.exit_code == 0, result.output
    assert "Material inspection" in result.output
    assert "Terminal UI is ready" in result.output


def test_study_command_uses_new_summary(tmp_path):
    cif = tmp_path / "Si.cif"
    cif.write_text(
        """data_Si
_cell_length_a 5.43
_cell_length_b 5.43
_cell_length_c 5.43
_cell_angle_alpha 90
_cell_angle_beta 90
_cell_angle_gamma 90
loop_
_atom_site_type_symbol
_atom_site_fract_x
_atom_site_fract_y
_atom_site_fract_z
Si 0 0 0
Si 0.25 0.25 0.25
""",
        encoding="utf-8",
    )
    out = tmp_path / "study"
    result = runner.invoke(app, ["--plain", "study", str(cif), "--no-ase", "--output", str(out)])
    assert result.exit_code == 0, result.output
    assert "Study plan generated" in result.output
    assert (out / "PLAN.md").exists()


def test_no_color_console_configuration():
    terminal = TerminalUI()
    terminal.configure(no_color=True, force_color=True)
    assert terminal.console.no_color is True


def test_workflow_cli_roundtrip(tmp_path):
    spec = tmp_path / "workflow.yml"
    spec.write_text(
        """schema_version: '1.0'
name: CLI smoke
tasks:
  - id: ssh
    name: SSH
    task_type: builtin_method
    payload:
      method: tight_binding_ssh
      parameters:
        k_points: 40
        energy_points: 50
""",
        encoding="utf-8",
    )
    submitted = runner.invoke(app, ["--plain", "workflow-submit", str(spec), "--root", str(tmp_path)])
    assert submitted.exit_code == 0, submitted.output
    workflow_id = submitted.output.split("Workflow id:", 1)[1].splitlines()[0].strip()
    executed = runner.invoke(
        app,
        [
            "--plain",
            "workflow-run",
            workflow_id,
            "--root",
            str(tmp_path),
            "--runs-root",
            str(tmp_path / "runs"),
        ],
    )
    assert executed.exit_code == 0, executed.output
    assert "State: completed" in executed.output


def test_benchmark_registry_cli():
    result = runner.invoke(app, ["--plain", "benchmarks-list"])
    assert result.exit_code == 0, result.output
    assert "SrTiO3" in result.output
    detail = runner.invoke(app, ["--plain", "benchmark-describe", "mnas"])
    assert detail.exit_code == 0, detail.output
    assert "Hexagonal alpha-MnAs" in detail.output
