# QuantumForge Material Studio

The Material Studio is the browser interface launched by:

```bash
qforge-ui
```

It is designed for students who want to begin from chemistry and crystallography rather than from a handwritten input file.

## Workflow

1. Select one or more chemical elements from the periodic table.
2. Choose a crystallographic prototype and assign the selected elements to its A, B, or X sites.
3. Review or edit the suggested lattice parameters.
4. Build and inspect the unit cell.
5. Download the generated CIF.
6. Generate a review-gated QuantumForge study plan.
7. Run core validation, a limited ASE EMT pipeline test, or an installed GPAW pilot.
8. Download a portable calculation bundle for Linux or WSL.

## Included prototypes

- Simple cubic, BCC, FCC, HCP, and diamond
- Rock salt, CsCl, zinc blende, wurtzite, and NiAs
- Rutile and fluorite
- Cubic perovskite ABX3

The prototypes are starting geometries. The suggested lattice parameters are editable geometric estimates and are not equilibrium predictions.

## Execution classes

### Core validation

Always available. It checks formula, cell volume, minimum distance, dimensionality, starting k-mesh, and review gates. It does not claim a physical electronic energy.

### ASE EMT smoke test

Available when ASE is installed and only for the elements supported by ASE's EMT calculator. It validates the structure-to-calculator pipeline and is explicitly labelled as an empirical demonstration.

### GPAW PAW-PBE pilot

Available when GPAW and ASE are installed. It runs a deliberately coarse LCAO calculation, saves a wavefunction-preserving restart, and reports energy, forces, and magnetic moments when requested. It is not publication-ready until numerical and physical convergence are documented.

## Scientific review gates

The interface never silently invents oxidation states, charge, multiplicity, Hubbard U, magnetic ordering, disorder treatment, spin-model parameters, or publication-level convergence thresholds. These decisions remain visible in the generated plan.
