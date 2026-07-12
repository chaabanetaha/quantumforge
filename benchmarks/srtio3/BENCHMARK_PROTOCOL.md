# Publication-grade SrTiO3 protocol

## Research question

How accurately can an ordinary laptop reproduce the structural and electronic properties of cubic SrTiO3 using a fully open-source PAW-DFT workflow, and what accuracy–time trade-off is introduced by LCAO, finite-difference, and plane-wave representations?

This framing adds a reproducible computational-methods contribution. Repeating one established PBE calculation without a convergence and cost study is not sufficient novelty by itself.

## Phase 0 — installation validation

Run the pilot profile. Acceptance criteria:

- calculation terminates normally;
- result and GPAW log are stored;
- chemical composition and symmetry are correct;
- the VBM occurs at R and CBM at Γ on a mesh that includes those points;
- runtime and peak memory are recorded.

The numerical values are not accepted as physical predictions in this phase.

## Phase 1 — representation convergence

Perform independent convergence studies for:

- LCAO basis: `sz(dzp)` → `dzp` and any larger validated basis available;
- finite-difference grid spacing: 0.30, 0.25, 0.22, 0.20, 0.18 Å;
- plane-wave cutoff: 300, 400, 500, 600, 650 eV;
- k-mesh: 4×4×4, 6×6×6, 8×8×8, 10×10×10, 12×12×12;
- electronic smearing: 0.10, 0.05, 0.02 eV.

For each parameter, keep the others at the highest practical level and monitor:

- total energy per formula unit;
- pressure/stress;
- indirect and direct gaps;
- valence-band width;
- wall time and peak memory.

Proposed acceptance gates:

- total-energy change < 1 meV/f.u.;
- band-gap change < 20 meV;
- equilibrium lattice-constant change < 0.002 Å;
- bulk-modulus change < 2 GPa.

## Phase 2 — equation of state

For each accepted functional/representation pair:

1. Calculate at least nine volumes from −4% to +4% around the expected equilibrium volume.
2. Keep basis/grid/cutoff and k-point density consistent across volumes.
3. Fit Birch–Murnaghan and Vinet equations of state.
4. Report fit residuals and sensitivity to the fitted volume window.
5. Extract equilibrium lattice constant and bulk modulus.

Do not use the minimal LCAO pilot for the equation of state; basis-set Pulay effects make it unsuitable.

## Phase 3 — exchange-correlation ladder

Minimum laptop-feasible set:

- LDA;
- PBE;
- PBEsol;
- SCAN, provided GPAW is compiled with the required LibXC support;
- PBE+U and SCAN+U on Ti 3d, with U values treated as a sensitivity study rather than silently fitted.

HSE06 is retained as a literature target or optional high-cost single-point calculation. A typical laptop-first study should not claim HSE06/GW/BSE as a default workflow.

## Phase 4 — electronic structure

At the converged equilibrium structure:

- self-consistent ground state on the converged mesh;
- non-self-consistent band path Γ–X–M–Γ–R–X–M–R;
- total DOS and projected DOS;
- identify O 2p valence states and Ti t2g conduction-band edge;
- report indirect R→Γ and direct Γ→Γ gaps;
- include the complete Fermi-level and energy-alignment convention.

## Phase 5 — reproducibility and statistics

Each run must store:

- full input parameters;
- code and dataset versions;
- PAW setup fingerprints;
- random seeds, if relevant;
- CPU thread settings;
- wall time and memory;
- raw logs and restart files;
- checksums for all tabulated outputs.

Repeat representative calculations at least three times for runtime reporting. Quote median runtime and range, not a single favorable timing.

## Comparison targets

Primary literature target:

- PBE96: a0=3.938 Å, B0=167 GPa, Eg(indirect)=1.81 eV, Eg(direct)=2.18 eV.
- PBEsol: a0=3.896 Å, B0=185 GPa, Eg(indirect)=1.83 eV, Eg(direct)=2.19 eV.
- SCAN: a0=3.901 Å, B0=192 GPa, Eg(indirect)=2.26 eV, Eg(direct)=2.64 eV.
- HSE06: a0=3.896 Å, B0=191 GPa, Eg(indirect)=3.35 eV, Eg(direct)=3.73 eV.
- Experiment: a0=3.905 Å, B0=179 GPa, Eg(indirect)=3.25 eV, Eg(direct)=3.75 eV.

## Manuscript acceptance condition

The manuscript may describe the pilot as evidence of platform portability. It may not present pilot electronic values in the final accuracy table except as a deliberately underconverged baseline.
