# QuantumForge study plan: SrTiO3

**Study ID:** `srtio3-360daadab0`  
**Goal:** auto  
**Profile:** laptop  
**Recommended backend:** GPAW + ASE  
**Dimensionality:** 3D periodic crystal  
**Laptop assessment:** feasible

## Automatic inspection

| Field | Result |
|---|---|
| Formula | SrTiO3 |
| Reduced formula | SrTiO3 |
| Atoms | 5 |
| Cell volume | 59.54744262499999 Å³ |
| Minimum distance | 1.9524999999999995 Å |
| Initial k-mesh | [7, 7, 7] |
| Magnetic elements | Ti |
| Correlated elements | Ti |
| SOC elements | none detected |

**Material-family hints:** ABO3 perovskite candidate; correlated-electron candidate

## Mandatory scientific review

- [ ] Possible open-shell elements are present; confirm oxidation states before enabling spin polarization.
- [ ] Do not choose Hubbard U automatically; justify and scan any DFT+U values.

## Warnings

- No explicit symmetry-operation loop was found; atom sites were treated as a full unit cell.
- Metallic versus insulating character cannot be determined reliably from composition; run a pilot ground state and DOS.

## Proposed workflow

### 1. Validate and standardize the structure

Check cell, coordinates, overlaps, occupancies, composition, and dimensionality before expensive calculations.

- **ID:** `validate_structure`
- **Backend:** QuantumForge core
- **Depends on:** none
- **Outputs:** inspection.json, standardized_structure.cif
- **Validation:** no validation errors; minimum distance is physically plausible; occupancies are explicitly resolved
- **Review gate:** Resolve every item in inspection.review_required before publication.

```yaml
source: examples/materials/SrTiO3.cif
parser: quantumforge-cif
space_group_reported: P m -3 m
```

### 2. Run a low-cost ground-state classification

Determine whether the material is metallic, insulating, magnetic, or electronically unstable before selecting downstream tasks.

- **ID:** `pilot_ground_state`
- **Backend:** GPAW + ASE
- **Depends on:** validate_structure
- **Outputs:** pilot.gpw, pilot_summary.json, pilot_dos.csv
- **Validation:** SCF converged; electron count consistent; magnetic solutions compared when applicable

```yaml
representation: LCAO
basis: dzp
xc: PBE
kmesh:
- 7
- 7
- 7
spin_polarized: false
initial_magmoms_muB: REVIEW if spin-polarized
smearing_eV: 0.1
```

### 3. Converge basis, k-points, and smearing

Separate numerical error from functional error.

- **ID:** `numerical_convergence`
- **Backend:** GPAW + ASE
- **Depends on:** pilot_ground_state
- **Outputs:** convergence.csv, convergence.png, selected_numerics.yaml
- **Validation:** energy converged; forces converged; gap or Fermi-level DOS converged

```yaml
kmesh_sequence:
- - 5
  - 5
  - 5
- - 7
  - 7
  - 7
- - 9
  - 9
  - 9
representations:
- LCAO-sz(dzp)
- LCAO-dzp
smearing_eV:
- 0.05
- 0.1
- 0.2
energy_threshold_meV_atom: 2.0
```

### 4. Relax internal coordinates and, when justified, the cell

Remove large residual forces while preserving the intended phase and symmetry comparison.

- **ID:** `relax_structure`
- **Backend:** GPAW + ASE
- **Depends on:** numerical_convergence
- **Outputs:** relaxed.cif, relaxation.log
- **Validation:** forces below threshold; stress reported; phase identity retained or transition documented
- **Review gate:** Choose fixed-cell versus variable-cell relaxation based on the scientific question.

```yaml
force_threshold_eV_A: 0.03
cell_relaxation: REVIEW
symmetry_constraint: REVIEW
```

### 5. Calculate the production ground state

Create the wavefunction-preserving restart used by all downstream analyses.

- **ID:** `production_ground_state`
- **Backend:** GPAW + ASE
- **Depends on:** relax_structure
- **Outputs:** ground_state.gpw, ground_state.json
- **Validation:** SCF convergence tighter than pilot; restart reproducible; total magnetic moment recorded

```yaml
xc: PBE
save_wavefunctions: true
kmesh:
- 7
- 7
- 7
```

### 6. Calculate total and projected density of states

Resolve orbital contributions and classify the states at the band edges or Fermi level.

- **ID:** `dos_pdos`
- **Backend:** GPAW + ASE
- **Depends on:** production_ground_state
- **Outputs:** dos.csv, pdos.csv, dos_pdos.png
- **Validation:** DOS normalization checked; projection sum interpreted as approximate

```yaml
dense_kmesh_scale: 1.5
broadening_eV: 0.08
projections: all chemically relevant shells
```

### 7. Calculate a symmetry-aware band structure

Locate extrema and analyze dispersion along a standardized reciprocal-space path.

- **ID:** `band_structure`
- **Backend:** GPAW + ASE
- **Depends on:** production_ground_state
- **Outputs:** bands.csv, band_structure.png
- **Validation:** path labels verified; metal/gap classification agrees with DOS

```yaml
path: auto from standardized cell
fixed_density: true
```

### 8. Assess lattice stability

Check whether the relaxed phase is dynamically stable and identify soft structural modes.

- **ID:** `lattice_stability`
- **Backend:** ASE phonons + selected backend
- **Depends on:** production_ground_state
- **Outputs:** phonons.json, phonon_dispersion.png
- **Validation:** supercell convergence assessed; imaginary modes distinguished from numerical noise
- **Review gate:** Full phonon dispersions may exceed laptop limits; approve the supercell and sampling strategy.

```yaml
supercell: REVIEW
displacement_A: 0.01
gamma_only_pilot: true
```

### 9. Test correlation treatments

Quantify whether PBE conclusions depend on DFT+U or a higher-level functional.

- **ID:** `correlation_sensitivity`
- **Backend:** GPAW + ASE
- **Depends on:** production_ground_state
- **Outputs:** correlation_scan.csv, correlation_comparison.png
- **Validation:** U values sourced or calculated; no single fitted U presented as universal
- **Review gate:** Hubbard U cannot be inferred from the structure file and requires scientific approval.

```yaml
methods:
- PBE
- DFT+U scan
U_eV: REVIEW
double_counting: document
```

## Installation

```bash
pip install 'quantumforge-laptop[atoms]'  # add GPAW separately or use the perovskite/magnetism extra
```

## Scientific contract

This file is a proposed calculation plan, not a claim that the material is converged or that every inferred setting is physically correct. Resolve the review gates, run convergence studies, retain raw outputs, and compare against independent evidence before publication.
