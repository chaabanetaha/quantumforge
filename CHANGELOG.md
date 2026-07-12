# Changelog

All notable changes to QuantumForge are documented here. The project follows semantic versioning from 1.0 onward.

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
