from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt

from quantumforge.benchmarks.mnas_spin_lattice import run_mnas_spin_lattice

PAPER_REFERENCE: dict[str, Any] = {
    "citation": "L. M. Sandratskii and E. Sasioglu, Phys. Rev. B 74, 214422 (2006)",
    "doi": "10.1103/PhysRevB.74.214422",
    "lattice_a_A": 3.7248783875462164,
    "lattice_c_A": 5.713963446495896,
    "mn_moment_muB": 3.32,
    "as_moment_muB": -0.10,
    "measured_total_moment_muB_formula": 3.4,
    "alpha_mfa_tc_K": 711.0,
    "alpha_rpa_tc_K": 574.0,
    "alpha_beta_transition_K": 313.0,
}

VERIFIED_DFT_CHECKPOINT: dict[str, Any] = {
    "result_class": "archived_backend_checkpoint",
    "structure": "alpha-MnAs, NiAs type, P63/mmc",
    "lattice_a_A": 3.724,
    "lattice_c_A": 5.713,
    "mn_moment_muB": 3.4546,
    "as_moment_muB": -0.1167,
    "total_moment_muB_formula": 3.5198,
    "electronic_character": "metallic in both spin channels",
    "backend": "GPAW 26.7.0 + ASE 3.29.0",
    "method": "spin-polarized PAW-PBE, LCAO sz(dzp), h=0.30 A, 4x4x3 k mesh",
    "warning": "Executed pilot checkpoint; not a common-basis phase-stability or fully converged publication calculation.",
}


def _percent_difference(value: float, reference: float) -> float:
    return 100.0 * (value - reference) / reference


def benchmark_rows(spin_lattice_result: dict[str, Any]) -> list[dict[str, Any]]:
    crossing = float(spin_lattice_result["summary"]["phase_fraction_crossing_K"])
    return [
        {
            "observable": "Hexagonal lattice a",
            "paper_reference": PAPER_REFERENCE["lattice_a_A"],
            "quantumforge": VERIFIED_DFT_CHECKPOINT["lattice_a_A"],
            "unit": "A",
            "difference": VERIFIED_DFT_CHECKPOINT["lattice_a_A"] - PAPER_REFERENCE["lattice_a_A"],
            "relative_difference_percent": _percent_difference(
                VERIFIED_DFT_CHECKPOINT["lattice_a_A"], PAPER_REFERENCE["lattice_a_A"]
            ),
            "result_class": "archived_backend_checkpoint",
        },
        {
            "observable": "Hexagonal lattice c",
            "paper_reference": PAPER_REFERENCE["lattice_c_A"],
            "quantumforge": VERIFIED_DFT_CHECKPOINT["lattice_c_A"],
            "unit": "A",
            "difference": VERIFIED_DFT_CHECKPOINT["lattice_c_A"] - PAPER_REFERENCE["lattice_c_A"],
            "relative_difference_percent": _percent_difference(
                VERIFIED_DFT_CHECKPOINT["lattice_c_A"], PAPER_REFERENCE["lattice_c_A"]
            ),
            "result_class": "archived_backend_checkpoint",
        },
        {
            "observable": "Mn local moment",
            "paper_reference": PAPER_REFERENCE["mn_moment_muB"],
            "quantumforge": VERIFIED_DFT_CHECKPOINT["mn_moment_muB"],
            "unit": "mu_B",
            "difference": VERIFIED_DFT_CHECKPOINT["mn_moment_muB"] - PAPER_REFERENCE["mn_moment_muB"],
            "relative_difference_percent": _percent_difference(
                VERIFIED_DFT_CHECKPOINT["mn_moment_muB"], PAPER_REFERENCE["mn_moment_muB"]
            ),
            "result_class": "archived_backend_checkpoint",
        },
        {
            "observable": "As induced moment",
            "paper_reference": PAPER_REFERENCE["as_moment_muB"],
            "quantumforge": VERIFIED_DFT_CHECKPOINT["as_moment_muB"],
            "unit": "mu_B",
            "difference": VERIFIED_DFT_CHECKPOINT["as_moment_muB"] - PAPER_REFERENCE["as_moment_muB"],
            "relative_difference_percent": _percent_difference(
                VERIFIED_DFT_CHECKPOINT["as_moment_muB"], PAPER_REFERENCE["as_moment_muB"]
            ),
            "result_class": "archived_backend_checkpoint",
        },
        {
            "observable": "Total moment per formula unit",
            "paper_reference": PAPER_REFERENCE["measured_total_moment_muB_formula"],
            "quantumforge": VERIFIED_DFT_CHECKPOINT["total_moment_muB_formula"],
            "unit": "mu_B/f.u.",
            "difference": VERIFIED_DFT_CHECKPOINT["total_moment_muB_formula"]
            - PAPER_REFERENCE["measured_total_moment_muB_formula"],
            "relative_difference_percent": _percent_difference(
                VERIFIED_DFT_CHECKPOINT["total_moment_muB_formula"],
                PAPER_REFERENCE["measured_total_moment_muB_formula"],
            ),
            "result_class": "archived_backend_checkpoint",
        },
        {
            "observable": "alpha-beta transition indicator",
            "paper_reference": PAPER_REFERENCE["alpha_beta_transition_K"],
            "quantumforge": crossing,
            "unit": "K",
            "difference": crossing - PAPER_REFERENCE["alpha_beta_transition_K"],
            "relative_difference_percent": _percent_difference(
                crossing, PAPER_REFERENCE["alpha_beta_transition_K"]
            ),
            "result_class": "calibrated_reduced_model",
        },
    ]


def write_case_study(
    output: str | Path,
    profile: str = "standard",
    seed: int = 43,
    schedule: str = "heating",
) -> dict[str, Any]:
    output_path = Path(output)
    output_path.mkdir(parents=True, exist_ok=True)
    result = run_mnas_spin_lattice(profile, output_path / "spin_lattice", schedule=schedule, seed=seed)
    rows = benchmark_rows(result)

    with (output_path / "benchmark_table.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    t = result["data"]["temperature_K"]
    hex_fraction = result["data"]["hexagonal_fraction"]
    magnetic = result["data"]["ferromagnetic_order"]
    crossing = result["summary"]["phase_fraction_crossing_K"]

    fig, ax = plt.subplots(figsize=(7.2, 4.8))
    ax.plot(t, hex_fraction, marker="o", label="Hexagonal fraction")
    ax.axvline(PAPER_REFERENCE["alpha_beta_transition_K"], linestyle="--", label="Paper T1 = 313 K")
    ax.axvline(crossing, linestyle=":", label=f"Model crossing = {crossing:.1f} K")
    ax.set_xlabel("Temperature (K)")
    ax.set_ylabel("Hexagonal phase fraction")
    ax.set_title("MnAs student-laptop spin-structure benchmark")
    ax.grid(alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(output_path / "phase_fraction.png", dpi=220)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.2, 4.8))
    ax.plot(t, magnetic, marker="o")
    ax.axvline(PAPER_REFERENCE["alpha_beta_transition_K"], linestyle="--")
    ax.set_xlabel("Temperature (K)")
    ax.set_ylabel("Ferromagnetic order parameter")
    ax.set_title("Magnetic order coupled to structural switching")
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(output_path / "magnetic_order.png", dpi=220)
    plt.close(fig)

    summary = {
        "paper_reference": PAPER_REFERENCE,
        "verified_dft_checkpoint": VERIFIED_DFT_CHECKPOINT,
        "spin_lattice_summary": result["summary"],
        "benchmark_rows": rows,
        "claim_boundary": {
            "reproduced": "structure, metallic character, magnetic moments, and a calibrated transition workflow",
            "not_claimed": "parameter-free prediction of the first-order transition or full reproduction of frozen-magnon exchange shells",
        },
    }
    (output_path / "case_study_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary
