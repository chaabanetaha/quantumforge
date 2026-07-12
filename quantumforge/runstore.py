from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from quantumforge.projectdb import ProjectDatabase, project_database_path
from quantumforge.provenance import build_provenance, configuration_hash
from quantumforge.scientific import ScientificRecord, record_from_mapping


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, indent=2, allow_nan=False, default=str), encoding="utf-8")


def _scientific_record(result: dict[str, Any]) -> ScientificRecord:
    payload = result.get("scientific")
    return record_from_mapping(payload if isinstance(payload, dict) else None)


def save_run(
    method: str,
    parameters: dict[str, Any],
    result: dict[str, Any],
    root: str | Path = "runs",
    name: str | None = None,
    *,
    project_root: str | Path | None = None,
    parent_run_id: str | None = None,
) -> Path:
    """Save a run atomically with checksums and optional project registration."""

    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_name = name or f"{timestamp}-{method}-{configuration_hash(method, parameters)[:8]}"
    destination = root / run_name
    if destination.exists():
        raise FileExistsError(f"Run directory already exists: {destination}")

    scientific = _scientific_record(result)
    problems = scientific.validate()
    if problems:
        raise ValueError("Invalid scientific record: " + " ".join(problems))

    temporary = Path(tempfile.mkdtemp(prefix=f".{run_name}-", dir=root))
    try:
        (temporary / "input.yaml").write_text(
            yaml.safe_dump({"method": method, "parameters": parameters}, sort_keys=False),
            encoding="utf-8",
        )
        _write_json(temporary / "result.json", result)
        _write_json(temporary / "provenance.json", build_provenance(method, parameters))

        artifacts = []
        for path in sorted(temporary.iterdir()):
            if path.is_file():
                artifacts.append(
                    {
                        "name": path.name,
                        "kind": path.suffix.lstrip(".") or "file",
                        "sha256": _sha256(path),
                        "size_bytes": path.stat().st_size,
                    }
                )
        manifest = {
            "schema_version": "1.0",
            "run_id": run_name,
            "method": method,
            "configuration_hash": configuration_hash(method, parameters),
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "scientific": scientific.to_dict(),
            "artifacts": artifacts,
        }
        _write_json(temporary / "manifest.json", manifest)
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary.replace(destination)
    except Exception:
        shutil.rmtree(temporary, ignore_errors=True)
        raise

    if project_root is not None:
        project_root_path = Path(project_root).resolve()
        database = ProjectDatabase(project_database_path(project_root_path))
        project = database.project_for_root(project_root_path)
        if project is None:
            project = database.create_project(project_root_path.name, project_root_path)
        db_run_id = database.add_run(
            project_id=project.id,
            method=method,
            classification=scientific.classification.value,
            validation_state=scientific.validation_state.value,
            status="completed",
            configuration_hash=configuration_hash(method, parameters),
            run_path=destination,
            summary=result.get("summary", {}),
            parent_run_id=parent_run_id,
            finished_utc=datetime.now(timezone.utc).isoformat(),
            run_id=run_name,
        )
        for item in json.loads((destination / "manifest.json").read_text(encoding="utf-8"))["artifacts"]:
            database.add_artifact(
                run_id=db_run_id,
                kind=item["kind"],
                path=destination / item["name"],
                sha256=item["sha256"],
                size_bytes=item["size_bytes"],
            )
    return destination


def verify_run(path: str | Path) -> dict[str, Any]:
    """Verify a saved run manifest and all declared artifact checksums."""
    run_path = Path(path)
    manifest_path = run_path / "manifest.json"
    if not manifest_path.exists():
        return {
            "ok": False,
            "run": str(run_path),
            "errors": ["manifest.json is missing."],
            "artifacts": [],
        }
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {
            "ok": False,
            "run": str(run_path),
            "errors": [f"Could not read manifest.json: {exc}"],
            "artifacts": [],
        }
    errors: list[str] = []
    artifacts: list[dict[str, Any]] = []
    for item in manifest.get("artifacts", []):
        artifact_path = run_path / str(item.get("name", ""))
        record = {"name": item.get("name"), "ok": False}
        if not artifact_path.exists():
            errors.append(f"Missing artifact: {artifact_path.name}")
            record["error"] = "missing"
        else:
            actual_hash = _sha256(artifact_path)
            actual_size = artifact_path.stat().st_size
            expected_hash = item.get("sha256")
            expected_size = int(item.get("size_bytes", -1))
            record.update(
                {
                    "sha256": actual_hash,
                    "size_bytes": actual_size,
                    "ok": actual_hash == expected_hash and actual_size == expected_size,
                }
            )
            if actual_hash != expected_hash:
                errors.append(f"Checksum mismatch: {artifact_path.name}")
            if actual_size != expected_size:
                errors.append(f"Size mismatch: {artifact_path.name}")
        artifacts.append(record)
    scientific = record_from_mapping(manifest.get("scientific"))
    scientific_errors = scientific.validate()
    errors.extend(f"Scientific record: {message}" for message in scientific_errors)
    return {
        "ok": not errors,
        "run": str(run_path.resolve()),
        "run_id": manifest.get("run_id"),
        "method": manifest.get("method"),
        "errors": errors,
        "artifacts": artifacts,
        "scientific": scientific.to_dict(),
    }
