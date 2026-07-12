from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass(slots=True)
class BackendStatus:
    name: str
    available: bool
    purpose: str
    detail: str
    install_hint: str
    backend_id: str = ""
    version: str | None = None
    capabilities: list[str] = field(default_factory=list)
    checks: list[dict] = field(default_factory=list)

    def to_dict(self):
        return asdict(self)
