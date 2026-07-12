from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from quantumforge.backends.base import BackendStatus


def executable() -> str | None:
    configured = os.environ.get("AKAIKKR_SPECX")
    if configured and Path(configured).is_file():
        return configured
    return shutil.which("specx")


def status() -> BackendStatus:
    exe = executable()
    return BackendStatus(
        name="AkaiKKR",
        available=exe is not None,
        purpose="Real KKR-CPA calculations for crystalline and substitutionally disordered materials",
        detail=f"specx detected at {exe}" if exe else "specx executable not detected.",
        install_hint="Compile AkaiKKR separately and set AKAIKKR_SPECX=/absolute/path/to/specx",
    )


def run_input(input_file: str | Path, output_file: str | Path, timeout: int = 3600) -> dict:
    exe = executable()
    if not exe:
        raise RuntimeError(status().install_hint)
    input_file, output_file = Path(input_file), Path(output_file)
    with input_file.open("rb") as stdin, output_file.open("wb") as stdout:
        completed = subprocess.run([exe], stdin=stdin, stdout=stdout, stderr=subprocess.STDOUT, timeout=timeout, check=False)
    return {"returncode": completed.returncode, "input": str(input_file), "output": str(output_file), "executable": exe}
