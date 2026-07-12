from __future__ import annotations

import hashlib
import importlib.metadata
import json
import os
import platform
import sys
from datetime import datetime, timezone
from typing import Any

from quantumforge import __version__

_TRACKED_DISTRIBUTIONS = (
    "quantumforge-laptop",
    "numpy",
    "scipy",
    "matplotlib",
    "PyYAML",
    "typer",
    "rich",
    "threadpoolctl",
    "streamlit",
    "ase",
    "gpaw",
    "pyscf",
)
_TRACKED_ENVIRONMENT = (
    "OMP_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
    "GPAW_SETUP_PATH",
    "AKAIKKR_SPECX",
)


def configuration_hash(method: str, parameters: dict[str, Any]) -> str:
    payload = json.dumps({"method": method, "parameters": parameters}, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(payload.encode()).hexdigest()[:16]


def software_versions() -> dict[str, str]:
    versions: dict[str, str] = {}
    for distribution in _TRACKED_DISTRIBUTIONS:
        try:
            versions[distribution] = importlib.metadata.version(distribution)
        except importlib.metadata.PackageNotFoundError:
            continue
    return versions


def build_provenance(method: str, parameters: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": "2.0",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "quantumforge_version": __version__,
        "method": method,
        "configuration_hash": configuration_hash(method, parameters),
        "python": sys.version,
        "python_executable": sys.executable,
        "virtual_environment": sys.prefix != sys.base_prefix,
        "platform": platform.platform(),
        "system": platform.system(),
        "release": platform.release(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "logical_cpus": os.cpu_count(),
        "software_versions": software_versions(),
        "controlled_environment": {key: os.environ[key] for key in _TRACKED_ENVIRONMENT if key in os.environ},
    }
