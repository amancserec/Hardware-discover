from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .application_compatibility import ApplicationCompatibilityEngine


class ApplicationCompatibilityService:
    def __init__(self, snapshot: dict[str, Any]) -> None:
        self.snapshot = snapshot

    @classmethod
    def from_json_file(cls, path: str | Path) -> "ApplicationCompatibilityService":
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(payload)

    def generate(self, goal: str = "productivity", mode: str = "balanced") -> dict[str, Any]:
        return ApplicationCompatibilityEngine.generate_from_snapshot(self.snapshot, goal=goal, mode=mode).to_dict()

    def write_report(self, path: str | Path, goal: str = "productivity", mode: str = "balanced") -> Path:
        report = ApplicationCompatibilityEngine.generate_from_snapshot(self.snapshot, goal=goal, mode=mode).policy.to_text()
        out_path = Path(path)
        out_path.write_text(report, encoding="utf-8")
        return out_path
