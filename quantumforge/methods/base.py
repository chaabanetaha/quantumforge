from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from quantumforge.models import MethodResult


class TeachingMethod(ABC):
    slug: str
    title: str
    category: str
    default_parameters: dict[str, Any]
    laptop_note: str

    @abstractmethod
    def run(self, parameters: dict[str, Any]) -> MethodResult:
        raise NotImplementedError

    def merged_parameters(self, parameters: dict[str, Any] | None) -> dict[str, Any]:
        merged = dict(self.default_parameters)
        if parameters:
            unknown = set(parameters) - set(merged)
            if unknown:
                raise ValueError(f"Unknown parameters for {self.slug}: {sorted(unknown)}")
            merged.update(parameters)
        return merged
