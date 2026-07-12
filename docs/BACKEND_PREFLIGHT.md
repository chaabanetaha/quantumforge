# Backend preflight

`qforge doctor` distinguishes package installation from scientific
readiness. For example, GPAW periodic DFT requires:

- GPAW Python module;
- ASE Python module;
- verified GPAW datasets;
- a suitable Linux/WSL environment on Windows;
- enough disk and memory for the requested calculation.

Use:

```bash
qforge doctor
qforge doctor --json > doctor.json
qforge backends
```

A backend can be installed but not usable. The UI and executor should use
capabilities, not package names, when enabling actions.
