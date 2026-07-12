from __future__ import annotations

import importlib.metadata
import importlib.util
import os
import platform
from dataclasses import asdict, dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Iterable

from quantumforge.backends import all_statuses


class Capability(str, Enum):
    STRUCTURE_IO = "structure_io"
    MOLECULAR_HF = "molecular_hf"
    MOLECULAR_DFT = "molecular_dft"
    PERIODIC_DFT = "periodic_dft"
    DOS = "dos"
    BAND_STRUCTURE = "band_structure"
    FORCES = "forces"
    DFT_U = "dft_u"
    KKR_CPA = "kkr_cpa"
    DMFT = "dmft"


@dataclass(slots=True)
class Check:
    id: str
    ok: bool
    message: str
    severity: str = "error"
    hint: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class BackendReport:
    backend_id: str
    name: str
    installed: bool
    usable: bool
    version: str | None
    capabilities: list[str]
    checks: list[Check] = field(default_factory=list)
    install_hint: str = ""

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["checks"] = [item.to_dict() for item in self.checks]
        return payload


_BACKEND_CAPABILITIES: dict[str, tuple[Capability, ...]] = {
    "pyscf": (Capability.MOLECULAR_HF, Capability.MOLECULAR_DFT),
    "gpaw": (
        Capability.STRUCTURE_IO,
        Capability.PERIODIC_DFT,
        Capability.DOS,
        Capability.BAND_STRUCTURE,
        Capability.FORCES,
        Capability.DFT_U,
    ),
    "akaikkr": (Capability.KKR_CPA,),
    "triqs": (Capability.DMFT,),
}


def _package_version(distribution: str) -> str | None:
    try:
        return importlib.metadata.version(distribution)
    except importlib.metadata.PackageNotFoundError:
        return None


def _gpaw_report(status: Any) -> BackendReport:
    gpaw_installed = importlib.util.find_spec("gpaw") is not None
    ase_installed = importlib.util.find_spec("ase") is not None
    checks = [
        Check("gpaw_module", gpaw_installed, "GPAW Python module detected." if gpaw_installed else "GPAW is not installed.", hint=status.install_hint),
        Check("ase_module", ase_installed, "ASE Python module detected." if ase_installed else "ASE is not installed.", hint="pip install 'quantumforge-laptop[atoms]'"),
    ]
    setup_path = os.environ.get("GPAW_SETUP_PATH")
    setup_ok = bool(setup_path and Path(setup_path).exists())
    checks.append(
        Check(
            "gpaw_datasets",
            setup_ok,
            f"GPAW_SETUP_PATH={setup_path}" if setup_ok else "GPAW datasets were not verified from GPAW_SETUP_PATH.",
            severity="warning",
            hint="Run 'gpaw info' in the target Linux/WSL environment and install GPAW datasets before production DFT.",
        )
    )
    if platform.system() == "Windows":
        checks.append(
            Check(
                "windows_environment",
                False,
                "Native Windows is not the recommended production GPAW environment.",
                severity="warning",
                hint="Use WSL2/Ubuntu or Linux for periodic GPAW calculations.",
            )
        )
    usable = gpaw_installed and ase_installed and setup_ok
    return BackendReport(
        backend_id="gpaw",
        name=status.name,
        installed=gpaw_installed,
        usable=usable,
        version=_package_version("gpaw"),
        capabilities=[item.value for item in _BACKEND_CAPABILITIES["gpaw"]],
        checks=checks,
        install_hint=status.install_hint,
    )


def reports() -> list[BackendReport]:
    detected = all_statuses()
    result: list[BackendReport] = []
    for status in detected:
        lower = status.name.lower()
        if "gpaw" in lower:
            result.append(_gpaw_report(status))
            continue
        if "pyscf" in lower:
            backend_id, distribution = "pyscf", "pyscf"
        elif "akaikkr" in lower:
            backend_id, distribution = "akaikkr", "akaikkr"
        else:
            backend_id, distribution = "triqs", "triqs"
        result.append(
            BackendReport(
                backend_id=backend_id,
                name=status.name,
                installed=bool(status.available),
                usable=bool(status.available),
                version=_package_version(distribution),
                capabilities=[item.value for item in _BACKEND_CAPABILITIES[backend_id]],
                checks=[Check(f"{backend_id}_availability", bool(status.available), status.detail, hint=status.install_hint)],
                install_hint=status.install_hint,
            )
        )
    return result


def find_backend(backend_id: str) -> BackendReport:
    for report in reports():
        if report.backend_id == backend_id:
            return report
    raise KeyError(backend_id)


def providers(capability: Capability | str, *, usable_only: bool = True) -> list[BackendReport]:
    value = capability.value if isinstance(capability, Capability) else str(capability)
    return [
        item
        for item in reports()
        if value in item.capabilities and (item.usable or not usable_only)
    ]


def preflight(required: Iterable[Capability | str]) -> list[Check]:
    checks: list[Check] = []
    for capability in required:
        value = capability.value if isinstance(capability, Capability) else str(capability)
        available = providers(value, usable_only=True)
        checks.append(
            Check(
                id=f"capability_{value}",
                ok=bool(available),
                message=(
                    f"Capability '{value}' is provided by {', '.join(item.name for item in available)}."
                    if available
                    else f"No usable backend currently provides capability '{value}'."
                ),
                hint=None if available else "Install and validate a compatible optional backend before execution.",
            )
        )
    return checks
