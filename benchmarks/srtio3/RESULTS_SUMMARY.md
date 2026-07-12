# Verified result summary

## What was actually run

A real PAW-PBE calculation of the five-atom cubic SrTiO3 cell was executed through GPAW 26.7.0 and ASE 3.29.0 using the QuantumForge v0.2 CLI.

| Quantity | Local pilot |
|---|---:|
| Lattice constant | 3.905 Å |
| Representation | LCAO `sz(dzp)` |
| k-mesh | 2×2×2 |
| Indirect gap | 1.0527 eV |
| Direct gap | 1.4241 eV |
| Total energy | −26.5575 eV/cell |
| Wall time | 5.93 s |
| Peak resident memory | 153.5 MB |

The environment had 4 GiB total memory. BLAS and OpenMP thread counts were limited to one to avoid laptop oversubscription.

## Comparison

| Value | Indirect gap (eV) | Difference from local pilot |
|---|---:|---:|
| Local QuantumForge/GPAW pilot | 1.0527 | — |
| Literature PBE96 | 1.81 | −0.7573 eV |
| Literature PBEsol | 1.83 | −0.7773 eV |
| Literature SCAN | 2.26 | −1.2073 eV |
| Literature HSE06 | 3.35 | −2.2973 eV |
| Experiment | 3.25 | −2.1973 eV |

Relative to the literature PBE96 gap, the pilot is approximately 41.8% lower. Relative to experiment, it is approximately 67.6% lower.

## Interpretation

This is a successful software and portability benchmark, but a failed accuracy benchmark by design. The coarse k-mesh and minimal localized basis are not converged. The result must not be used to claim that GPAW/PBE predicts a 1.05 eV SrTiO3 gap.

The next accepted result must use systematic convergence and should approach the literature PBE range before functional comparisons begin. The pilot is retained as the lowest-cost point on the accuracy–time curve.
