# QuantumForge scientific contract

QuantumForge separates **calculation execution** from **scientific validity**.
A numerical result may be real and reproducible without being converged,
validated, or suitable for a publication claim.

Every stored result must carry one classification:

| Classification | Meaning |
|---|---|
| `teaching_model` | Transparent reduced model used for learning or algorithm tests. |
| `backend_calculation` | Output produced by an external scientific engine. |
| `calibrated_model` | Model containing parameters fitted to literature or experiment. |
| `literature_reference` | Value copied or digitized from a cited source. |
| `experimental_reference` | Measured value from a cited source. |
| `unconverged_pilot` | Executed calculation intentionally below production convergence. |
| `validated_result` | Numerically converged result that passed the declared validation protocol. |

Validation states are separate: `demonstration`, `pilot`,
`numerically_converged`, `scientifically_validated`, and
`publication_ready`.

`publication_ready` is allowed only when:

1. convergence is explicitly recorded;
2. all review gates are resolved;
3. a named reviewer has approved any chemistry- or model-specific choices;
4. evidence and references are attached;
5. limitations remain visible.

QuantumForge must not silently choose Hubbard U, charge state, spin
multiplicity, magnetic ordering, disorder treatment, pseudopotential
suitability, or a Monte Carlo Hamiltonian.
