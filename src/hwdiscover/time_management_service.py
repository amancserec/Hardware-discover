from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .time_management import TimeManagementEngine


class TimeManagementService:
    def __init__(self, snapshot: dict[str, Any]) -> None:
        self.snapshot = snapshot

    @classmethod
    def from_json_file(cls, path: str | Path) -> "TimeManagementService":
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(payload)

    def generate(self, mode: str = "focus") -> dict[str, Any]:
        return TimeManagementEngine.generate_from_snapshot(self.snapshot, mode=mode).to_dict()

    def write_report(self, path: str | Path, mode: str = "focus") -> Path:
        report = TimeManagementEngine.generate_from_snapshot(self.snapshot, mode=mode).policy.to_text()
        out_path = Path(path)
        out_path.write_text(report, encoding="utf-8")
        return out_path
