from __future__ import annotations

import argparse
from pathlib import Path

from quantumforge.benchmarks.mnas_case_study import write_case_study


def main() -> None:
    parser = argparse.ArgumentParser(description="Reproduce the QuantumForge MnAs student-laptop case study.")
    parser.add_argument("--profile", default="standard", choices=["pilot", "standard", "publication"])
    parser.add_argument("--seed", type=int, default=43)
    parser.add_argument("--schedule", default="heating", choices=["heating", "cooling"])
    parser.add_argument("--output", type=Path, default=Path("runs/mnas-case-study"))
    args = parser.parse_args()
    summary = write_case_study(args.output, profile=args.profile, seed=args.seed, schedule=args.schedule)
    print(f"Output: {args.output}")
    print(f"Phase-fraction crossing: {summary['spin_lattice_summary']['phase_fraction_crossing_K']:.3f} K")
    print("Scientific class: calibrated_reduced_model")


if __name__ == "__main__":
    main()
