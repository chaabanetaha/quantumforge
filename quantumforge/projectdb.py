from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator


SCHEMA_VERSION = "1"


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class Project:
    id: str
    name: str
    root_path: str
    description: str
    created_utc: str
    status: str = "active"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class ProjectDatabase:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys=ON")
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
                CREATE TABLE IF NOT EXISTS projects (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    root_path TEXT NOT NULL UNIQUE,
                    description TEXT NOT NULL DEFAULT '',
                    created_utc TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'active'
                );
                CREATE TABLE IF NOT EXISTS runs (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    method TEXT NOT NULL,
                    classification TEXT NOT NULL,
                    validation_state TEXT NOT NULL,
                    status TEXT NOT NULL,
                    configuration_hash TEXT NOT NULL,
                    run_path TEXT NOT NULL,
                    parent_run_id TEXT,
                    summary_json TEXT NOT NULL DEFAULT '{}',
                    started_utc TEXT NOT NULL,
                    finished_utc TEXT,
                    FOREIGN KEY(project_id) REFERENCES projects(id),
                    FOREIGN KEY(parent_run_id) REFERENCES runs(id)
                );
                CREATE TABLE IF NOT EXISTS artifacts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    path TEXT NOT NULL,
                    sha256 TEXT NOT NULL,
                    size_bytes INTEGER NOT NULL,
                    created_utc TEXT NOT NULL,
                    FOREIGN KEY(run_id) REFERENCES runs(id)
                );
                CREATE TABLE IF NOT EXISTS reviews (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id TEXT NOT NULL,
                    run_id TEXT,
                    gate TEXT NOT NULL,
                    decision TEXT NOT NULL,
                    reviewer TEXT NOT NULL,
                    rationale TEXT NOT NULL,
                    created_utc TEXT NOT NULL,
                    FOREIGN KEY(project_id) REFERENCES projects(id),
                    FOREIGN KEY(run_id) REFERENCES runs(id)
                );
                """
            )
            db.execute("INSERT OR REPLACE INTO metadata(key, value) VALUES('schema_version', ?)", (SCHEMA_VERSION,))

    def create_project(self, name: str, root_path: str | Path, description: str = "") -> Project:
        root = str(Path(root_path).resolve())
        project = Project(str(uuid.uuid4()), name.strip(), root, description.strip(), _utcnow())
        if not project.name:
            raise ValueError("Project name cannot be empty.")
        with self.connect() as db:
            db.execute(
                "INSERT INTO projects(id, name, root_path, description, created_utc, status) VALUES(?,?,?,?,?,?)",
                (project.id, project.name, project.root_path, project.description, project.created_utc, project.status),
            )
        return project

    def list_projects(self) -> list[Project]:
        with self.connect() as db:
            rows = db.execute("SELECT * FROM projects ORDER BY created_utc DESC").fetchall()
        return [Project(**dict(row)) for row in rows]

    def project_for_root(self, root_path: str | Path) -> Project | None:
        root = str(Path(root_path).resolve())
        with self.connect() as db:
            row = db.execute("SELECT * FROM projects WHERE root_path=?", (root,)).fetchone()
        return Project(**dict(row)) if row else None

    def add_run(
        self,
        *,
        project_id: str,
        method: str,
        classification: str,
        validation_state: str,
        status: str,
        configuration_hash: str,
        run_path: str | Path,
        summary: dict[str, Any] | None = None,
        parent_run_id: str | None = None,
        started_utc: str | None = None,
        finished_utc: str | None = None,
        run_id: str | None = None,
    ) -> str:
        identifier = run_id or str(uuid.uuid4())
        with self.connect() as db:
            db.execute(
                """
                INSERT INTO runs(
                    id, project_id, method, classification, validation_state, status,
                    configuration_hash, run_path, parent_run_id, summary_json,
                    started_utc, finished_utc
                ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    identifier,
                    project_id,
                    method,
                    classification,
                    validation_state,
                    status,
                    configuration_hash,
                    str(Path(run_path).resolve()),
                    parent_run_id,
                    json.dumps(summary or {}, sort_keys=True),
                    started_utc or _utcnow(),
                    finished_utc,
                ),
            )
        return identifier

    def add_artifact(self, *, run_id: str, kind: str, path: str | Path, sha256: str, size_bytes: int) -> int:
        with self.connect() as db:
            cursor = db.execute(
                "INSERT INTO artifacts(run_id, kind, path, sha256, size_bytes, created_utc) VALUES(?,?,?,?,?,?)",
                (run_id, kind, str(Path(path)), sha256, int(size_bytes), _utcnow()),
            )
            return int(cursor.lastrowid)

    def add_review(
        self,
        *,
        project_id: str,
        gate: str,
        decision: str,
        reviewer: str,
        rationale: str,
        run_id: str | None = None,
    ) -> int:
        allowed = {"approved", "rejected", "deferred"}
        if decision not in allowed:
            raise ValueError(f"decision must be one of {sorted(allowed)}")
        if not reviewer.strip() or not rationale.strip():
            raise ValueError("Reviewer and rationale are required.")
        with self.connect() as db:
            cursor = db.execute(
                "INSERT INTO reviews(project_id, run_id, gate, decision, reviewer, rationale, created_utc) VALUES(?,?,?,?,?,?,?)",
                (project_id, run_id, gate, decision, reviewer.strip(), rationale.strip(), _utcnow()),
            )
            return int(cursor.lastrowid)

    def list_runs(self, project_id: str) -> list[dict[str, Any]]:
        with self.connect() as db:
            rows = db.execute("SELECT * FROM runs WHERE project_id=? ORDER BY started_utc DESC", (project_id,)).fetchall()
        result = []
        for row in rows:
            item = dict(row)
            item["summary"] = json.loads(item.pop("summary_json"))
            result.append(item)
        return result


def project_database_path(root: str | Path) -> Path:
    return Path(root).resolve() / ".quantumforge" / "project.db"
