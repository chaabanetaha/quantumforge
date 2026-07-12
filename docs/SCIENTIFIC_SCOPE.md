# Scientific Scope and Boundaries

## What the built-in layer can support

- Classroom derivations connected directly to runnable algorithms.
- Parameter sweeps and qualitative phase trends.
- Numerical-method exercises and convergence studies.
- Comparison of approximation levels on exactly solvable toy systems.
- Preparation for real engines through matching vocabulary and workflow structure.

## What requires an external backend

| Topic | Built-in role | Research route |
|---|---|---|
| Hartree–Fock | Hubbard dimer | PySCF molecular/periodic HF |
| LDA/GGA/meta-GGA/hybrid | Functional ingredients and proxies | PySCF/Libxc or GPAW |
| DFT+U | Occupation correction term | GPAW or another validated DFT code |
| Pseudopotential | Smoothing concept | Validated pseudopotential libraries and DFT engine |
| PAW | Transformation identity | GPAW datasets and converged calculation |
| KKR/CPA | Scalar Green-function alloy model | AkaiKKR |
| DMFT | Hubbard-I Bethe lattice | TRIQS with a suitable impurity solver |
| Molecular dynamics | Lennard–Jones NVE | ASE + validated calculator or specialized MD code |

## Validation ladder

1. Dimensional and normalization checks.
2. Solver residuals and conservation laws.
3. Grid, size, time-step, and sampling convergence.
4. Comparison to analytic or exact reduced-model results.
5. Cross-code/backend comparison.
6. Comparison with experiment only after numerical and model uncertainty are stated.

## Coupled MnAs spin-structure Monte Carlo

The `mnas_spin_lattice_mc` method uses a binary structural state and classical unit-vector spins. It can model cooperative phase switching and hysteresis, but its transition temperature is not an independent prediction because the structural bias is calibrated. Results must be labeled as reduced-model calculations. Parameter-free claims require converged hexagonal and orthorhombic DFT energetics, noncollinear exchange mapping, spin-orbit anisotropy, phonons, and explicit displacement-dependent exchange.
