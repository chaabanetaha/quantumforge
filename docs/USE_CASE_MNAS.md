# Use case: reproducing hexagonal MnAs

The complete benchmark, raw data, figures, and reproduction command are in [the repository benchmark folder](https://github.com/chaabanetaha/quantumforge/tree/main/benchmarks/mnas).

## Learning question

**Can a student reproduce a published result in a way that builds understanding rather than producing a black-box number?**

QuantumForge treats reproduction as a ladder: structure, observable, model, uncertainty, and claim boundary. The MnAs example is deliberately challenging because the reference paper itself shows that a rigid Heisenberg description has quantitative limits.

## Student outcome

A successful student should be able to:

- construct the NiAs-type P6_3/mmc cell;
- explain the sign and role of the induced As magnetic moment;
- compare a PAW-PBE pilot with published moment values;
- run a coupled spin-structure Monte Carlo model locally;
- separate calibrated agreement from parameter-free prediction;
- vary seed, lattice size, schedule, and structural bias;
- write a result statement that includes limitations.

## Standard command

```bash
qforge benchmark-mnas-case-study --profile standard --seed 43
```
