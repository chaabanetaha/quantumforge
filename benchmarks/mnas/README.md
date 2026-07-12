# MnAs hexagonal case study: can a student reproduce a paper and understand it?

This use case turns the 2006 first-principles MnAs study by Sandratskii and Sasioglu into an auditable student workflow. The objective is not to imitate a figure by copying parameters blindly. It is to let a student inspect the structure, run a tractable model, compare observables, challenge assumptions, and explain why agreement or disagreement occurs.

## What the paper establishes

For low-temperature alpha-MnAs, the paper uses the hexagonal NiAs structure and reports `a = 7.039 bohr`, `c/a = 1.534`, a Mn moment of `3.32 mu_B`, an induced As moment of `-0.10 mu_B`, and a measured total moment near `3.4 mu_B` per formula unit. It reports MFA and RPA magnetic scales of 711 K and 574 K for alpha-MnAs, while the first-order alpha-to-beta transition occurs near 313 K.

The deeper lesson is more important than a single number: despite well-defined Mn moments, MnAs is not quantitatively captured by a rigid Heisenberg model because the induced As polarization changes nonlinearly as the Mn spin configuration changes.

## QuantumForge benchmark results

| Observable | Paper/reference | QuantumForge | Difference | Scientific class |
|---|---:|---:|---:|---|
| Lattice `a` | 3.72488 A | 3.72400 A | -0.00088 A (-0.024%) | archived backend checkpoint |
| Lattice `c` | 5.71396 A | 5.71300 A | -0.00096 A (-0.017%) | archived backend checkpoint |
| Mn local moment | 3.32 mu_B | 3.4546 mu_B | +0.1346 mu_B (+4.05%) | archived backend checkpoint |
| As induced moment | -0.10 mu_B | -0.1167 mu_B | -0.0167 mu_B | archived backend checkpoint |
| Total moment | 3.4 mu_B/f.u. | 3.5198 mu_B/f.u. | +0.1198 mu_B (+3.52%) | archived backend checkpoint |
| Transition indicator | 313 K | 318.42 K | +5.42 K (+1.73%) | calibrated reduced model |

The standard spin-structure run used a `6 x 6 x 4` lattice (144 sites), 15 temperatures from 280 to 350 K, seed 43, 35 equilibration sweeps and 70 measurement sweeps per temperature. It completed in about 6.34 seconds in the archived validation run.

## Figures

### Crystal structures

![Hexagonal and orthorhombic MnAs structures](figures/phase_structures.png)

### Spin-resolved DOS and projected DOS

![MnAs DOS and PDOS](figures/mnas_dos_pdos.png)

The executed PAW-PBE checkpoint is metallic in both spin channels. The Mn 3d and As 4p contributions make the induced As polarization visible rather than treating As as an inert spectator.

### Coupled phase fraction and hysteresis

![Phase fraction and hysteresis](figures/phase_fraction_hysteresis.png)

The heating crossing for the 6 x 6 x 4 run is 318.42 K. The shorter cooling run gives 345 K, exposing an overlarge 32.57 K hysteresis indicator. This is not hidden: it is evidence that the cooperative structural parameters are too strong for a quantitative hysteresis prediction.

### Parameter sensitivity

![Parameter sensitivity](figures/parameter_sensitivity.png)

Near the selected structural bias, the transition indicator changes by roughly -7.52 K per meV. A student can therefore see immediately that a close transition temperature does not prove predictive power.

## Reproduce it

```bash
qforge benchmark-mnas-case-study --profile standard --seed 43 --output runs/mnas-case-study
```

The output contains JSON, a CSV comparison table, and two generated figures. See [BENCHMARK_PROTOCOL.md](BENCHMARK_PROTOCOL.md) for the full learning sequence.

## Honest conclusion

A student can reproduce meaningful parts of the paper: the structure, metallic character, moment scale, exchange-model reasoning, and a transparent thermodynamic workflow. A student cannot claim a parameter-free reproduction of the first-order transition from this laptop model. That boundary is the educational value: the workflow teaches how published results depend on numerical representation, fitted parameters, model class, convergence, and physical assumptions.
