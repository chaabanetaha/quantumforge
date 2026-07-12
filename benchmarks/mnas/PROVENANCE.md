# MnAs data provenance

- `paper_reference.json`: values transcribed from Sandratskii and Sasioglu, Phys. Rev. B 74, 214422 (2006), DOI 10.1103/PhysRevB.74.214422.
- `alpha_fm.json`, DOS/PDOS CSV, and phase-comparison metrics: executed GPAW 26.7.0 / ASE 3.29.0 PAW-PBE pilot retained from the QuantumForge MnAs validation package.
- `spin_lattice_standard_seed43.json`: deterministic rerun of the QuantumForge standard 6 x 6 x 4 heating profile with seed 43.
- finite-size, bias, proposal, and heating/cooling files: archived executed Monte Carlo validation runs.

All files are checksummed in `DATA_SHA256.json`. Imported backend values are labeled `archived_backend_checkpoint`; transition values are labeled `calibrated_reduced_model`.
