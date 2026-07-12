# QuantumForge SrTiO3 Benchmark

This benchmark answers two separate questions:

1. **Can QuantumForge execute a real open-source PAW-DFT backend locally?** Yes. The included pilot result was computed with GPAW and ASE on a 4 GiB Linux environment.
2. **Is the pilot result publishable as a converged SrTiO3 prediction?** No. It is intentionally underconverged and is included to validate installation, execution, provenance, runtime, and memory reporting.

## Verified pilot

- Material: cubic SrTiO3, Pm-3m, five atoms
- Lattice constant: 3.905 Å
- Backend: GPAW 26.7.0 + ASE 3.29.0
- Approximation: PAW-PBE, LCAO `sz(dzp)`
- k-mesh: 2×2×2
- Indirect gap: 1.0527 eV
- Direct gap: 1.4241 eV
- Wall time: 5.93 s with one BLAS thread
- Peak resident memory: 153.5 MB

The gap is not a material prediction. The small basis and coarse k-mesh lower it substantially.

## Literature target

The primary comparison is Begum, Gruner, and Pentcheva, *Physical Review Materials* **3**, 065004 (2019), DOI 10.1103/PhysRevMaterials.3.065004. Their five-atom cubic calculations used PAW, a 650 eV plane-wave cutoff, and an 11×11×11 Γ-centered k-mesh. Their reported indirect gaps were 1.81 eV (PBE96), 1.83 eV (PBEsol), 2.26 eV (SCAN), and 3.35 eV (HSE06), compared with 3.25 eV experimentally.

## Run

```bash
conda env create -f environment.yml
conda activate quantumforge-sto
pip install -e ../..
./run_pilot.sh
```

Or from an installed QuantumForge v0.2 package:

```bash
OPENBLAS_NUM_THREADS=1 qforge benchmark-srtio3 \
  --profile pilot \
  --output runs/srtio3-pilot
```

## Profiles

- `pilot`: installation and execution check only.
- `standard`: development profile for convergence exploration.
- `publication`: 500 eV and 8×8×8 starting point. It must be increased until the selected observables meet the convergence thresholds.

## Publication rule

A result enters the manuscript's final tables only after it passes the convergence gates in `BENCHMARK_PROTOCOL.md`. The repository keeps pilot, converged, literature, and experimental values as distinct result classes.
