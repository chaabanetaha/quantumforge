from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class WorkflowState(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    BLOCKED = "blocked"


class TaskState(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    BLOCKED = "blocked"


@dataclass(slots=True)
class TaskSpec:
    id: str
    name: str
    task_type: str
    payload: dict[str, Any]
    depends_on: list[str] = field(default_factory=list)
    required_capabilities: list[str] = field(default_factory=list)
    max_attempts: int = 1

    def validate(self) -> list[str]:
        issues: list[str] = []
        if not self.id.strip():
            issues.append("Task id cannot be empty.")
        if not self.name.strip():
            issues.append(f"Task {self.id!r} has no name.")
        if self.task_type not in {"builtin_method", "external_backend"}:
            issues.append(f"Task {self.id!r} has unsupported type {self.task_type!r}.")
        if self.max_attempts < 1:
            issues.append(f"Task {self.id!r} max_attempts must be at least 1.")
        if self.id in self.depends_on:
            issues.append(f"Task {self.id!r} cannot depend on itself.")
        return issues

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class WorkflowSpec:
    name: str
    tasks: list[TaskSpec]
    description: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)
    schema_version: str = "1.0"

    def validate(self) -> list[str]:
        issues: list[str] = []
        if not self.name.strip():
            issues.append("Workflow name cannot be empty.")
        ids = [task.id for task in self.tasks]
        if len(ids) != len(set(ids)):
            issues.append("Task ids must be unique.")
        known = set(ids)
        for task in self.tasks:
            issues.extend(task.validate())
            missing = set(task.depends_on) - known
            if missing:
                issues.append(f"Task {task.id!r} depends on unknown tasks: {sorted(missing)}")
        # Kahn-style cycle check.
        remaining = {task.id: set(task.depends_on) for task in self.tasks}
        while remaining:
            ready = {task_id for task_id, deps in remaining.items() if not deps}
            if not ready:
                issues.append("Workflow dependency graph contains a cycle.")
                break
            remaining = {
                task_id: deps - ready
                for task_id, deps in remaining.items()
                if task_id not in ready
            }
        return issues

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "name": self.name,
            "description": self.description,
            "metadata": self.metadata,
            "tasks": [task.to_dict() for task in self.tasks],
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "WorkflowSpec":
        tasks = [TaskSpec(**task) for task in payload.get("tasks", [])]
        spec = cls(
            name=str(payload.get("name", "")),
            description=str(payload.get("description", "")),
            metadata=dict(payload.get("metadata", {})),
            schema_version=str(payload.get("schema_version", "1.0")),
            tasks=tasks,
        )
        issues = spec.validate()
        if issues:
            raise ValueError("Invalid workflow specification: " + " ".join(issues))
        return spec
