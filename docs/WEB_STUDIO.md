# QuantumForge Studio v0.8

The web interface uses permanent left-sidebar workspaces:

1. **Home** — overview and recommended workflow.
2. **Material Builder** — periodic table, prototype selection, all-site coordinate editing, CIF upload/export.
3. **DFT Studio** — validated DFT planning, backend detection, core validation, ASE smoke testing, and GPAW pilot execution when installed.
4. **Monte Carlo Lab** — 2D Ising, 2D/3D anisotropic Ising, spherical Heisenberg, and MnAs coupled spin-structure Monte Carlo.
5. **Model Laboratory** — all non-MC reduced teaching solvers.
6. **Results & Runs** — current session and saved JSON files.
7. **Backends** — GPAW, PySCF, AkaiKKR, and TRIQS status.
8. **Documentation** — scientific contract and platform guidance.

## Launch

```powershell
python -m pip install -e ".[web,atoms]"
qforge-ui
```

For GPAW periodic DFT use WSL/Linux and install the `perovskite` or `magnetism` extra.
