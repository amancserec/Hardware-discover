from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .bootloader_config import BootloaderConfigGenerator


class BootloaderConfigService:
    def __init__(self, snapshot: dict[str, Any]) -> None:
        self.snapshot = snapshot

    @classmethod
    def from_json_file(cls, path: str | Path) -> "BootloaderConfigService":
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(payload)

    def generate(self) -> dict[str, Any]:
        return BootloaderConfigGenerator(self.snapshot).generate().to_dict()

    def write_grub_cfg(self, path: str | Path) -> Path:
        result = BootloaderConfigGenerator(self.snapshot).generate()
        out_path = Path(path)
        out_path.write_text(result.to_grub_cfg(), encoding="utf-8")
        return out_path

    def write_systemd_boot_dir(self, directory: str | Path) -> Path:
        result = BootloaderConfigGenerator(self.snapshot).generate()
        out_dir = Path(directory)
        out_dir.mkdir(parents=True, exist_ok=True)
        for file_name, content in result.to_systemd_boot_entries().items():
            (out_dir / file_name).write_text(content, encoding="utf-8")
        return out_dir
