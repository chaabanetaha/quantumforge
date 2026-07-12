from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from quantumforge.scientific import ScientificRecord


@dataclass(slots=True)
class PlotSpec:
    kind: str
    x: str
    ys: list[str]
    title: str
    xlabel: str = ""
    ylabel: str = ""


@dataclass(slots=True)
class MethodResult:
    method: str
    title: str
    summary: dict[str, Any]
    data: dict[str, Any]
    plots: list[PlotSpec] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    scientific: ScientificRecord = field(default_factory=ScientificRecord.teaching)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["scientific"] = self.scientific.to_dict()
        return payload
