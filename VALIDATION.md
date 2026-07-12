# QuantumForge 1.1 validation record

Validated on 2026-07-12 in the release build environment.

## Source validation

- Python 3.13 syntax compilation passed for all `quantumforge` modules.
- Ruff 0.15.21 passed for `quantumforge` and `tests` with no findings.
- Core release environment: **55 tests passed and 2 optional-dependency tests skipped**.
- The skipped tests require Streamlit and ASE; they are not failures of the core package.
- MkDocs strict documentation build passed.
- The new MnAs case-study command completed with the standard 6 x 6 x 4 profile and seed 43.
- The standard MnAs run produced a 318.415 K phase-fraction crossing, CSV/JSON outputs, and two figures.
- Windows-safe optional handling of the Unix-only `resource` module is covered by cross-platform import paths.

## Package validation

- Wheel built: `quantumforge_laptop-1.1.0-py3-none-any.whl`.
- Source distribution built: `quantumforge_laptop-1.1.0.tar.gz`.
- Twine metadata checks passed for both distributions.
- The MnAs raw benchmark data and figures are included in the source distribution.
- The installed wheel includes the new `quantumforge.benchmarks.mnas_case_study` module and CLI command.

## MnAs evidence classification

- Target-paper values: literature or experimental references.
- GPAW/ASE alpha-MnAs moments and DOS: archived backend pilot checkpoint.
- Standard coupled spin-structure run: executed calibrated reduced model.
- Finite-size, heating/cooling, proposal, and bias sensitivity: archived executed Monte Carlo diagnostics.

## Deliberately not claimed

- GPAW production DFT was not rerun in this release build.
- The archived MnAs backend checkpoint is not a converged alpha-versus-beta phase-stability calculation.
- The 318.415 K crossing is not parameter-free; the structural bias is calibrated in the transition region.
- The short-run cooling hysteresis is too large for a quantitative hysteresis claim.
- A passing software test does not make a materials result publication-ready.
