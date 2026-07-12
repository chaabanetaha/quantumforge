from __future__ import annotations

import ctypes
import os
import platform
import shutil
import sqlite3
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from quantumforge.backend_manager import reports as backend_reports


@dataclass(slots=True)
class Diagnostic:
    id: str
    status: str
    message: str
    hint: str | None = None

    @property
    def ok(self) -> bool:
        return self.status in {"pass", "warning"}

    def to_dict(self) -> dict[str, Any]:
        return asdict(self) | {"ok": self.ok}


def _memory_gib() -> float | None:
    if sys.platform.startswith("linux"):
        try:
            for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
                if line.startswith("MemTotal:"):
                    return int(line.split()[1]) / 1024 / 1024
        except OSError:
            return None
    if sys.platform == "win32":
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]
        status = MEMORYSTATUSEX()
        status.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        try:
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
            return status.ullTotalPhys / 1024**3
        except Exception:
            return None
    return None


def _wsl_status() -> Diagnostic | None:
    if sys.platform != "win32":
        return None
    try:
        completed = subprocess.run(
            ["wsl.exe", "--status"],
            capture_output=True,
            text=True,
            timeout=8,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return Diagnostic("wsl", "warning", "WSL status could not be queried.", "Use WSL2/Ubuntu for production GPAW on Windows.")
    if completed.returncode == 0:
        return Diagnostic("wsl", "pass", "WSL is available to Windows.")
    return Diagnostic(
        "wsl",
        "warning",
        "WSL is not fully available or configured.",
        "Run 'wsl --install -d Ubuntu', reboot, and ensure CPU virtualization is enabled in UEFI/BIOS.",
    )


def run_doctor(path: str | Path = ".") -> dict[str, Any]:
    root = Path(path).resolve()
    diagnostics: list[Diagnostic] = []
    supported_python = (3, 10) <= sys.version_info[:2] < (3, 14)
    diagnostics.append(
        Diagnostic(
            "python_version",
            "pass" if supported_python else "fail",
            f"Python {platform.python_version()} detected.",
            None if supported_python else "Use Python 3.10–3.13 for this release.",
        )
    )
    diagnostics.append(
        Diagnostic(
            "virtual_environment",
            "pass" if sys.prefix != sys.base_prefix else "warning",
            "A virtual environment is active." if sys.prefix != sys.base_prefix else "No virtual environment was detected.",
            None if sys.prefix != sys.base_prefix else "Create and activate a project-specific virtual environment.",
        )
    )
    writable = os.access(root, os.W_OK)
    diagnostics.append(Diagnostic("workspace_writable", "pass" if writable else "fail", f"Workspace: {root}", None if writable else "Choose a writable project directory."))
    free_gib = shutil.disk_usage(root).free / 1024**3
    if free_gib > 1_000_000:
        diagnostics.append(
            Diagnostic(
                "disk_space",
                "warning",
                "Free disk space could not be measured reliably in this virtualized filesystem.",
                "Check free space on the host system; keep at least 2 GiB free for small workflows.",
            )
        )
    else:
        diagnostics.append(
            Diagnostic(
                "disk_space",
                "pass" if free_gib >= 2 else "warning",
                f"Free disk space: {free_gib:.2f} GiB.",
                None if free_gib >= 2 else "Keep at least 2 GiB free for environments and small calculation outputs.",
            )
        )
    memory = _memory_gib()
    if memory is not None:
        diagnostics.append(
            Diagnostic(
                "memory",
                "pass" if memory >= 8 else "warning",
                f"Physical memory: {memory:.2f} GiB.",
                None if memory >= 8 else "4 GiB supports core models; 8–16 GiB is recommended for student DFT workflows.",
            )
        )
    diagnostics.append(Diagnostic("cpu", "pass", f"Logical CPU count: {os.cpu_count() or 'unknown'}."))
    diagnostics.append(Diagnostic("sqlite", "pass", f"SQLite {sqlite3.sqlite_version} available."))
    wsl = _wsl_status()
    if wsl:
        diagnostics.append(wsl)
    backends = backend_reports()
    for backend in backends:
        diagnostics.append(
            Diagnostic(
                f"backend_{backend.backend_id}",
                "pass" if backend.usable else "warning",
                f"{backend.name}: {'usable' if backend.usable else 'not usable'}" + (f" (v{backend.version})" if backend.version else ""),
                None if backend.usable else backend.install_hint,
            )
        )
    return {
        "schema_version": "1.0",
        "platform": platform.platform(),
        "python": sys.version,
        "workspace": str(root),
        "diagnostics": [item.to_dict() for item in diagnostics],
        "backends": [item.to_dict() for item in backends],
        "ready_for_core": all(item.status != "fail" for item in diagnostics),
        "ready_for_periodic_dft": any(item.backend_id == "gpaw" and item.usable for item in backends),
    }
