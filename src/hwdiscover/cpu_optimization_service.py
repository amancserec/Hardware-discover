from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .cpu_optimization import CPUOptimizationEngine


class CPUOptimizationService:
    def __init__(self, snapshot: dict[str, Any]) -> None:
        self.snapshot = snapshot

    @classmethod
    def from_json_file(cls, path: str | Path) -> "CPUOptimizationService":
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(payload)

    def generate(self, mode: str = "performance") -> dict[str, Any]:
        return CPUOptimizationEngine.generate_from_snapshot(self.snapshot, mode=mode).to_dict()

    def write_report(self, path: str | Path, mode: str = "performance") -> Path:
        report = CPUOptimizationEngine.generate_from_snapshot(self.snapshot, mode=mode).policy.to_text()
        out_path = Path(path)
        out_path.write_text(report, encoding="utf-8")
        return out_path
