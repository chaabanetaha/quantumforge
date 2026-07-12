# Durable workflow engine

The v1.0 executor is a local, foreground, dependency-ordered runner.

## Guarantees

- workflow and task state are stored in SQLite;
- each task state is committed before execution and after completion;
- built-in method outputs use the normal atomic run-store format;
- failed and blocked tasks remain inspectable;
- cancellation is honored before the next task;
- retry/resume never overwrites a completed task directory.

## Non-goals

- cluster scheduling;
- remote execution;
- forcefully terminating arbitrary backend processes;
- automatic replacement of an unavailable backend with an approximate model.

## Specification

```yaml
schema_version: "1.0"
name: Example
tasks:
  - id: ssh
    name: SSH model
    task_type: builtin_method
    payload:
      method: tight_binding_ssh
      parameters: {}
    max_attempts: 2
```

External backend tasks must declare required capabilities and a registered adapter. Unregistered execution is blocked.
