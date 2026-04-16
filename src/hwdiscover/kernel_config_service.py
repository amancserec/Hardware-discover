from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .kernel_config import KernelConfigGenerator


class KernelConfigService:
    def __init__(self, snapshot: dict[str, Any]) -> None:
        self.snapshot = snapshot

    @classmethod
    def from_json_file(cls, path: str | Path) -> "KernelConfigService":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(data)

    def generate(self) -> dict[str, Any]:
        result = KernelConfigGenerator(self.snapshot).generate()
        return result.to_dict()

    def write(self, output_path: str | Path) -> Path:
        path = Path(output_path)
        result = KernelConfigGenerator(self.snapshot).generate()
        path.write_text(result.to_text(), encoding="utf-8")
        return path
