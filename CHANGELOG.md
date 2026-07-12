# Changelog

All notable changes to QuantumForge are documented here. The project follows semantic versioning from 1.0 onward.

## [1.1.0] - 2026-07-12

### Added
- Student-facing MnAs paper-reproduction case study based on Phys. Rev. B 74, 214422 (2006).
- `qforge benchmark-mnas-case-study` command with CSV/JSON outputs and generated transition figures.
- Audited MnAs benchmark data, structure/DOS/Monte Carlo figures, protocol, and reproduction script.
- Explicit comparison table separating literature, archived backend, and calibrated-model results.
- LinkedIn community post draft focused on hands-on reproducibility and scientific claim boundaries.

### Changed
- Windows-safe optional use of the Unix-only `resource` module in SrTiO3 and MnAs benchmark code.
- Documentation now presents paper reproduction as a learning ladder rather than a one-number validation exercise.

### Scientific limitations
- The bundled GPAW MnAs checkpoint is a pilot, not a converged phase-stability calculation.
- The 318.42 K spin-structure crossing uses a calibrated onsite structural bias and is not a parameter-free transition prediction.
- Short-run cooling produces an overlarge hysteresis indicator, retained as an uncertainty and model-diagnostic result.

## [1.0.0] - 2026-07-12

### Added
- Durable SQLite workflow queue with dependency ordering, task state, cancellation requests, and retry/resume.
- `workflow-submit`, `workflow-run`, `workflow-list`, `workflow-show`, `workflow-cancel`, and `workflow-resume` commands.
- Frozen validation registry for H2O, Si, Fe, SrTiO3, and MnAs.
- `benchmarks-list` and `benchmark-describe` commands.
- Run-integrity verification through `qforge verify-run`.
- Auditable environment export through `qforge env-export`.
- GitHub-ready CI, package, documentation, and release workflows.
- Issue templates for bugs, features, and scientific validation.
- Public API, benchmark policy, release, support, and publishing documentation.

### Changed
- Version promoted from beta to production/stable.
- Public documentation now treats scientific classification and review evidence as stable contracts.
- CI covers Python 3.10-3.13 on Windows, Linux, and macOS.

### Limitations
- The v1.0 durable executor runs local foreground tasks and is not a distributed scheduler.
- External backend task execution remains adapter-gated; missing or unvalidated backends are blocked.
- The five validation entries are frozen specifications; full backend regression execution depends on the corresponding installed backend and reference datasets.
