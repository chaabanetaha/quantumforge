# Local project database

QuantumForge 0.9 introduces a local SQLite database at:

```text
<project>/.quantumforge/project.db
```

It records projects, runs, artifacts, parent-child relationships, hashes,
and human review decisions. Scientific data remain ordinary files; SQLite
is an index and provenance layer, not a proprietary data container.

## Commands

```bash
qforge project-init MnAs --root . --description "MnAs reproduction"
qforge run monte_carlo_heisenberg_spherical --project-root .
qforge project-list --root .
qforge review "Exchange mapping" \
  --decision approved \
  --reviewer "Supervisor name" \
  --rationale "Independent configurations and residuals checked" \
  --root .
```

A review decision is append-only. Changing a scientific assumption should
create a new decision and, when relevant, a new child run.
