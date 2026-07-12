# Benchmark policy

QuantumForge freezes benchmark specifications separately from executable backend results.

## Included in 1.0

- H2O: molecular HF/DFT
- diamond Si: semiconductor bands and DOS
- BCC Fe: magnetic metal
- cubic SrTiO3: oxide perovskite
- hexagonal MnAs: magnetic metal and Monte Carlo mapping

## Acceptance requirements

A benchmark result must record:

- exact structure and checksum;
- backend and version;
- basis, dataset/pseudopotential, functional/model, mesh, smearing, and convergence thresholds;
- observable definition and units;
- reference source;
- absolute or relative tolerance;
- runtime and hardware profile;
- scientific classification and unresolved limitations.

Changing a reference value or tolerance requires a scientific-validation pull request and independent review.
