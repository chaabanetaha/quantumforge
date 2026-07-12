# Architecture

```text
Student
  ├─ Streamlit local UI
  ├─ qforge CLI
  └─ Python API
        │
        ▼
Method Registry ── Lesson Catalog
        │
        ├─ Built-in reduced solvers
        │    ├─ quantum/statistical models
        │    ├─ numerical validation
        │    └─ generic result/plot schema
        │
        ├─ Run Store
        │    ├─ YAML input
        │    ├─ JSON result
        │    └─ provenance/hash
        │
        └─ Optional backend adapters
             ├─ PySCF
             ├─ GPAW + ASE
             ├─ AkaiKKR specx
             └─ TRIQS
```

## Design rules

1. **Honest layers:** teaching solvers and research backends have different labels.
2. **Laptop first:** defaults fit ordinary CPUs and memory; optional engines are not installed by default.
3. **No hidden parameters:** every numerical choice is serialized.
4. **Backend isolation:** external codes are invoked through narrow adapters.
5. **Deterministic by default:** stochastic methods expose and save their random seed.
6. **Generic outputs:** a method returns a summary, arrays, plot specifications, notes, and warnings.
7. **Extensibility:** a new module subclasses `TeachingMethod`, registers a slug, and adds lesson text and tests.

## Performance strategy

- Tridiagonal eigensolvers instead of dense diagonalization for 1D quantum grids.
- Analytic 2×2 Bloch Hamiltonians for tight binding.
- Vectorized checkerboard updates for Ising Monte Carlo.
- Small N² force loops for educational molecular dynamics.
- Energy-grid continuation for CPA roots.
- No database server; local immutable run directories.
- No background queue; calculations run synchronously and visibly.
