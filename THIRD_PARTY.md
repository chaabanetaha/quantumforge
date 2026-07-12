# Third-party software policy

QuantumForge Laptop's default package depends on NumPy, SciPy, Matplotlib, PyYAML, Typer, Rich, and Streamlit. Optional adapters detect or call PySCF, ASE/GPAW, AkaiKKR, and TRIQS, but this repository does not redistribute their source code, binaries, datasets, pseudopotentials, PAW setups, or examples.

Before redistribution, teaching institutions should review each dependency's current license and package the environment accordingly. Scientific publications must cite the actual computational engine and method papers used.

## Optional SrTiO3 benchmark

- ASE — GNU LGPL 2.1 or later.
- GPAW — GNU GPL 3 or later.
- GPAW PAW datasets — distributed by the GPAW project under their accompanying terms.

The benchmark source does not bundle external executables or copy PAW datasets into this repository.
