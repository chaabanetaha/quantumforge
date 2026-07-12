# MnAs benchmark protocol

## Target publication

L. M. Sandratskii and E. Sasioglu, "Unusual sequence of phase transitions in MnAs: First-principles study," Physical Review B 74, 214422 (2006), DOI: 10.1103/PhysRevB.74.214422.

## Reproduction ladder

1. **Structure checkpoint** - build alpha-MnAs in the NiAs prototype, space group P6_3/mmc, using the paper lattice constants.
2. **Electronic checkpoint** - compare an executed PAW-PBE pilot with the published metallic DOS and local moments.
3. **Exchange interpretation** - discuss why a simple Heisenberg model overestimates magnetic transition scales and misses induced-As feedback.
4. **Laptop thermodynamics** - run the coupled spin-structure reduced model with a fixed seed and explicit calibrated parameters.
5. **Uncertainty exercises** - vary lattice size, seed, structural bias, proposal coordinates, and heating/cooling schedule.

## Standard student run

```bash
python -m pip install -e ".[dev]"
qforge benchmark-mnas-case-study --profile standard --seed 43 --output runs/mnas-case-study
```

Equivalent repository script:

```bash
python benchmarks/mnas/reproduce.py --profile standard --seed 43
```

## Result classification

- Paper values: `literature_reference` or `experimental_reference`.
- Bundled GPAW values: `archived_backend_checkpoint` and `unconverged_pilot`.
- Spin-structure transition: `calibrated_reduced_model`.

The 313 K paper transition is not predicted parameter-free. The onsite structural bias is calibrated in the transition region. The pedagogical objective is to reproduce the chain of reasoning and expose where model assumptions enter.
