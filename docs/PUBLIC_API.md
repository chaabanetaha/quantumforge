# Public API stability

QuantumForge 1.0 considers the following interfaces stable within the 1.x series:

- CLI command names and documented exit-code meanings;
- `MethodResult`, `PlotSpec`, and `ScientificRecord` serialized fields;
- run directory files: `input.yaml`, `result.json`, `provenance.json`, `manifest.json`;
- workflow specification schema 1.0;
- validation-registry serialized fields;
- `qforge study` generated `study.yaml` schema unless a migration is supplied.

Internal modules, UI layout, database indexes, and undocumented helper functions may change in minor releases.

## Compatibility promise

- Patch releases fix defects without intentionally changing valid results.
- Minor releases may add fields but should continue reading earlier 1.x records.
- Breaking schema changes require migration tooling and a major-version increment.
