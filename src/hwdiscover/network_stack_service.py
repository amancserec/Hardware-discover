from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .network_stack import NetworkStackEngine


class NetworkStackService:
    def __init__(self, snapshot: dict[str, Any]) -> None:
        self.snapshot = snapshot

    @classmethod
    def from_json_file(cls, path: str | Path) -> "NetworkStackService":
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(payload)

    def generate(self, mode: str = "balanced") -> dict[str, Any]:
        return NetworkStackEngine.generate_from_snapshot(self.snapshot, mode=mode).to_dict()

    def write_report(self, path: str | Path, mode: str = "balanced") -> Path:
        report = NetworkStackEngine.generate_from_snapshot(self.snapshot, mode=mode).policy.to_text()
        out_path = Path(path)
        out_path.write_text(report, encoding="utf-8")
        return out_path
