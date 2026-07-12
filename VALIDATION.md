# QuantumForge 1.0 validation record

Validated on 2026-07-12 in the release build environment.

## Source validation

- Python 3.13.5 syntax compilation passed for all `quantumforge` modules.
- Ruff 0.15.21 passed for `quantumforge` and `tests` with no findings.
- Full optional test environment with Streamlit and ASE: **56 tests passed**.
- Core environment without optional web/atom packages: **53 tests passed**, with optional Streamlit and ASE coverage skipped.
- Durable workflow submit, execute, inspect, dependency ordering, blocked-backend, and persistence tests passed.
- Atomic run storage, SHA-256 verification, and deliberate tamper detection passed.
- Project, artifact, human-review, and workflow SQLite tests passed.
- Frozen benchmark structure resources were found inside the installed wheel.
- MkDocs strict documentation build passed.

## Package validation

- Wheel built: `quantumforge_laptop-1.0.0-py3-none-any.whl`.
- Source distribution built: `quantumforge_laptop-1.0.0.tar.gz`.
- Twine metadata checks passed for both distributions.
- The final wheel installed in a fresh virtual environment with declared core dependencies.
- Installed `qforge version`, benchmark registry, SSH calculation, and run verification passed.
- Installed benchmark resources for H2O, Si, Fe, SrTiO3, and MnAs were verified.
- Streamlit Web Studio health endpoint returned `ok` in the optional web environment.

## CLI smoke workflow

A two-task durable workflow executed successfully:

1. SSH tight-binding calculation;
2. dependent Ising mean-field calculation.

Both task runs were saved using atomic run directories and passed manifest verification.

## Deliberately not claimed

- GPAW production DFT was not executed for this release build.
- PySCF, AkaiKKR, and TRIQS scientific regression calculations were not executed.
- Cross-platform GitHub Actions are configured but cannot execute until the repository is published.
- The release workflow is prepared for PyPI Trusted Publishing but no PyPI project or publisher identity was configured here.
- A software test pass does not make a result publication-ready; scientific convergence and review gates remain mandatory.
