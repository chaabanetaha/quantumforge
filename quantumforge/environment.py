from __future__ import annotations

import hashlib
import importlib.metadata
import json
import os
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from quantumforge import __version__


def environment_record() -> dict[str, Any]:
    distributions = sorted(
        (
            {"name": dist.metadata.get("Name", dist.metadata["Name"]), "version": dist.version}
            for dist in importlib.metadata.distributions()
            if dist.metadata.get("Name")
        ),
        key=lambda item: item["name"].lower(),
    )
    controlled = {
        name: os.environ.get(name)
        for name in (
            "OMP_NUM_THREADS",
            "OPENBLAS_NUM_THREADS",
            "MKL_NUM_THREADS",
            "NUMEXPR_NUM_THREADS",
            "GPAW_SETUP_PATH",
        )
        if os.environ.get(name) is not None
    }
    return {
        "schema_version": "1.0",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "quantumforge_version": __version__,
        "python": {
            "version": platform.python_version(),
            "implementation": platform.python_implementation(),
            "executable": sys.executable,
        },
        "platform": {
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "platform": platform.platform(),
        },
        "environment": controlled,
        "packages": distributions,
    }


def export_environment(path: str | Path) -> Path:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    payload = environment_record()
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    payload["record_sha256"] = hashlib.sha256(canonical).hexdigest()
    destination.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return destination
