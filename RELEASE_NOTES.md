# QuantumForge 1.1 release notes

QuantumForge 1.1 adds a complete, student-facing MnAs paper-reproduction use case while preserving the v1.0 scientific contract.

## Main addition

The new `qforge benchmark-mnas-case-study` command turns a published MnAs study into an auditable learning workflow. It produces a raw Monte Carlo result, benchmark CSV, summary JSON, and figures. The repository includes the target paper values, an archived PAW-PBE pilot checkpoint, finite-size and proposal tests, hysteresis evidence, parameter sensitivity, and a clear statement of which quantities are calibrated.

## Why this matters

The use case is designed around a stronger definition of reproducibility: a student should be able to rebuild the structure, rerun a tractable calculation, compare observables, identify model assumptions, vary parameters, and explain why a close number does not automatically establish predictive validity.

## Compatibility fix

The SrTiO3 and MnAs benchmark modules now import the Unix-only `resource` module optionally, allowing test collection and benchmark use on native Windows.

## Publication boundary

The archived MnAs DFT checkpoint is a pilot. The spin-structure transition is a calibrated reduced-model result. Neither is represented as a converged, parameter-free reproduction of the full first-order magnetostructural transition.
