# Contributing to QuantumForge

1. Open an issue describing the scientific or software problem before a large change.
2. Keep teaching models separate from production backend adapters.
3. Add tests for numerical invariants, failure modes, and result classification.
4. Never add an automatic chemistry decision without a visible review gate.
5. Do not commit generated wavefunctions, proprietary datasets, credentials, or licensed executables.
6. Run `python -m pytest` and `python -m compileall -q quantumforge` before submitting.
7. Document the physical approximation, units, convergence requirements, and limitations.

A new material benchmark must include a reference source, exact inputs,
expected observables, numerical tolerances, runtime/memory records, and a clear
classification for every compared value.
