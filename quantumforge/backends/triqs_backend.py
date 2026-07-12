from __future__ import annotations

import importlib.util

from quantumforge.backends.base import BackendStatus


def status() -> BackendStatus:
    available = importlib.util.find_spec("triqs") is not None
    return BackendStatus(
        name="TRIQS",
        available=available,
        purpose="Research impurity solvers and DFT+DMFT workflows",
        detail="TRIQS Python package detected." if available else "TRIQS is not installed in this environment.",
        install_hint="Use the official Ubuntu packages or documented source build; this is an advanced optional backend.",
    )
