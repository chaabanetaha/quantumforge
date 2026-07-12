# Roadmap

## 1.0.x
- Correctness, documentation, and packaging fixes only.
- Expand workflow event inspection and UI presentation.
- Add signed checksum files to releases.

## 1.1
- Registered GPAW and PySCF task adapters.
- Backend-specific typed execution schemas.
- Process-level cancellation and checkpoint recovery where the backend supports it.
- Automated convergence campaigns.

## 1.2
- Executable scientific regression suite for the five frozen benchmarks.
- Pseudopotential/dataset registry with hashes, provenance, and license metadata.
- Benchmark dashboards and performance envelopes.

## 2.0
- Stable plugin API for third-party backends.
- Optional remote executors without changing scientific records.
- Major UI and database schema changes only through explicit migration tools.
