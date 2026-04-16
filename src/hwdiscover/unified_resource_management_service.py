from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .unified_resource_management import UnifiedResourceManagementEngine


class UnifiedResourceManagementService:
    def __init__(self, snapshot: dict[str, Any]) -> None:
        self.snapshot = snapshot

    @classmethod
    def from_json_file(cls, path: str | Path) -> "UnifiedResourceManagementService":
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(payload)

    def generate(self, goal: str = "productivity", mode: str = "balanced") -> dict[str, Any]:
        return UnifiedResourceManagementEngine.generate_from_snapshot(self.snapshot, goal=goal, mode=mode).to_dict()

    def write_report(self, path: str | Path, goal: str = "productivity", mode: str = "balanced") -> Path:
        report = UnifiedResourceManagementEngine.generate_from_snapshot(self.snapshot, goal=goal, mode=mode).policy.to_text()
        out_path = Path(path)
        out_path.write_text(report, encoding="utf-8")
        return out_path
