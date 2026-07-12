from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from quantumforge.workflow.models import TaskState, WorkflowSpec, WorkflowState

SCHEMA_VERSION = "1"


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def workflow_database_path(root: str | Path = ".") -> Path:
    return Path(root).resolve() / ".quantumforge" / "workflows.db"


class WorkflowStore:
    """SQLite-backed workflow queue designed for laptop-local execution."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path, timeout=30)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA journal_mode=WAL")
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def initialize(self) -> None:
        with self.connect() as db:
            db.executescript(
                """
                CREATE TABLE IF NOT EXISTS metadata (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS workflows (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    state TEXT NOT NULL,
                    specification_json TEXT NOT NULL,
                    metadata_json TEXT NOT NULL DEFAULT '{}',
                    created_utc TEXT NOT NULL,
                    started_utc TEXT,
                    finished_utc TEXT,
                    cancellation_requested INTEGER NOT NULL DEFAULT 0,
                    last_error TEXT
                );
                CREATE TABLE IF NOT EXISTS tasks (
                    id TEXT NOT NULL,
                    workflow_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    task_type TEXT NOT NULL,
                    state TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    dependencies_json TEXT NOT NULL,
                    required_capabilities_json TEXT NOT NULL,
                    attempts INTEGER NOT NULL DEFAULT 0,
                    max_attempts INTEGER NOT NULL DEFAULT 1,
                    output_path TEXT,
                    result_json TEXT,
                    started_utc TEXT,
                    finished_utc TEXT,
                    last_error TEXT,
                    PRIMARY KEY(id, workflow_id),
                    FOREIGN KEY(workflow_id) REFERENCES workflows(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    workflow_id TEXT NOT NULL,
                    task_id TEXT,
                    level TEXT NOT NULL,
                    event TEXT NOT NULL,
                    detail_json TEXT NOT NULL DEFAULT '{}',
                    created_utc TEXT NOT NULL,
                    FOREIGN KEY(workflow_id) REFERENCES workflows(id) ON DELETE CASCADE
                );
                """
            )
            db.execute(
                "INSERT OR REPLACE INTO metadata(key, value) VALUES('schema_version', ?)",
                (SCHEMA_VERSION,),
            )

    def submit(self, spec: WorkflowSpec, *, workflow_id: str | None = None) -> str:
        issues = spec.validate()
        if issues:
            raise ValueError("Invalid workflow specification: " + " ".join(issues))
        identifier = workflow_id or str(uuid.uuid4())
        created = _utcnow()
        with self.connect() as db:
            db.execute(
                """
                INSERT INTO workflows(
                    id, name, description, state, specification_json,
                    metadata_json, created_utc
                ) VALUES(?,?,?,?,?,?,?)
                """,
                (
                    identifier,
                    spec.name,
                    spec.description,
                    WorkflowState.QUEUED.value,
                    json.dumps(spec.to_dict(), sort_keys=True),
                    json.dumps(spec.metadata, sort_keys=True),
                    created,
                ),
            )
            for task in spec.tasks:
                db.execute(
                    """
                    INSERT INTO tasks(
                        id, workflow_id, name, task_type, state, payload_json,
                        dependencies_json, required_capabilities_json, max_attempts
                    ) VALUES(?,?,?,?,?,?,?,?,?)
                    """,
                    (
                        task.id,
                        identifier,
                        task.name,
                        task.task_type,
                        TaskState.PENDING.value,
                        json.dumps(task.payload, sort_keys=True),
                        json.dumps(task.depends_on),
                        json.dumps(task.required_capabilities),
                        task.max_attempts,
                    ),
                )
        self.add_event(identifier, None, "info", "workflow_submitted", {"name": spec.name})
        return identifier

    def add_event(
        self,
        workflow_id: str,
        task_id: str | None,
        level: str,
        event: str,
        detail: dict[str, Any] | None = None,
    ) -> int:
        with self.connect() as db:
            cursor = db.execute(
                "INSERT INTO events(workflow_id, task_id, level, event, detail_json, created_utc) VALUES(?,?,?,?,?,?)",
                (workflow_id, task_id, level, event, json.dumps(detail or {}, sort_keys=True), _utcnow()),
            )
            return int(cursor.lastrowid)

    def workflow(self, workflow_id: str) -> dict[str, Any] | None:
        with self.connect() as db:
            row = db.execute("SELECT * FROM workflows WHERE id=?", (workflow_id,)).fetchone()
            if row is None:
                return None
            tasks = db.execute(
                "SELECT * FROM tasks WHERE workflow_id=? ORDER BY rowid", (workflow_id,)
            ).fetchall()
        result = dict(row)
        result["specification"] = json.loads(result.pop("specification_json"))
        result["metadata"] = json.loads(result.pop("metadata_json"))
        result["cancellation_requested"] = bool(result["cancellation_requested"])
        result["tasks"] = [self._decode_task(dict(task)) for task in tasks]
        return result

    def list_workflows(self, limit: int = 100) -> list[dict[str, Any]]:
        with self.connect() as db:
            rows = db.execute(
                "SELECT * FROM workflows ORDER BY created_utc DESC LIMIT ?", (int(limit),)
            ).fetchall()
        result = []
        for row in rows:
            item = dict(row)
            item["metadata"] = json.loads(item.pop("metadata_json"))
            item.pop("specification_json")
            item["cancellation_requested"] = bool(item["cancellation_requested"])
            result.append(item)
        return result

    @staticmethod
    def _decode_task(task: dict[str, Any]) -> dict[str, Any]:
        task["payload"] = json.loads(task.pop("payload_json"))
        task["depends_on"] = json.loads(task.pop("dependencies_json"))
        task["required_capabilities"] = json.loads(task.pop("required_capabilities_json"))
        if task.get("result_json"):
            task["result"] = json.loads(task.pop("result_json"))
        else:
            task.pop("result_json", None)
            task["result"] = None
        return task

    def ready_tasks(self, workflow_id: str) -> list[dict[str, Any]]:
        workflow = self.workflow(workflow_id)
        if workflow is None:
            raise KeyError(workflow_id)
        states = {task["id"]: task["state"] for task in workflow["tasks"]}
        ready = []
        for task in workflow["tasks"]:
            if task["state"] != TaskState.PENDING.value:
                continue
            if all(states.get(dep) == TaskState.COMPLETED.value for dep in task["depends_on"]):
                ready.append(task)
        return ready

    def request_cancel(self, workflow_id: str) -> None:
        with self.connect() as db:
            cursor = db.execute(
                "UPDATE workflows SET cancellation_requested=1 WHERE id=?", (workflow_id,)
            )
            if cursor.rowcount == 0:
                raise KeyError(workflow_id)
        self.add_event(workflow_id, None, "warning", "cancellation_requested")

    def cancellation_requested(self, workflow_id: str) -> bool:
        with self.connect() as db:
            row = db.execute(
                "SELECT cancellation_requested FROM workflows WHERE id=?", (workflow_id,)
            ).fetchone()
        if row is None:
            raise KeyError(workflow_id)
        return bool(row[0])

    def update_workflow_state(
        self,
        workflow_id: str,
        state: WorkflowState | str,
        *,
        error: str | None = None,
    ) -> None:
        value = state.value if isinstance(state, WorkflowState) else str(state)
        started = _utcnow() if value == WorkflowState.RUNNING.value else None
        finished = _utcnow() if value in {
            WorkflowState.COMPLETED.value,
            WorkflowState.FAILED.value,
            WorkflowState.CANCELLED.value,
            WorkflowState.BLOCKED.value,
        } else None
        with self.connect() as db:
            if started:
                db.execute(
                    "UPDATE workflows SET state=?, started_utc=COALESCE(started_utc, ?), last_error=? WHERE id=?",
                    (value, started, error, workflow_id),
                )
            elif finished:
                db.execute(
                    "UPDATE workflows SET state=?, finished_utc=?, last_error=? WHERE id=?",
                    (value, finished, error, workflow_id),
                )
            else:
                db.execute(
                    "UPDATE workflows SET state=?, last_error=? WHERE id=?",
                    (value, error, workflow_id),
                )

    def update_task_state(
        self,
        workflow_id: str,
        task_id: str,
        state: TaskState | str,
        *,
        result: dict[str, Any] | None = None,
        output_path: str | Path | None = None,
        error: str | None = None,
        increment_attempt: bool = False,
    ) -> None:
        value = state.value if isinstance(state, TaskState) else str(state)
        started = _utcnow() if value == TaskState.RUNNING.value else None
        finished = _utcnow() if value in {
            TaskState.COMPLETED.value,
            TaskState.FAILED.value,
            TaskState.CANCELLED.value,
            TaskState.BLOCKED.value,
        } else None
        with self.connect() as db:
            existing = db.execute(
                "SELECT attempts FROM tasks WHERE workflow_id=? AND id=?", (workflow_id, task_id)
            ).fetchone()
            if existing is None:
                raise KeyError((workflow_id, task_id))
            attempts = int(existing[0]) + (1 if increment_attempt else 0)
            db.execute(
                """
                UPDATE tasks SET state=?, attempts=?, output_path=COALESCE(?, output_path),
                    result_json=COALESCE(?, result_json), last_error=?,
                    started_utc=COALESCE(started_utc, ?), finished_utc=COALESCE(?, finished_utc)
                WHERE workflow_id=? AND id=?
                """,
                (
                    value,
                    attempts,
                    str(output_path) if output_path else None,
                    json.dumps(result, sort_keys=True, default=str) if result is not None else None,
                    error,
                    started,
                    finished,
                    workflow_id,
                    task_id,
                ),
            )

    def reset_failed(self, workflow_id: str) -> int:
        with self.connect() as db:
            cursor = db.execute(
                """
                UPDATE tasks SET state=?, last_error=NULL, finished_utc=NULL
                WHERE workflow_id=? AND state IN (?, ?, ?)
                    AND attempts < max_attempts
                """,
                (
                    TaskState.PENDING.value,
                    workflow_id,
                    TaskState.FAILED.value,
                    TaskState.BLOCKED.value,
                    TaskState.CANCELLED.value,
                ),
            )
            db.execute(
                "UPDATE workflows SET state=?, cancellation_requested=0, finished_utc=NULL, last_error=NULL WHERE id=?",
                (WorkflowState.QUEUED.value, workflow_id),
            )
            return int(cursor.rowcount)
