# QuantumForge Terminal UI

QuantumForge 0.6 adds a branded, colorful terminal interface based on Rich. It is enabled automatically in an interactive terminal and remains static and log-safe when output is redirected.

## Preview

```bash
qforge demo-ui
```

For a fast non-animated preview:

```bash
qforge demo-ui --no-animate
```

## Global display controls

Global options must be placed before the command:

```bash
qforge --no-color list
qforge --plain study material.cif
qforge --no-banner run tight_binding_ssh
qforge --quiet run tight_binding_ssh --json --no-save
qforge --force-color demo-ui
```

- `--no-color`: disables ANSI colors while preserving readable tables.
- `--plain`: removes the banner, animation, and decorative panels.
- `--no-banner`: keeps the rich tables but hides the startup logo.
- `--quiet`: suppresses presentation output; use with `--json` for scripts.
- `--force-color`: forces color in captured demonstrations and compatible CI logs.

The standard `NO_COLOR` environment variable is respected. QuantumForge also supports:

```bash
export QFORGE_COLOR=always   # force color
export QFORGE_COLOR=never    # disable color
export QFORGE_COLOR=auto     # default terminal detection
```

## Interface blocks

The UI uses four consistent blocks:

1. **Brand banner** — version and laptop-first identity.
2. **Configuration overview** — material, method, backend, profile, and output.
3. **Workflow status** — spinners and progress for actual calculation stages.
4. **Scientific summary** — results, warnings, review gates, and saved artifacts.

Scientific review items use yellow panels. Validation failures use red panels. Successful completed runs use green panels. Informational tables use cyan and blue accents.

## Automation safety

The terminal presentation never replaces the saved scientific records. YAML inputs, JSON outputs, and provenance remain the source of truth.

For machine-facing execution, use:

```bash
qforge --quiet run METHOD --json --no-save
```

or redirect the normal command output; animations are automatically disabled when the output is not an interactive terminal.
