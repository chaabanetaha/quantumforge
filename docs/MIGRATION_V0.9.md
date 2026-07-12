# Migration from 0.8 to 0.9

Existing YAML inputs and built-in method slugs remain compatible.

Changes:

- saved results now include a `scientific` record;
- run directories include `manifest.json` and SHA-256 hashes;
- provenance includes dependency versions and controlled environment variables;
- `qforge doctor` checks the local installation;
- `qforge project-init`, `project-list`, and `review` manage local provenance;
- `qforge run --project-root .` registers a run in the project database.

Old run folders remain readable but lack the new manifest and classification.
Do not label old runs publication-ready without reconstructing their
convergence and review evidence.
