# Universal study planner

## Design objective

`qforge study` converts an arbitrary supported structure into a transparent workflow proposal:

```text
structure file
  -> parse and validate
  -> classify dimensionality and chemistry
  -> estimate laptop cost and starting numerics
  -> construct a goal-aware dependency graph
  -> expose scientific review gates
  -> write a reproducible study manifest
```

## Commands

```bash
qforge study material.cif
qforge study material.cif --goal structural
qforge study material.cif --goal electronic --profile research
qforge study magnetic.vasp --goal magnetic
qforge study molecule.xyz --goal electronic
```

Options:

- `--goal`: `auto`, `electronic`, `structural`, `magnetic`, or `full`.
- `--profile`: `pilot`, `laptop`, or `research`.
- `--backend`: override the automatic GPAW/ASE or PySCF recommendation.
- `--no-ase`: test or use the lightweight native parser.
- `--strict`: return a nonzero status while warnings or review gates remain.
- `--overwrite`: update an existing study directory.

## Scientific review gates

The planner may suggest a workflow, but it does not silently approve:

- molecular charge and multiplicity;
- initial moments and candidate magnetic orderings;
- Hubbard U and double-counting conventions;
- partial-occupancy or alloy models;
- spin–orbit and noncollinear directions;
- phonon supercells;
- Ising or Heisenberg parameterizations.

Monte Carlo is deliberately downstream of validated exchange mapping. This prevents a generic spin simulation from being presented as a first-principles material prediction.

## Parser behavior

ASE is preferred when installed. The native fallback handles common CIF, XYZ, and POSCAR files. CIF symmetry operations are expanded when an explicit operation loop is present. If no operation loop is present, atom sites are treated as a full cell and a warning is recorded.

## Current boundary

The generated `run_study.py` validates and displays the ordered workflow. Automated backend execution will be added stage by stage after input schemas and scientific approval records are stabilized.
