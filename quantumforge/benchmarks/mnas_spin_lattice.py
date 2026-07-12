from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from quantumforge.methods.spin_lattice_mc import MnAsSpinLatticeMonteCarloMethod

PROFILES: dict[str, dict[str, Any]] = {
    "pilot": {
        "size_xy": 4, "size_z": 3, "t_min_K": 280.0, "t_max_K": 350.0, "t_points": 15,
        "equilibration_sweeps": 20, "measurement_sweeps": 40, "sample_every": 2,
    },
    "standard": {
        "size_xy": 6, "size_z": 4, "t_min_K": 280.0, "t_max_K": 350.0, "t_points": 15,
        "equilibration_sweeps": 35, "measurement_sweeps": 70, "sample_every": 2,
    },
    "publication": {
        "size_xy": 10, "size_z": 8, "t_min_K": 280.0, "t_max_K": 350.0, "t_points": 71,
        "equilibration_sweeps": 1000, "measurement_sweeps": 4000, "sample_every": 10,
    },
}


def run_mnas_spin_lattice(profile: str, output: str | Path, schedule: str = "heating", seed: int = 41) -> dict[str, Any]:
    if profile not in PROFILES:
        raise ValueError(f"Unknown profile {profile!r}; choose from {sorted(PROFILES)}")
    params = dict(PROFILES[profile])
    params.update({"schedule": schedule, "seed": seed})
    result = MnAsSpinLatticeMonteCarloMethod().run(params).to_dict()
    path = Path(output)
    path.mkdir(parents=True, exist_ok=True)
    (path / "result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    (path / "parameters.json").write_text(json.dumps(params, indent=2), encoding="utf-8")
    return result
