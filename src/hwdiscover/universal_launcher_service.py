from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .universal_launcher import UniversalLauncherEngine


class UniversalLauncherService:
    def __init__(self, snapshot: dict[str, Any]) -> None:
        self.snapshot = snapshot

    @classmethod
    def from_json_file(cls, path: str | Path) -> "UniversalLauncherService":
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(payload)

    def generate(
        self,
        goal: str = "productivity",
        mode: str = "balanced",
        query: str = "",
        category: str = "",
        platform: str = "",
        limit: int = 30,
    ) -> dict[str, Any]:
        return UniversalLauncherEngine.generate_from_snapshot(
            self.snapshot,
            goal=goal,
            mode=mode,
            query=query,
            category=category,
            platform=platform,
            limit=limit,
        ).to_dict()

    def write_report(
        self,
        path: str | Path,
        goal: str = "productivity",
        mode: str = "balanced",
        query: str = "",
        category: str = "",
        platform: str = "",
        limit: int = 30,
    ) -> Path:
        report = UniversalLauncherEngine.generate_from_snapshot(
            self.snapshot,
            goal=goal,
            mode=mode,
            query=query,
            category=category,
            platform=platform,
            limit=limit,
        ).policy.to_text()
        out_path = Path(path)
        out_path.write_text(report, encoding="utf-8")
        return out_path
