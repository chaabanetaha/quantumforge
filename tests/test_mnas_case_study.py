from pathlib import Path
from unittest.mock import patch

from quantumforge.benchmarks.mnas_case_study import PAPER_REFERENCE, benchmark_rows, write_case_study


def _fixture_result():
    return {
        "summary": {"phase_fraction_crossing_K": 318.4},
        "data": {
            "temperature_K": [300.0, 320.0, 340.0],
            "hexagonal_fraction": [0.9, 0.45, 0.1],
            "ferromagnetic_order": [0.8, 0.4, 0.1],
        },
    }


def test_benchmark_rows_have_explicit_result_classes():
    rows = benchmark_rows(_fixture_result())
    assert len(rows) == 6
    assert {row["result_class"] for row in rows} == {
        "archived_backend_checkpoint",
        "calibrated_reduced_model",
    }
    assert PAPER_REFERENCE["alpha_beta_transition_K"] == 313.0


def test_write_case_study_creates_reproducible_outputs(tmp_path: Path):
    with patch(
        "quantumforge.benchmarks.mnas_case_study.run_mnas_spin_lattice",
        return_value=_fixture_result(),
    ):
        summary = write_case_study(tmp_path, profile="pilot", seed=7)
    assert summary["spin_lattice_summary"]["phase_fraction_crossing_K"] == 318.4
    assert (tmp_path / "benchmark_table.csv").exists()
    assert (tmp_path / "case_study_summary.json").exists()
    assert (tmp_path / "phase_fraction.png").exists()
    assert (tmp_path / "magnetic_order.png").exists()
